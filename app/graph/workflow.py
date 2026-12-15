from langgraph.graph import StateGraph, START, END

from .state import SupportState
from .nodes import (
    classify_message,
    route_support,
    faq_handler,
    order_issue_handler,
    other_handler,
    prepare_ticket,
    human_approval,
    route_approval,
    create_ticket_node,
)

builder = StateGraph(SupportState)
builder.add_node("classify_message", classify_message)
builder.add_node("faq_handler", faq_handler)
builder.add_node("order_issue_handler", order_issue_handler)
builder.add_node("other_handler", other_handler)
builder.add_node("prepare_ticket", prepare_ticket)
builder.add_node("human_approval", human_approval)
builder.add_node("create_ticket_node", create_ticket_node)


builder.add_edge(START, "classify_message")
builder.add_conditional_edges(
    "classify_message",
    route_support,
    {
        "faq_handler": "faq_handler",
        "prepare_ticket": "prepare_ticket",
        "other_handler": "other_handler",
    },
)

builder.add_edge("prepare_ticket", "human_approval")
builder.add_conditional_edges(
    "human_approval",
    route_approval,
    {"create_ticket_node": "create_ticket_node", END: END},
)

builder.add_edge("faq_handler", END)
builder.add_edge("order_issue_handler", END)
builder.add_edge("other_handler", END)

