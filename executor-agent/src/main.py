"""FastAPI application entry point for Executor Agent (A2A Server)."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
import asyncpg
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from .agent_card import generate_agent_card
from .server import A2AServer
from .models import TaskRequest, TaskStatusResponse

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global database pool
db_pool: asyncpg.Pool = None
a2a_server: A2AServer = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global db_pool, a2a_server
    
    # Startup
    logger.info("Starting Executor Agent (A2A Server)...")
    
    # Initialize database connection pool
    database_url = os.getenv("DATABASE_URL", "postgresql://a2a_user:a2a_password@localhost:5432/a2a_db")
    try:
        db_pool = await asyncpg.create_pool(
            database_url,
            min_size=2,
            max_size=10,
            command_timeout=60
        )
        logger.info("Database connection pool created")
        
        # Initialize A2A Server
        a2a_server = A2AServer(db_pool)
        logger.info("A2A Server initialized")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Executor Agent...")
    if db_pool:
        await db_pool.close()
        logger.info("Database connection pool closed")


# Create FastAPI app
app = FastAPI(
    title="Executor Agent - A2A Server",
    description="A2A Protocol compliant executor agent",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # POC - allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Executor Agent",
        "protocol": "A2A",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    try:
        if db_pool:
            async with db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            return {"status": "healthy", "database": "connected"}
        return {"status": "unhealthy", "database": "disconnected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}


@app.get("/agent-card")
async def get_agent_card():
    """
    A2A Protocol Agent Card endpoint.
    Returns the agent's capabilities and endpoint information.
    """
    try:
        card = generate_agent_card()
        return JSONResponse(content=card)
    except Exception as e:
        logger.error(f"Error generating agent card: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/task")
async def create_task(request: TaskRequest):
    """
    A2A Protocol task creation endpoint.
    Creates a new task and returns task_id.
    """
    try:
        if not a2a_server:
            raise HTTPException(status_code=503, detail="Server not initialized")
        
        response = await a2a_server.create_task(request)
        return response
    except Exception as e:
        logger.error(f"Error creating task: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/task/{task_id}")
async def get_task(task_id: str):
    """
    A2A Protocol task status endpoint.
    Returns the current status and result of a task.
    """
    try:
        if not a2a_server:
            raise HTTPException(status_code=503, detail="Server not initialized")
        
        status = await a2a_server.get_task_status(task_id)
        if not status:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return status
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting task status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/task/{task_id}/stream")
async def stream_task(task_id: str):
    """
    A2A Protocol task streaming endpoint (Server-Sent Events).
    Streams task status updates as they occur.
    """
    async def event_generator():
        """Generate SSE events for task updates."""
        last_status = None
        max_iterations = 60  # 60 seconds max
        
        for i in range(max_iterations):
            if not a2a_server:
                yield f"data: {JSONResponse(content={'error': 'Server not initialized'}).body}\n\n"
                break
            
            status = await a2a_server.get_task_status(task_id)
            if not status:
                yield f"data: {JSONResponse(content={'error': 'Task not found'}).body}\n\n"
                break
            
            # Send update if status changed
            if status.status != last_status:
                yield f"data: {status.model_dump_json()}\n\n"
                last_status = status.status
                
                # Stop if task is completed or failed
                if status.status in ["completed", "failed", "cancelled"]:
                    break
            
            await asyncio.sleep(1)  # Poll every second
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
