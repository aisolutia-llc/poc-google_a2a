"""Task planning logic using LLM."""

import json
import logging
import os
from typing import Dict, Any, List, Optional
from .llm_client import LocalLLMClient
from .models import Message, MessagePart, TaskPlan

logger = logging.getLogger(__name__)


class TaskPlanner:
    """Plans task execution using LLM."""
    
    def __init__(self):
        """Initialize the task planner."""
        self.llm_client = None
        local_llm_url = os.getenv("LOCAL_LLM_URL", "http://localhost:1434")
        # local_llm_model = os.getenv("LOCAL_LLM_MODEL", "phi3:mini")
        local_llm_model = os.getenv("LOCAL_LLM_MODEL", "mistral-small")
        try:
            self.llm_client = LocalLLMClient(base_url=local_llm_url, model=local_llm_model)
            logger.info(f"Initialized local LLM client: {local_llm_url} with model {local_llm_model}")
        except Exception as e:
            logger.warning(f"Failed to initialize local LLM client: {str(e)}. Planning will be limited.")
    
    async def create_plan(self, user_request: str) -> TaskPlan:
        """
        Create an execution plan from user request.
        
        Args:
            user_request: Natural language user request
            
        Returns:
            Task execution plan
        """
        if not self.llm_client:
            # Fallback to simple rule-based planning
            return self._create_simple_plan(user_request)
        
        try:
            # Use LLM to create structured plan
            messages = [
                {
                    "role": "system",
                    "content": """You are a task planning assistant. Break down user requests into executable tasks.
Return a JSON object with this structure:
{
    "tasks": [
        {
            "task_type": "calculation|text_processing|data_transformation|llm_enhanced",
            "description": "Task description",
            "parameters": {
                "key": "value"
            },
            "instruction": "Natural language instruction if needed"
        }
    ],
    "dependencies": {
        "task_1": ["task_0"]  // task_1 depends on task_0
    }
}
Keep tasks simple and executable. Use the cheapest execution method when possible."""
                },
                {
                    "role": "user",
                    "content": user_request
                }
            ]
            
            plan_text = await self.llm_client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=500
            )
            
            # Extract JSON from response
            plan_json = self._extract_json(plan_text)
            
            # Create TaskPlan
            import uuid
            plan = TaskPlan(
                plan_id=str(uuid.uuid4()),
                tasks=plan_json.get("tasks", []),
                dependencies=plan_json.get("dependencies")
            )
            
            logger.info(f"Created plan with {len(plan.tasks)} tasks")
            return plan
            
        except Exception as e:
            logger.error(f"LLM planning failed: {str(e)}, falling back to simple planning")
            return self._create_simple_plan(user_request)
    
    def _create_simple_plan(self, user_request: str) -> TaskPlan:
        """Create a simple rule-based plan."""
        import uuid
        
        # Simple keyword-based planning
        request_lower = user_request.lower()
        
        tasks = []
        
        if any(word in request_lower for word in ["calculate", "compute", "math", "sum", "add"]):
            # Extract numbers or expression
            tasks.append({
                "task_type": "calculation",
                "description": "Perform calculation",
                "parameters": {
                    "expression": self._extract_expression(user_request)
                }
            })
        elif any(word in request_lower for word in ["count", "words", "text", "process"]):
            tasks.append({
                "task_type": "text_processing",
                "description": "Process text",
                "parameters": {
                    "text": user_request,
                    "operation": "word_count" if "count" in request_lower else "analyze"
                }
            })
        else:
            # Default to LLM-enhanced execution
            tasks.append({
                "task_type": "llm_enhanced",
                "description": "Execute using LLM",
                "parameters": {},
                "instruction": user_request
            })
        
        return TaskPlan(
            plan_id=str(uuid.uuid4()),
            tasks=tasks,
            dependencies=None
        )
    
    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from text response."""
        # Try to find JSON block
        import re
        
        # Look for JSON code block
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))
        
        # Look for JSON object
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Fallback: try parsing entire text
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"tasks": [], "dependencies": {}}
    
    def _extract_expression(self, text: str) -> str:
        """Extract mathematical expression from text."""
        import re
        # Simple extraction - look for patterns like "2 + 2" or "calculate 10 * 5"
        match = re.search(r'(\d+(?:\s*[+\-*/]\s*\d+)+)', text)
        if match:
            return match.group(1)
        return "0"  # Default fallback
    
    def plan_to_messages(self, plan: TaskPlan) -> List[Message]:
        """
        Convert task plan to A2A Protocol messages.
        
        Args:
            plan: Task execution plan
            
        Returns:
            List of A2A messages, one per task
        """
        messages = []
        
        for task in plan.tasks:
            parts = []
            
            # Add instruction if present
            if "instruction" in task:
                parts.append(MessagePart(
                    type="text",
                    text=task["instruction"]
                ))
            
            # Add structured data
            task_data = {
                "task_type": task.get("task_type", "generic"),
                "description": task.get("description", ""),
                "parameters": task.get("parameters", {})
            }
            
            parts.append(MessagePart(
                type="data",
                data=task_data,
                mime_type="application/json"
            ))
            
            messages.append(Message(
                role="user",
                parts=parts
            ))
        
        return messages
