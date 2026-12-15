from typing import Literal
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from .state import SupportState
from ..rag.retriever import retrieve_documents
from app.tools.tickets import create_support_ticket
from langgraph.types import interrupt
from langgraph.graph import END

load_dotenv()


class Classification(BaseModel):
    category: Literal["faq", "order_issue", "other"] = Field(
        description="The category of the customer's support query"
    )


llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

structured_llm = llm.with_structured_output(Classification)


def classify_message(state: SupportState):
    prompt = f"""
    Classify the following customer support message into exactly
    one of these categories:

    - faq: General questions about policies or services.
    - order_issue: Problems related to orders, delivery, or payments.
    - other: Anything outside these categories.

    Customer message: {state["message"]}
    """

    result = structured_llm.invoke(prompt)

    return {"category": result.category}


def route_support(
    state: SupportState,
) -> Literal["faq_handler", "order_issue_handler", "other_handler"]:

    category = state.get("category")

    if category == "faq":
        return "faq_handler"

    elif category == "order_issue":
        return "prepare_ticket"

    else:
        return "other_handler"


def faq_handler(state: SupportState):
    try:
        docs = retrieve_documents(state["message"], k=3)

    except Exception:
        return {
            "response": "I'm unable to access the FAQ knowledge base right now. Please try again later."
        }

    context = "\n\n".join(doc.page_content for doc in docs)

    prompt = f"""
    You are ShopEase's customer support assistant.

    Answer the customer's question using ONLY the
    information provided in the context.

    If the answer is not available in the context,
    say that you couldn't find the information.

    Context:
    {context}

    Customer question:
    {state["message"]}
    """

    response = llm.invoke(prompt)

    return {"response": response.content}


def order_issue_handler(state: SupportState):
    ticket = create_support_ticket.invoke(
        {"message": state["message"], "category": "order_issue"}
    )

    return {
        "ticket_id": ticket["ticket_id"],
        "response": (
            f"Your support ticket has been created successfully! "
            f"Your ticket ID is {ticket['ticket_id']}."
        ),
    }


def other_handler(state: SupportState):
    return {"response": "Sorry, I can only help with customer support queries."}


def prepare_ticket(state: SupportState):
    ticket = {
        "message": state["message"],
        "category": state["category"],
        "status": "awaiting_approval",
    }
    return {"pending_ticket": ticket}


def human_approval(state: SupportState):

    decision = interrupt(
        {
            "question": "Do you approve creating this support ticket?",
            "ticket": state["pending_ticket"],
        }
    )

    if decision:
        return {"approved": True}

    return {
        "approved": False,
        "response": "Your ticket creation request was not approved.",
    }


def create_ticket_node(state: SupportState):

    pending = state["pending_ticket"]

    ticket = create_support_ticket.invoke(
        {"message": pending["message"], "category": "order_issue"}
    )

    return {
        "ticket_id": ticket["ticket_id"],
        "response": (
            f"Your support ticket has been created! "
            f"Ticket ID: {ticket['ticket_id']}"
        ),
    }


def route_approval(state: SupportState):
    if state["approved"]:
        return "create_ticket_node"

    return END
