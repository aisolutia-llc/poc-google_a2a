"""A2A Protocol server implementation."""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import asyncpg
from .models import (
    TaskRequest, TaskResponse, TaskStatusResponse,
    Message, MessagePart, TaskStatus
)
from .executor import TaskExecutor

logger = logging.getLogger(__name__)

# #region agent log
def _debug_log(location, message, data, hypothesis_id=None):
    try:
        import os
        log_path = os.getenv('DEBUG_LOG_PATH', '/tmp/debug.log')
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, 'a') as f:
            log_entry = {
                "location": location,
                "message": message,
                "data": data,
                "timestamp": datetime.utcnow().isoformat(),
                "sessionId": "debug-session",
                "runId": "run1",
                "hypothesisId": hypothesis_id
            }
            f.write(json.dumps(log_entry) + '\n')
    except Exception as e:
        logger.debug(f"Debug log failed: {e}")
# #endregion


class A2AServer:
    """A2A Protocol compliant server."""
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize A2A Server.
        
        Args:
            db_pool: AsyncPG connection pool for database access
        """
        self.db_pool = db_pool
        self.executor = TaskExecutor()
        self.active_tasks: Dict[str, asyncio.Task] = {}
    
    async def create_task(self, request: TaskRequest) -> TaskResponse:
        """
        Create a new task (A2A Protocol task endpoint).
        
        Args:
            request: Task creation request
            
        Returns:
            Task response with task_id and status
        """
        # #region agent log
        _debug_log("server.py:32", "create_task entry", {
            "request_agent_id": request.agent_id,
            "message_role": request.message.role,
            "message_role_type": type(request.message.role).__name__,
            "parts_count": len(request.message.parts) if request.message.parts else 0
        }, "A")
        # #endregion
        
        task_id = str(uuid.uuid4())
        created_at = datetime.utcnow()
        
        # #region agent log
        metadata_dict = {"message_role": request.message.role}
        _debug_log("server.py:47", "Before DB insert", {
            "task_id": task_id,
            "status": TaskStatus.CREATED,
            "created_at": created_at.isoformat(),
            "agent_id": request.agent_id,
            "agent_id_type": type(request.agent_id).__name__,
            "metadata_dict": metadata_dict,
            "metadata_dict_type": type(metadata_dict).__name__
        }, "A")
        # #endregion
        
        # Store task in database
        async with self.db_pool.acquire() as conn:
            # #region agent log
            _debug_log("server.py:53", "About to execute INSERT", {
                "param_types": [
                    type(task_id).__name__,
                    type(TaskStatus.CREATED).__name__,
                    type(created_at).__name__,
                    type(request.agent_id).__name__,
                    type(metadata_dict).__name__
                ],
                "metadata_dict": metadata_dict,
                "using_json_dumps": True
            }, "A")
            # #endregion
            
            try:
                # Use PostgreSQL's jsonb_build_object to construct JSONB in SQL
                # This avoids asyncpg type conversion issues by building JSONB in PostgreSQL
                message_role = request.message.role
                
                # #region agent log
                _debug_log("server.py:107", "Before INSERT using jsonb_build_object", {
                    "task_id": task_id,
                    "message_role": message_role,
                    "message_role_type": type(message_role).__name__,
                    "agent_id": request.agent_id
                }, "D")
                # #endregion
                
                await conn.execute(
                    """
                    INSERT INTO tasks (task_id, status, created_at, agent_id, metadata)
                    VALUES ($1, $2, $3, $4, jsonb_build_object('message_role', $5::text))
                    """,
                    task_id, TaskStatus.CREATED, created_at,
                    request.agent_id, message_role
                )
                # #region agent log
                _debug_log("server.py:122", "INSERT succeeded with jsonb_build_object", {"task_id": task_id}, "D")
                # #endregion
            except Exception as db_error:
                # #region agent log
                _debug_log("server.py:125", "INSERT failed", {
                    "error_type": type(db_error).__name__,
                    "error_message": str(db_error),
                    "error_full": repr(db_error)
                }, "D")
                # #endregion
                raise
            
            # Store message
            # Serialize parts list to JSON string, then use to_jsonb in PostgreSQL
            parts_data = self._serialize_parts(request.message.parts)
            parts_json = json.dumps(parts_data) if parts_data else '[]'
            
            await conn.execute(
                """
                INSERT INTO messages (task_id, role, content, parts, agent_id)
                VALUES ($1, $2, $3, $4::jsonb, $5)
                """,
                task_id, request.message.role,
                self._extract_text_content(request.message.parts),
                parts_json,
                request.agent_id
            )
        
        # Start task execution asynchronously
        execution_task = asyncio.create_task(
            self._execute_task_async(task_id, request.message, request.agent_id)
        )
        self.active_tasks[task_id] = execution_task
        
        return TaskResponse(
            task_id=task_id,
            status=TaskStatus.CREATED,
            created_at=created_at,
            message=None
        )
    
    async def get_task_status(self, task_id: str) -> Optional[TaskStatusResponse]:
        """
        Get task status (A2A Protocol task status endpoint).
        
        Args:
            task_id: Task identifier
            
        Returns:
            Task status response or None if not found
        """
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT task_id, status, created_at, updated_at, completed_at, result, metadata
                FROM tasks
                WHERE task_id = $1
                """,
                task_id
            )
            
            if not row:
                return None
            
            # Get latest message if available
            message_row = await conn.fetchrow(
                """
                SELECT role, content, parts
                FROM messages
                WHERE task_id = $1
                ORDER BY timestamp DESC
                LIMIT 1
                """,
                task_id
            )
            
            message = None
            if message_row:
                parts = self._deserialize_parts(message_row['parts'])
                message = Message(role=message_row['role'], parts=parts)
            
            # Robustly handle result deserialization
            task_result = row['result']
            if isinstance(task_result, str):
                try:
                    task_result = json.loads(task_result)
                except json.JSONDecodeError:
                    pass

            return TaskStatusResponse(
                task_id=str(row['task_id']),
                status=row['status'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
                completed_at=row['completed_at'],
                result=task_result,
                message=message
            )
    
    async def _execute_task_async(
        self,
        task_id: str,
        message: Message,
        agent_id: Optional[str]
    ):
        """Execute task asynchronously and update database."""
        try:
            # Update status to running
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE tasks SET status = $1 WHERE task_id = $2",
                    TaskStatus.RUNNING, task_id
                )
            
            # Execute task
            execution_result = await self.executor.execute_task(message, task_id)
            
            # Update database with result
            async with self.db_pool.acquire() as conn:
                completed_at = datetime.utcnow() if execution_result["status"] == TaskStatus.COMPLETED else None
                
                # Serialize result dict to JSON string for JSONB column
                result_data = execution_result.get("result")
                result_json = json.dumps(result_data) if result_data is not None else None
                
                await conn.execute(
                    """
                    UPDATE tasks
                    SET status = $1, completed_at = $2, result = $3::jsonb
                    WHERE task_id = $4
                    """,
                    execution_result["status"],
                    completed_at,
                    result_json,
                    task_id
                )
                
                # Store result message
                result_parts = [
                    MessagePart(
                        type="data",
                        data=execution_result.get("result", {}),
                        mime_type="application/json"
                    )
                ]
                
                # Serialize parts list to JSON string, then use to_jsonb in PostgreSQL
                parts_data = self._serialize_parts(result_parts)
                parts_json = json.dumps(parts_data) if parts_data else '[]'
                
                await conn.execute(
                    """
                    INSERT INTO messages (task_id, role, content, parts, agent_id)
                    VALUES ($1, $2, $3, $4::jsonb, $5)
                    """,
                    task_id, "assistant",
                    f"Task {execution_result['status']}",
                    parts_json,
                    agent_id
                )
            
            logger.info(f"Task {task_id} completed with status {execution_result['status']}")
            
        except Exception as e:
            logger.error(f"Task {task_id} execution error: {str(e)}", exc_info=True)
            
            # Update database with error
            async with self.db_pool.acquire() as conn:
                # Serialize error dict to JSON string, then use to_jsonb in PostgreSQL
                error_data = {"error": str(e)}
                error_json = json.dumps(error_data)
                
                await conn.execute(
                    """
                    UPDATE tasks
                    SET status = $1, result = $2::jsonb
                    WHERE task_id = $3
                    """,
                    TaskStatus.FAILED,
                    error_json,
                    task_id
                )
        finally:
            # Clean up active task
            self.active_tasks.pop(task_id, None)
    
    def _extract_text_content(self, parts: list) -> str:
        """Extract text content from message parts."""
        text_parts = []
        for part in parts:
            if part.type == "text" and part.text:
                text_parts.append(part.text)
        return " ".join(text_parts) if text_parts else ""
    
    def _serialize_parts(self, parts: list) -> Dict[str, Any]:
        """Serialize message parts to JSON-compatible format."""
        return [part.model_dump(exclude_none=True) for part in parts]
    
    def _deserialize_parts(self, parts_data: Any) -> list:
        """Deserialize message parts from database."""
        if not parts_data:
            return []
        
        # asyncpg might return a JSON string or a list/dict depending on how it's fetched
        if isinstance(parts_data, str):
            try:
                parts_data = json.loads(parts_data)
            except json.JSONDecodeError:
                return []
        
        if not isinstance(parts_data, list):
            return []

        result = []
        for part_data in parts_data:
            if isinstance(part_data, dict):
                result.append(MessagePart(**part_data))
        return result
