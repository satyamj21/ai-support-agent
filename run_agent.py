import os
from dotenv import load_dotenv

load_dotenv()

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from app.graph.workflow import builder

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found")

config = {"configurable": {"thread_id": "customer-pg-001"}}

with PostgresSaver.from_conn_string(DATABASE_URL) as checkpointer:
    checkpointer.setup()

    agent = builder.compile(checkpointer=checkpointer)

    result = agent.invoke(
        {"message": "My order hasn't arrived in five days."}, config=config
    )

    print("Approval required:")
    print(result["__interrupt__"][0].value)

    decision = input("Approve ticket? (y/n): ").lower() == "y"

    result = agent.invoke(Command(resume=decision), config=config)

    print("Final result:", result)
