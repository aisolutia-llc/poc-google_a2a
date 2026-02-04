"""Main entry point for Planner Agent (A2A Client)."""

import asyncio
import logging
import os
import sys
from .planner import TaskPlanner
from .a2a_client import A2AClient
from .models import Message

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def execute_plan(user_request: str):
    """
    Execute a user request by planning and delegating to Executor Agent.
    
    Args:
        user_request: Natural language user request
    """
    executor_url = os.getenv("EXECUTOR_AGENT_URL", "http://executor-agent:8000")
    
    # Initialize components
    planner = TaskPlanner()
    client = A2AClient(executor_url)
    
    try:
        # Discover Executor Agent
        logger.info("Discovering Executor Agent...")
        agent_card = await client.discover_agent()
        logger.info(f"Agent capabilities: {[cap['name'] for cap in agent_card.get('capabilities', [])]}")
        
        # Create execution plan
        logger.info(f"Creating plan for: {user_request}")
        plan = await planner.create_plan(user_request)
        logger.info(f"Plan created with {len(plan.tasks)} tasks")
        
        # Convert plan to messages
        messages = planner.plan_to_messages(plan)
        
        # Execute tasks
        results = []
        for i, message in enumerate(messages):
            logger.info(f"Executing task {i+1}/{len(messages)}: {message.parts[0].text if message.parts else 'N/A'}")
            
            # Create task on Executor Agent
            task_id = await client.create_task(message, agent_id="planner-agent")
            
            # Wait for completion
            result = await client.wait_for_task_completion(task_id)
            results.append(result)
            
            if result.status == "completed":
                logger.info(f"Task {i+1} completed successfully")
                if result.result:
                    logger.info(f"Result: {result.result}")
            else:
                logger.error(f"Task {i+1} failed: {result.error}")
        
        # Aggregate results
        logger.info("\n=== Execution Summary ===")
        for i, result in enumerate(results):
            logger.info(f"Task {i+1}: {result.status}")
            if result.result:
                logger.info(f"  Result: {result.result}")
        
        return results
        
    except Exception as e:
        logger.error(f"Execution failed: {str(e)}", exc_info=True)
        raise
    finally:
        await client.close()


async def interactive_mode():
    """Run in interactive mode."""
    print("Planner Agent (A2A Client) - Interactive Mode")
    print("Type 'exit' to quit\n")
    
    while True:
        try:
            user_input = input("Enter request: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                break
            
            await execute_plan(user_input)
            print()  # Blank line for readability
            
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            logger.error(f"Error: {str(e)}")


async def cli_mode(args):
    """Run in CLI mode with arguments."""
    request = " ".join(args)
    await execute_plan(request)


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        # CLI mode
        asyncio.run(cli_mode(sys.argv[1:]))
    else:
        # Interactive mode
        asyncio.run(interactive_mode())


if __name__ == "__main__":
    main()
