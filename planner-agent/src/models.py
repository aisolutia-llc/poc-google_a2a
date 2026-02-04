"""Data models for Planner Agent."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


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


class TaskPlan(BaseModel):
    """Task execution plan."""
    plan_id: str
    tasks: List[Dict[str, Any]]
    dependencies: Optional[Dict[str, List[str]]] = None


class ExecutionResult(BaseModel):
    """Task execution result."""
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
