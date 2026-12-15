from typing import Literal, TypedDict, NotRequired


class SupportState(TypedDict):
    message: str
    category: NotRequired[Literal["faq", "order_issue", "other"]]
    response: NotRequired[str]
    ticket_id: NotRequired[str]
    pending_ticket: NotRequired[dict]
    approved: NotRequired[bool]
