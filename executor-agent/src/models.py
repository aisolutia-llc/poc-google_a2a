"""Data models for Executor Agent."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from enum import Enum


class TaskStatus(str, Enum):
    """Task status enumeration."""
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MessageRole(str, Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AGENT = "agent"


class TextPart(BaseModel):
    """Text part of a message."""
    type: str = "text"
    text: str


class DataPart(BaseModel):
    """Data part of a message."""
    type: str = "data"
    data: Dict[str, Any]
    mime_type: Optional[str] = None


class MessagePart(BaseModel):
    """Message part - can be text or data."""
    type: str
    text: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    mime_type: Optional[str] = None


class Message(BaseModel):
    """A2A Protocol message."""
    role: str
    parts: List[MessagePart]


class TaskRequest(BaseModel):
    """Task creation request."""
    message: Message
    agent_id: Optional[str] = None


class TaskResponse(BaseModel):
    """Task response."""
    task_id: str
    status: str
    created_at: datetime
    message: Optional[Message] = None


class TaskStatusResponse(BaseModel):
    """Task status response."""
    task_id: str
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    message: Optional[Message] = None


class AgentCapability(BaseModel):
    """Agent capability description."""
    name: str
    description: str
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None


class AgentCard(BaseModel):
    """A2A Protocol Agent Card."""
    name: str
    version: str
    description: str
    capabilities: List[AgentCapability]
    endpoints: Dict[str, str]
    authentication: Optional[Dict[str, Any]] = None
