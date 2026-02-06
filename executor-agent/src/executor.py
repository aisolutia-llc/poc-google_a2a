"""Task execution engine for Executor Agent."""

import json
import logging
import os
from typing import Any, Dict, List, Optional
from .llm_client import LocalLLMClient
from .models import Message, MessagePart, TaskStatus

logger = logging.getLogger(__name__)


class TaskExecutor:
    """Executes tasks delegated from Planner Agent."""
    
    def __init__(self):
        """Initialize the task executor."""
        self.llm_client = None
        local_llm_url = os.getenv("LOCAL_LLM_URL", "http://localhost:1434")
        # local_llm_model = os.getenv("LOCAL_LLM_MODEL", "phi3:mini")
        local_llm_model = os.getenv("LOCAL_LLM_MODEL", "mistral-small")
        try:
            self.llm_client = LocalLLMClient(base_url=local_llm_url, model=local_llm_model)
            logger.info(f"Initialized local LLM client: {local_llm_url} with model {local_llm_model}")
        except Exception as e:
            logger.warning(f"Failed to initialize local LLM client: {str(e)}. LLM features will be disabled.")
    
    async def execute_task(
        self,
        message: Message,
        task_id: str
    ) -> Dict[str, Any]:
        """
        Execute a task based on the message content.
        
        Args:
            message: A2A Protocol message containing task instructions
            task_id: Unique task identifier
            
        Returns:
            Dictionary containing execution result
        """
        try:
            # Extract text from message parts
            text_content = self._extract_text(message.parts)
            data_content = self._extract_data(message.parts)
            
            # Determine execution strategy
            if data_content and "task_type" in data_content:
                # Structured task execution
                result = await self._execute_structured_task(data_content, text_content)
            elif text_content:
                # LLM-enhanced execution
                result = await self._execute_llm_task(text_content, data_content)
            else:
                raise ValueError("No executable content found in message")
            
            return {
                "status": TaskStatus.COMPLETED,
                "result": result,
                "metadata": {
                    "task_id": task_id,
                    "execution_method": "llm" if text_content and not data_content else "structured"
                }
            }
        except Exception as e:
            logger.error(f"Task execution failed: {str(e)}", exc_info=True)
            return {
                "status": TaskStatus.FAILED,
                "result": None,
                "error": str(e),
                "metadata": {"task_id": task_id}
            }
    
    def _extract_text(self, parts: List[MessagePart]) -> Optional[str]:
        """Extract text content from message parts."""
        text_parts = []
        for part in parts:
            if part.type == "text" and part.text:
                text_parts.append(part.text)
        return " ".join(text_parts) if text_parts else None
    
    def _extract_data(self, parts: List[MessagePart]) -> Optional[Dict[str, Any]]:
        """Extract data content from message parts."""
        for part in parts:
            if part.type == "data" and part.data:
                return part.data
        return None
    
    async def _execute_structured_task(
        self,
        data: Dict[str, Any],
        text_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a structured task."""
        task_type = data.get("task_type")
        parameters = data.get("parameters", {})
        
        if task_type == "calculation":
            # If expression is missing but we have text context, fallback to LLM
            if not parameters.get("expression") and text_context:
                return await self._execute_llm_task(text_context, data)
            return self._execute_calculation(parameters)
        elif task_type == "text_processing":
            return self._execute_text_processing(parameters, text_context)
        elif task_type == "data_transformation":
            return self._execute_data_transformation(parameters)
        else:
            # Fallback to LLM if task type is unknown
            if text_context:
                return await self._execute_llm_task(text_context, data)
            raise ValueError(f"Unknown task type: {task_type}")
    
    def _execute_calculation(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute mathematical calculations."""
        expression = parameters.get("expression")
        if not expression:
            raise ValueError("Calculation requires 'expression' parameter")
        
        try:
            # Safe evaluation for basic math
            import builtins
            allowed_names = {
                'abs': abs,
                'round': round,
                'min': min,
                'max': max,
                'sum': sum,
                '__builtins__': {}
            }
            result = eval(expression, allowed_names, {})
            return {
                "type": "calculation",
                "expression": expression,
                "result": result
            }
        except Exception as e:
            raise ValueError(f"Calculation error: {str(e)}")
    
    def _execute_text_processing(
        self,
        parameters: Dict[str, Any],
        text_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute text processing operations."""
        operation = parameters.get("operation", "analyze")
        text = parameters.get("text") or text_context
        
        if not text:
            raise ValueError("Text processing requires 'text' parameter")
        
        if operation == "word_count":
            words = text.split()
            return {
                "type": "text_processing",
                "operation": operation,
                "word_count": len(words),
                "character_count": len(text)
            }
        elif operation == "uppercase":
            return {
                "type": "text_processing",
                "operation": operation,
                "result": text.upper()
            }
        elif operation == "lowercase":
            return {
                "type": "text_processing",
                "operation": operation,
                "result": text.lower()
            }
        else:
            return {
                "type": "text_processing",
                "operation": operation,
                "text": text,
                "length": len(text)
            }
    
    def _execute_data_transformation(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute data transformation operations."""
        data = parameters.get("data")
        operation = parameters.get("operation", "filter")
        
        if not data:
            raise ValueError("Data transformation requires 'data' parameter")
        
        if operation == "filter" and "condition" in parameters:
            # Simple filtering example
            filtered = [item for item in data if parameters["condition"](item)]
            return {
                "type": "data_transformation",
                "operation": operation,
                "input_count": len(data),
                "output_count": len(filtered),
                "result": filtered
            }
        else:
            return {
                "type": "data_transformation",
                "operation": operation,
                "result": data
            }
    
    async def _execute_llm_task(
        self,
        instruction: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute task using local LLM."""
        if not self.llm_client:
            raise ValueError("LLM execution requires LOCAL_LLM_URL to be set")
        
        # Build prompt with context
        prompt = instruction
        if context:
            prompt += f"\n\nContext: {json.dumps(context, indent=2)}"
        
        try:
            messages = [
                {"role": "system", "content": "You are a task execution assistant. Execute the given task and return structured results in JSON format."},
                {"role": "user", "content": prompt}
            ]
            
            result_text = await self.llm_client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=500
            )
            
            # Try to parse as JSON, fallback to text
            try:
                result_data = json.loads(result_text)
            except json.JSONDecodeError:
                result_data = {"output": result_text}
            
            return {
                "type": "llm_execution",
                "instruction": instruction,
                "result": result_data,
                "model": self.llm_client.model
            }
        except Exception as e:
            raise ValueError(f"LLM execution error: {str(e)}")
