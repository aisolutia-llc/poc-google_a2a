"""Agent Card generation for Executor Agent."""

import os
from typing import Dict, Any
from .models import AgentCard, AgentCapability


def generate_agent_card() -> Dict[str, Any]:
    """
    Generate Agent Card JSON for the Executor Agent.
    
    Returns:
        Dictionary representing the Agent Card in A2A Protocol format.
    """
    agent_name = os.getenv("AGENT_NAME", "ExecutorAgent")
    agent_version = os.getenv("AGENT_VERSION", "1.0.0")
    port = os.getenv("PORT", "8000")
    base_url = os.getenv("BASE_URL", f"http://localhost:{port}")
    
    capabilities = [
        AgentCapability(
            name="generic_task_execution",
            description="Executes generic tasks including text processing, calculations, data operations, and structured data manipulation",
            input_schema={
                "type": "object",
                "properties": {
                    "task_type": {"type": "string", "description": "Type of task to execute"},
                    "parameters": {"type": "object", "description": "Task-specific parameters"}
                },
                "required": ["task_type"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "result": {"type": "any", "description": "Task execution result"},
                    "status": {"type": "string", "description": "Execution status"},
                    "metadata": {"type": "object", "description": "Additional execution metadata"}
                }
            }
        ),
        AgentCapability(
            name="llm_enhanced_execution",
            description="Uses LLM to interpret and execute complex tasks that require natural language understanding",
            input_schema={
                "type": "object",
                "properties": {
                    "instruction": {"type": "string", "description": "Natural language instruction"},
                    "context": {"type": "object", "description": "Additional context for execution"}
                },
                "required": ["instruction"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "result": {"type": "any"},
                    "reasoning": {"type": "string", "description": "LLM reasoning process"}
                }
            }
        )
    ]
    
    agent_card = AgentCard(
        name=agent_name,
        version=agent_version,
        description="A2A Protocol compliant executor agent that processes delegated tasks and returns structured results. Supports generic task execution and LLM-enhanced processing.",
        capabilities=capabilities,
        endpoints={
            "agent_card": f"{base_url}/agent-card",
            "task": f"{base_url}/task",
            "task_status": f"{base_url}/task/{{task_id}}",
            "task_stream": f"{base_url}/task/{{task_id}}/stream"
        },
        authentication=None  # POC - no authentication required
    )
    
    return agent_card.model_dump(exclude_none=True)
