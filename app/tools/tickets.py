import json
from uuid import uuid4
from typing import Literal
import os
import psycopg
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")


TICKETS = {}


@tool
def create_support_ticket(message: str, category: Literal["order_issue"]) -> dict:
    """Create a support ticket for a customer's order-related issue."""

    ticket_id = f"TKT-{uuid4().hex[:8].upper()}"

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO support_tickets
                    (ticket_id, message, category, status)
                VALUES (%s, %s, %s, %s)
                RETURNING ticket_id, message, category, status;
                """,
                (ticket_id, message, category, "open"),
            )

            row = cur.fetchone()

    return {
        "ticket_id": row[0],
        "message": row[1],
        "category": row[2],
        "status": row[3],
    }
