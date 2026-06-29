import httpx
import os
import asyncio

async def test():
    token_url = "http://localhost:8000/api/auth/token"
    async with httpx.AsyncClient() as client:
        # Login
        r = await client.post(token_url, data={"username": "admin", "password": "admin"})
        if r.status_code != 200:
            print("Login failed:", r.status_code, r.text)
            return
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get tickets
        r2 = await client.get("http://localhost:8000/api/tickets/", headers=headers)
        print("Tickets status:", r2.status_code)
        print("Tickets body:", r2.text)

asyncio.run(test())
