from datetime import datetime

from pydantic import BaseModel, Field

from app.features.messages.service import MAX_MESSAGE_LENGTH


class MessageCreateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH + 200)


class ConversationStartRequest(MessageCreateRequest):
    provider_id: int = Field(ge=1)


class OtherParty(BaseModel):
    name: str
    # 'provider' when the viewer is the traveler, 'traveler' when the viewer is the provider.
    role: str
    provider_id: int | None = None
    category: str | None = None


class MessageResponse(BaseModel):
    id: int
    body: str | None
    mine: bool
    removed: bool
    reported: bool
    created_at: datetime


class ConversationSummaryResponse(BaseModel):
    id: int
    other: OtherParty
    last_message: str | None
    last_message_mine: bool
    last_message_at: datetime | None
    unread: int


class ThreadResponse(BaseModel):
    id: int
    other: OtherParty
    messages: list[MessageResponse]
    can_send: bool
    closed_reason: str


class UnreadCountResponse(BaseModel):
    unread: int


class AdminReportedMessageResponse(BaseModel):
    id: int
    conversation_id: int
    body: str | None
    removed: bool
    sender_name: str
    sender_email: str
    sender_role: str
    reported_by_name: str | None
    traveler_name: str
    provider_name: str
    created_at: datetime
    reported_at: datetime | None
    removed_at: datetime | None
