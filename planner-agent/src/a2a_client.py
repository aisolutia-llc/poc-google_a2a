"""A2A Protocol client implementation."""

import asyncio
import logging
import os
from typing import Dict, Any, Optional, List
import httpx
from .models import Message, MessagePart, ExecutionResult

logger = logging.getLogger(__name__)


class A2AClient:
    """A2A Protocol compliant client."""
    
    def __init__(self, executor_url: str):
        """
        Initialize A2A Client.
        
        Args:
            executor_url: Base URL of the Executor Agent (A2A Server)
        """
        self.executor_url = executor_url.rstrip('/')
        self.agent_card: Optional[Dict[str, Any]] = None
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def discover_agent(self) -> Dict[str, Any]:
        """
        Discover Executor Agent capabilities via Agent Card.
        
        Returns:
            Agent Card dictionary
        """
        try:
            response = await self.client.get(f"{self.executor_url}/agent-card")
            response.raise_for_status()
            self.agent_card = response.json()
            logger.info(f"Discovered agent: {self.agent_card.get('name')}")
            return self.agent_card
        except Exception as e:
            logger.error(f"Failed to discover agent: {str(e)}")
            raise
    
    async def create_task(
        self,
        message: Message,
        agent_id: Optional[str] = None
    ) -> str:
        """
        Create a task on the Executor Agent.
        
        Args:
            message: A2A Protocol message
            agent_id: Optional agent identifier
            
        Returns:
            Task ID
        """
        try:
            payload = {
                "message": message.model_dump(),
                "agent_id": agent_id or "planner-agent"
            }
            
            response = await self.client.post(
                f"{self.executor_url}/task",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            task_id = result.get("task_id")
            logger.info(f"Created task: {task_id}")
            return task_id
            
        except Exception as e:
            logger.error(f"Failed to create task: {str(e)}")
            raise
    
    async def get_task_status(self, task_id: str) -> ExecutionResult:
        """
        Get task status from Executor Agent.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Execution result
        """
        try:
            response = await self.client.get(
                f"{self.executor_url}/task/{task_id}"
            )
            response.raise_for_status()
            
            data = response.json()
            return ExecutionResult(
                task_id=data.get("task_id"),
                status=data.get("status"),
                result=data.get("result"),
                error=data.get("error")
            )
        except Exception as e:
            logger.error(f"Failed to get task status: {str(e)}")
            raise
    
    async def wait_for_task_completion(
        self,
        task_id: str,
        poll_interval: float = 1.0,
        max_wait: float = 300.0
    ) -> ExecutionResult:
        """
        Wait for task to complete by polling.
        
        Args:
            task_id: Task identifier
            poll_interval: Seconds between polls
            max_wait: Maximum seconds to wait
            
        Returns:
            Final execution result
        """
        start_time = asyncio.get_event_loop().time()
        
        while True:
            result = await self.get_task_status(task_id)
            
            if result.status in ["completed", "failed", "cancelled"]:
                return result
            
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= max_wait:
                logger.warning(f"Task {task_id} timeout after {max_wait}s")
                return result
            
            await asyncio.sleep(poll_interval)
    
    async def stream_task_updates(self, task_id: str):
        """
        Stream task updates via Server-Sent Events.
        
        Args:
            task_id: Task identifier
            
        Yields:
            Task status updates
        """
        try:
            async with self.client.stream(
                "GET",
                f"{self.executor_url}/task/{task_id}/stream"
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        import json
                        data = json.loads(line[6:])  # Remove "data: " prefix
                        yield ExecutionResult(**data)
        except Exception as e:
            logger.error(f"Failed to stream task updates: {str(e)}")
            raise
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
