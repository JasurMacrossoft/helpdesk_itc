import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional

from backend.models.database import get_db
from backend.models.db import Solution, Ticket, Message
from backend.routers.auth import get_current_staff, Staff
from backend.services.embeddings import embed
from backend.services.vector_store import search_solutions, upsert_solution

router = APIRouter()

SOLUTION_MIN_SCORE = float(os.getenv("SOLUTION_MIN_SCORE", "0.5"))


class SolutionCreate(BaseModel):
    ticket_id: str
    is_name: str
    problem_summary: str
    solution_text: str


class SolutionOut(BaseModel):
    id: str
    ticket_id: Optional[str]
    is_name: str
    problem_summary: str
    solution_text: str
    score: Optional[float] = None


def _payload(sol: Solution) -> dict:
    return {
        "ticket_id": str(sol.ticket_id) if sol.ticket_id else None,
        "is_name": sol.is_name,
        "problem_summary": sol.problem_summary,
        "solution_text": sol.solution_text,
    }


@router.post("/", response_model=SolutionOut, status_code=201)
async def save_solution(
    body: SolutionCreate,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Save a resolved ticket's solution and embed it for future search."""
    sol = Solution(
        ticket_id=body.ticket_id,
        is_name=body.is_name,
        problem_summary=body.problem_summary,
        solution_text=body.solution_text,
    )
    db.add(sol)
    await db.commit()
    await db.refresh(sol)

    combined = (
        f"IS: {sol.is_name}\nProblem: {sol.problem_summary}\nSolution: {sol.solution_text}"
    )
    vector = await embed(combined)
    if vector:
        await upsert_solution(str(sol.id), vector, _payload(sol))

    return SolutionOut(
        id=str(sol.id),
        ticket_id=str(sol.ticket_id) if sol.ticket_id else None,
        is_name=sol.is_name,
        problem_summary=sol.problem_summary,
        solution_text=sol.solution_text,
    )


@router.get("/search", response_model=List[SolutionOut])
async def search(
    q: str,
    is_name: Optional[str] = None,
    limit: int = 5,
    min_score: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Semantic search via Qdrant. Falls back to SQL keyword search if embedding fails."""
    vector = await embed(q)
    threshold = min_score if min_score is not None else SOLUTION_MIN_SCORE

    if vector:
        hits = await search_solutions(
            vector, is_name=is_name, limit=limit, score_threshold=threshold,
        )
        return [
            SolutionOut(
                id=h["id"],
                ticket_id=h["payload"].get("ticket_id"),
                is_name=h["payload"].get("is_name", ""),
                problem_summary=h["payload"].get("problem_summary", ""),
                solution_text=h["payload"].get("solution_text", ""),
                score=h["score"],
            )
            for h in hits
        ]

    query = select(Solution).where(
        Solution.problem_summary.ilike(f"%{q}%")
        | Solution.solution_text.ilike(f"%{q}%")
    )
    if is_name:
        query = query.where(Solution.is_name.ilike(f"%{is_name}%"))
    result = await db.execute(query.limit(limit))
    return [
        SolutionOut(
            id=str(s.id),
            ticket_id=str(s.ticket_id) if s.ticket_id else None,
            is_name=s.is_name,
            problem_summary=s.problem_summary,
            solution_text=s.solution_text,
        )
        for s in result.scalars().all()
    ]


@router.post("/from-ticket/{ticket_id}")
async def embed_resolved_ticket(
    ticket_id: str,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Called after user confirms resolution — embeds the ticket into the knowledge base."""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    if ticket.resolved_by_user is not True:
        raise HTTPException(400, "Ticket not confirmed as resolved by user")

    msgs = await db.execute(
        select(Message)
        .where(Message.ticket_id == ticket.id, Message.sender == "agent")
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    last_agent_msg = msgs.scalar_one_or_none()
    solution_text = last_agent_msg.body if last_agent_msg else "No agent response recorded."

    sol = Solution(
        ticket_id=ticket.id,
        is_name=ticket.is_name,
        problem_summary=ticket.description,
        solution_text=solution_text,
    )
    db.add(sol)
    await db.commit()
    await db.refresh(sol)

    combined = (
        f"IS: {sol.is_name}\nProblem: {sol.problem_summary}\nSolution: {sol.solution_text}"
    )
    vector = await embed(combined)
    embedded = False
    if vector:
        embedded = await upsert_solution(str(sol.id), vector, _payload(sol))

    return {"ok": True, "embedded": embedded}
