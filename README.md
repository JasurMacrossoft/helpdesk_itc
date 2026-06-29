# 🎫 IT HelpDesk — Full System

A complete IT helpdesk ticketing system with:
- **Telegram Bot** — multilingual (EN/RU/UZ) ticket submission via FSM wizard
- **FastAPI Backend** — REST API with JWT auth, ticket management, vector search
- **Flask Admin GUI** — dark industrial dashboard for helpdesk staff
- **PostgreSQL + pgvector** — relational store + semantic solution search
- **AI Solution Hints** — resolved tickets are embedded and surfaced as suggestions

---

## Project Structure

```
helpdesk/
├── bot/
│   └── bot.py                 # Telegram bot (aiogram 3)
├── backend/
│   ├── main.py                # FastAPI app entry
│   ├── models/
│   │   ├── db.py              # SQLAlchemy ORM models
│   │   └── database.py        # Async engine + session
│   └── routers/
│       ├── auth.py            # JWT login/me
│       ├── tickets.py         # Ticket CRUD + messages
│       ├── staff.py           # Staff management
│       ├── solutions.py       # Vector search / knowledge base
│       └── notifications.py   # Telegram push + by-chat lookup
├── admin/
│   ├── app.py                 # Flask admin application
│   └── templates/
│       ├── base.html          # Layout + dark theme
│       ├── login.html
│       ├── dashboard.html
│       ├── tickets.html
│       ├── ticket_detail.html # Chat + AI hints + status
│       └── staff.html
├── migrations/
│   └── 001_init.sql           # Full schema with pgvector
├── scripts/
│   └── seed_admin.py          # Bootstrap first admin account
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.admin
├── Dockerfile.bot
├── requirements.txt
└── .env.example
```

---

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — set BOT_TOKEN, OPENAI_API_KEY, SECRET_KEY, FLASK_SECRET_KEY
```

### 2. Start with Docker Compose

```bash
docker compose up -d
```

This starts:
| Service   | Port | Description              |
|-----------|------|--------------------------|
| db        | 5432 | PostgreSQL 16 + pgvector |
| backend   | 8000 | FastAPI REST API         |
| admin     | 5000 | Flask Admin GUI          |
| bot       | —    | Telegram bot (polling)   |

### 3. Create the first admin user

```bash
docker compose exec backend python scripts/seed_admin.py \
  --username admin \
  --password YourPassword123 \
  --name "Your Name"
```

### 4. Open the Admin GUI

Go to **http://localhost:5000** and log in.

### 5. Talk to your bot

Find your bot on Telegram, send `/start`.

---

## Ticket Lifecycle

```
User /start → Language select → Main Menu
  → New Ticket → TIN → Name → Phone → IS Name → Description
  → Ticket created in DB → Staff notified

Staff (Admin GUI):
  → See ticket in dashboard
  → Assign to agent
  → Chat with user (messages forwarded via Telegram)
  → Change status to Resolved
  → Bot sends "Was your issue resolved?" to user

User:
  → Taps YES → Ticket closed, solution embedded to vector store
  → Taps NO  → Ticket reopened

Next ticket on same IS:
  → Admin GUI shows AI solution hints from vector store
```

---

## API Reference

Interactive docs at **http://localhost:8000/docs**

Key endpoints:

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/token` | Login (returns JWT) |
| POST | `/api/tickets/` | Create ticket (bot) |
| GET  | `/api/tickets/` | List tickets (staff) |
| GET  | `/api/tickets/stats` | Status counts |
| PATCH | `/api/tickets/{id}/status` | Update status + assign |
| POST | `/api/tickets/{id}/messages` | Add message |
| POST | `/api/tickets/{id}/notify-resolved` | Push Telegram confirmation |
| POST | `/api/tickets/{id}/resolution-feedback` | Record user answer |
| GET  | `/api/solutions/search?q=...` | Semantic search |
| POST | `/api/solutions/from-ticket/{id}` | Embed resolved ticket |
| GET  | `/api/tickets/by-chat/{chat_id}` | User's own tickets |

---

## Vector Search / AI Hints

When `OPENAI_API_KEY` is set:
- Resolved tickets are embedded with `text-embedding-ada-002`
- New ticket descriptions are embedded and compared via cosine similarity
- Admin GUI shows top-3 matching solutions with similarity score

Without an OpenAI key the system falls back to **keyword search** — still works, just less smart.

To use a local embedding model instead, replace the `_embed()` function in `backend/routers/solutions.py`.

---

## Languages

The bot supports **English**, **Russian**, and **Uzbek** out of the box.

To add a language, add a new key to the `STRINGS` dict in `bot/bot.py` and the notification texts in `backend/routers/notifications.py`.

---

## Production Checklist

- [ ] Set strong `SECRET_KEY` and `FLASK_SECRET_KEY` in `.env`
- [ ] Change default PostgreSQL password
- [ ] Use a real SMTP service for email alerts (optional extension)
- [ ] Put Nginx in front of both `backend:8000` and `admin:5000`
- [ ] Enable HTTPS (Let's Encrypt / Certbot)
- [ ] Consider switching bot from polling to webhook for reliability
- [ ] Set up `pgvector` index tuning for large solution sets (`lists` parameter in migration)
- [ ] Add rate limiting to the `/api/tickets/` POST endpoint
