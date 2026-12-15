import os
import psycopg
from uuid import uuid4
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from langgraph.checkpoint.postgres import PostgresSaver
from app.graph.workflow import builder
from langgraph.types import Command
import groq

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


@asynccontextmanager
async def lifespan(app: FastAPI):

    with PostgresSaver.from_conn_string(DATABASE_URL) as checkpointer:

        checkpointer.setup()

        app.state.agent = builder.compile(checkpointer=checkpointer)

        yield


app = FastAPI(
    title="ShopEase AI Support",
    description="AI-powered customer support agent",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    thread_id: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty")

        return value


class ApprovalRequest(BaseModel):
    approved: bool


@app.get("/")
def home():
    return {"message": "ShopEase AI Support API is running!"}


@app.post("/chat")
def chat(request: ChatRequest):

    thread_id = request.thread_id or str(uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = app.state.agent.invoke({"message": request.message}, config=config)

    except groq.APIError as exc:
        raise HTTPException(
            status_code=502,
            detail="AI service temporarily unavailable. Please try again.",
        ) from exc

    interrupts = result.get("__interrupt__", [])

    if interrupts:
        return {
            "thread_id": thread_id,
            "status": "approval_required",
            "approval": interrupts[0].value,
        }

    return {
        "thread_id": thread_id,
        "status": "completed",
        "category": result.get("category"),
        "response": result.get("response"),
        "ticket_id": result.get("ticket_id"),
    }


@app.post("/approval/{thread_id}")
def approve_ticket(thread_id: str, request: ApprovalRequest):

    config = {"configurable": {"thread_id": thread_id}}

    try:
        snapshot = app.state.agent.get_state(config)

        has_pending_approval = any(task.interrupts for task in snapshot.tasks)

        if not has_pending_approval:
            raise HTTPException(
                status_code=404,
                detail="No pending approval found for this conversation.",
            )

        result = app.state.agent.invoke(Command(resume=request.approved), config=config)

    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable. Please try again.",
        ) from exc

    return {
        "thread_id": thread_id,
        "status": "completed",
        "approved": result.get("approved"),
        "response": result.get("response"),
        "ticket_id": result.get("ticket_id"),
    }
