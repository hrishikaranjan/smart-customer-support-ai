"""
schemas.py

Pydantic request/response models: they validate every input and define
exactly what each endpoint returns. (Kept separate from the database models.)
"""

from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{8,64}$"
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
ORDER_ID_INPUT_PATTERN = r"^[A-Za-z]{3}\d{3,8}$"

TicketStatus = Literal["Open", "In Progress", "Pending", "Resolved"]
TicketPriority = Literal["Low", "Medium", "High"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- auth

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=200)


class LoginResponse(BaseModel):
    token: str
    username: str
    role: str
    expires_in: int


# ---------------------------------------------------------------- chat

class ChatRequest(BaseModel):
    session_id: str = Field(..., pattern=SESSION_ID_PATTERN)
    message: str = Field(..., min_length=1, max_length=2000)


class ChatCard(BaseModel):
    type: Literal["order", "refund", "ticket"]
    data: dict[str, Any]


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    sentiment: str
    cards: List[ChatCard] = []
    sources: List[str] = []
    escalated: bool = False
    ticket_id: Optional[str] = None
    message_id: int
    response_ms: int


class HistoryMessage(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    cards: List[ChatCard] = []
    sources: List[str] = []


class MessageResponse(ORMModel):
    id: int
    role: str
    content: str
    sentiment: Optional[str] = None
    created_at: datetime


class ConversationSummary(BaseModel):
    session_id: str
    message_count: int
    started_at: datetime
    last_message_at: datetime
    preview: str = ""
    last_sentiment: Optional[str] = None


# ---------------------------------------------------------------- tickets

class TicketPublicCreate(BaseModel):
    """Customer-facing 'create a ticket' form."""
    model_config = ConfigDict(str_strip_whitespace=True)
    session_id: Optional[str] = Field(default=None, pattern=SESSION_ID_PATTERN)
    customer_name: str = Field(..., min_length=2, max_length=80)
    customer_email: str = Field(..., pattern=EMAIL_PATTERN, max_length=120)
    subject: str = Field(..., min_length=3, max_length=120)
    issue: str = Field(..., min_length=10, max_length=2000)
    order_id: Optional[str] = Field(default=None, pattern=ORDER_ID_INPUT_PATTERN)


class TicketStaffCreate(TicketPublicCreate):
    """Staff creating a ticket on behalf of a customer (can set priority)."""
    priority: TicketPriority = "Medium"


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    customer_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    customer_email: Optional[str] = Field(default=None, pattern=EMAIL_PATTERN, max_length=120)


class NoteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(..., min_length=1, max_length=2000)
    internal: bool = True  # False = visible to the customer when they track the ticket


class TicketEventResponse(ORMModel):
    id: int
    event_type: str
    actor: str
    detail: str
    internal: bool
    created_at: datetime


class TicketResponse(ORMModel):
    ticket_id: str
    session_id: str
    subject: Optional[str] = None
    issue: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    order_id: Optional[str] = None
    sentiment: str
    priority: str
    status: str
    source: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class TicketDetail(TicketResponse):
    events: List[TicketEventResponse] = []


class TicketTrackRequest(BaseModel):
    """Track by ticket ID plus proof of ownership: the email used on the ticket form,
    or the chat session that created it (tickets created by the AI have no email)."""
    ticket_id: str = Field(..., min_length=5, max_length=20)
    email: Optional[str] = Field(default=None, pattern=EMAIL_PATTERN, max_length=120)
    session_id: Optional[str] = Field(default=None, pattern=SESSION_ID_PATTERN)


class PublicTicketEvent(BaseModel):
    event_type: str
    detail: str
    created_at: datetime


class TicketTrackResponse(BaseModel):
    ticket_id: str
    subject: Optional[str] = None
    status: str
    priority: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    events: List[PublicTicketEvent] = []


class TicketCreatedResponse(BaseModel):
    ticket_id: str
    status: str
    message: str


# ---------------------------------------------------------------- dashboard

class DistributionItem(BaseModel):
    label: str
    count: int


class RecentActivity(BaseModel):
    session_id: str
    last_message_at: datetime
    preview: str
    last_sentiment: Optional[str] = None
    message_count: int


class DashboardOverview(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    pending_tickets: int
    resolved_tickets: int
    total_conversations: int
    active_conversations: int
    frustrated_customers: int
    avg_response_ms: Optional[int] = None
    priority_distribution: List[DistributionItem]
    status_distribution: List[DistributionItem]
    sentiment_distribution: List[DistributionItem]
    recent_tickets: List[TicketResponse]
    recent_activity: List[RecentActivity]


class DashboardStats(BaseModel):
    """Legacy summary endpoint kept for backward compatibility."""
    total_conversations: int
    active_conversations: int
    escalated_tickets: int
    open_tickets: int
    resolved_tickets: int
    frustrated_customers: int


# ---------------------------------------------------------------- knowledge base

class FAQCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(..., min_length=5, max_length=200, description="The question")
    content: str = Field(..., min_length=10, max_length=4000, description="The answer")
    category: Optional[str] = Field(default=None, max_length=60)


class FAQUpdate(FAQCreate):
    pass


class FAQResponse(ORMModel):
    id: int
    title: str
    content: str
    category: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None


class PolicyDocument(BaseModel):
    name: str
    characters: int
    content: str


class IndexStatus(BaseModel):
    ready: bool
    building: bool
    chunk_count: int
    built_at: Optional[str] = None
    stale: Optional[bool] = None
    error: Optional[str] = None


class KnowledgeBaseOverview(BaseModel):
    policies: List[PolicyDocument]
    faqs: List[FAQResponse]
    index: IndexStatus


class FAQMutationResponse(BaseModel):
    faq: Optional[FAQResponse] = None
    index: IndexStatus
    index_updated: bool
    message: str


# ---------------------------------------------------------------- orders

class OrderLookupResponse(BaseModel):
    order: dict[str, Any]
    refund: Optional[dict[str, Any]] = None
    is_sample_data: bool = True
    notice: str = (
        "ShopEase is a fictional store. "
        "Order information is simulated for demonstration purposes."
    )
