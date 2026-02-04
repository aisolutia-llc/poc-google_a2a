# Google Agent2Agent (A2A) Protocol POC - Requirements & Documentation

## Table of Contents

1. [Overview](#overview)
2. [Requirements](#requirements)
3. [Architecture](#architecture)
4. [Directory Structure](#directory-structure)
5. [Setup Instructions](#setup-instructions)
6. [Configuration](#configuration)
7. [API Documentation](#api-documentation)
8. [Agent Card Specification](#agent-card-specification)
9. [Task Lifecycle](#task-lifecycle)
10. [Usage Examples](#usage-examples)
11. [Troubleshooting](#troubleshooting)

## Overview

This Proof of Concept (POC) demonstrates a complete implementation of the Google Agent2Agent (A2A) Protocol. The system consists of two agents:

- **Planner Agent (A2A Client)**: Receives user requests, creates execution plans using LLM, and delegates tasks to the Executor Agent
- **Executor Agent (A2A Server)**: Exposes A2A-compliant HTTP endpoints, processes delegated tasks, and returns structured results

The implementation follows the A2A Protocol specification for standardized agent-to-agent communication, including Agent Card discovery, task delegation, message passing, and persistent context management.

## Requirements

### Prerequisites

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher (or docker-compose standalone)
- **Ollama**: Running at `http://localhost:11434/` (default Ollama port)
- **Git**: For source control

### Enable docker-compose Command

If your environment only supports `docker compose` (V2 plugin), install `docker-compose` (standalone) using the provided setup scripts:

**WSL2 (Windows 11 with WSL2):**
```bash
# First, ensure Docker Desktop WSL integration is enabled:
# Docker Desktop > Settings > Resources > WSL Integration > Enable for your distro

# Then in WSL2 terminal:
chmod +x setup-docker-compose.sh
./setup-docker-compose.sh

# Or use WSL-specific script:
chmod +x setup-docker-compose-wsl.sh
./setup-docker-compose-wsl.sh

# The script will:
# - Detect WSL2 environment
# - Download the latest docker-compose standalone
# - Install to ~/.local/bin (or /usr/local/bin)
# - Add to PATH automatically
# - Check Docker Desktop WSL integration status
```

**Linux/Mac:**
```bash
# Run the setup script
chmod +x setup-docker-compose.sh
./setup-docker-compose.sh

# The script will:
# - Detect your OS and architecture
# - Download the latest docker-compose standalone
# - Install to /usr/local/bin (or ~/.local/bin if not root)
# - Add to PATH automatically
```

**Windows (PowerShell - Run as Administrator):**
```powershell
# Run the setup script
.\setup-docker-compose.ps1

# The script will:
# - Download the latest docker-compose standalone
# - Install to Program Files\Docker
# - Add to system PATH
```

**Windows (Command Prompt - Run as Administrator):**
```cmd
# Run the setup script
setup-docker-compose.bat

# The script will:
# - Download docker-compose standalone
# - Install to Program Files\Docker
# - Add to system PATH
```

**Manual Installation (Linux/Mac):**
```bash
# Download and install docker-compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

**Verify Installation:**
```bash
# Check if docker-compose is available
docker-compose --version

# Should output something like:
# Docker Compose version v2.24.0
```

**Note:** After installation, restart your terminal or run `source ~/.bashrc` (Linux/Mac) to refresh your PATH.

### System Requirements

- **RAM**: Minimum 4GB (8GB recommended)
- **Disk Space**: 2GB free space
- **CPU**: 2+ cores recommended
- **Network**: Internet connection for LLM API calls

### Software Dependencies

- Python 3.11+
- PostgreSQL 16
- FastAPI 0.104+
- Uvicorn
- AsyncPG
- OpenAI Python SDK
- HTTPX

## Architecture

### System Architecture

```
┌─────────────────┐         A2A Protocol          ┌─────────────────┐
│  Planner Agent  │ ────────────────────────────> │ Executor Agent  │
│  (A2A Client)   │  HTTP/JSON-RPC 2.0 + SSE      │ (A2A Server)    │
│                 │ <──────────────────────────── │                 │
└────────┬────────┘      Task Delegation          └────────┬────────┘
         │                                                 │
         │                                                 │
         └──────────────────┬────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │  PostgreSQL 16 │
                    │  (Persistence) │
                    └────────────────┘
```

### Component Details

#### Planner Agent (A2A Client)

- **Role**: Task planning and coordination
- **Responsibilities**:
  - Receives user requests in natural language
  - Uses LLM to break down requests into executable tasks
  - Discovers Executor Agent capabilities via Agent Card
  - Delegates tasks to Executor Agent via A2A Protocol
  - Monitors task execution and aggregates results

#### Executor Agent (A2A Server)

- **Role**: Task execution
- **Responsibilities**:
  - Exposes A2A-compliant HTTP endpoints
  - Provides Agent Card for capability discovery
  - Receives and processes delegated tasks
  - Executes tasks (structured or LLM-enhanced)
  - Maintains task state and returns structured results
  - Supports Server-Sent Events for async updates

#### PostgreSQL Database

- **Role**: Persistent storage
- **Tables**:
  - `tasks`: Task lifecycle and results
  - `agent_memory`: Persistent context and shared memory
  - `messages`: Communication history between agents

## Directory Structure

```
poc-gogle_a2a/
├── planner-agent/              # A2A Client (Planner)
│   ├── src/
│   │   ├── __init__.py
│   │   ├── main.py            # Entry point
│   │   ├── planner.py         # Planning logic with LLM
│   │   ├── a2a_client.py      # A2A client implementation
│   │   └── models.py          # Data models
│   ├── requirements.txt
│   └── Dockerfile
│
├── executor-agent/             # A2A Server (Executor)
│   ├── src/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI server entry point
│   │   ├── server.py          # A2A server implementation
│   │   ├── executor.py        # Task execution logic
│   │   ├── agent_card.py      # Agent Card generation
│   │   └── models.py          # Data models
│   ├── requirements.txt
│   └── Dockerfile
│
├── database/
│   ├── init.sql               # Schema initialization
│   └── migrations/            # Optional migration scripts
│
├── docker-compose.yml          # Orchestration
├── .gitignore
├── requirements.md             # This file
├── README.md                   # Quick start guide
└── .github/
    └── workflows/              # CI/CD (optional)
```

## Setup Instructions

### Step 1: Clone or Navigate to Project Directory

```bash
cd poc-gogle_a2a
```

### Step 2: Install docker-compose Standalone

If your environment only supports `docker compose` (V2 plugin), install `docker-compose` (standalone):

**Linux/Mac:**
```bash
chmod +x setup-docker-compose.sh
./setup-docker-compose.sh
```

**Windows (PowerShell - Run as Administrator):**
```powershell
.\setup-docker-compose.ps1
```

**Windows (Command Prompt - Run as Administrator):**
```cmd
setup-docker-compose.bat
```

**Verify Installation:**
```bash
docker-compose --version
```

### Step 3: Start Ollama

Ensure Ollama is running and accessible at `http://localhost:11434/`. The POC will use the smallest available model `phi3:mini` by default.

**Note**: The system will work without LLM but with limited functionality (rule-based fallback).

### Step 4: Set Environment Variables (Optional)

Create a `.env` file in the project root or export environment variables:

```bash
LOCAL_LLM_URL=http://localhost:11434
LOCAL_LLM_MODEL=phi3:mini
```

Available models:
- `phi3:mini` (default, smallest)
- `nomic-embed-text`
- `llama3.2:3b`
- `thewindmom/llama3-med42-8b`
- `mistral-small`

### Step 5: Build and Start Services

```bash
docker-compose up --build
```

This will:
1. Build Docker images for both agents
2. Start PostgreSQL 16 database
3. Initialize database schema
4. Start Executor Agent (A2A Server) on port 8000
5. Start Planner Agent (A2A Client) in interactive mode

### Step 6: Verify Services

Check that all services are running:

```bash
docker-compose ps
```

Verify Executor Agent health:

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy", "database": "connected"}
```

### Step 7: Test the System

#### Option A: Interactive Mode (Default)

The Planner Agent runs in interactive mode. You can send requests directly:

```bash
docker-compose exec planner-agent python -m src.main
```

Then enter requests like:
- "Calculate 25 * 4"
- "Count the words in this sentence"
- "Process this text and return uppercase"

**Planner Agent Prompt Examples:**

When running in interactive mode, you can submit various types of requests:

**Mathematical Calculations:**
```
Calculate 25 multiplied by 4
What is 100 divided by 5?
Compute the sum of 15, 30, and 45
Calculate 10 * 5 + 20
```

**Text Processing:**
```
Count the words in: The quick brown fox jumps over the lazy dog
Convert this to uppercase: hello world
Analyze this text: I am feeling great today
Count characters in: Hello World
```

**Data Operations:**
```
Process this list: [1, 2, 3, 4, 5] and return only even numbers
Transform the data: {"name": "John", "age": 30}
```

**LLM-Enhanced Tasks:**
```
Analyze the sentiment of: I love this new product!
Summarize: The weather is beautiful today and I'm going for a walk
Explain what A2A Protocol means in simple terms
What is the meaning of artificial intelligence?
```

**Complex Multi-Step Tasks:**
```
First calculate 10 * 5, then add 20 to the result
Count words in "Hello World" and then multiply by 2
```

**Example Interactive Session Output:**
```
$ docker-compose exec planner-agent python -m src.main
Planner Agent (A2A Client) - Interactive Mode
Type 'exit' to quit

Enter request: Calculate 25 * 4
[Planning...]
[Delegating to Executor Agent...]
[Task completed]

=== Execution Summary ===
Task 1: completed
  Result: {'type': 'calculation', 'expression': '25 * 4', 'result': 100}

Enter request: Count words in: The quick brown fox
[Planning...]
[Delegating to Executor Agent...]
[Task completed]

=== Execution Summary ===
Task 1: completed
  Result: {'type': 'text_processing', 'operation': 'word_count', 'word_count': 4, 'character_count': 19}

Enter request: exit
Exiting...
```

#### Option B: CLI Mode

```bash
docker-compose exec planner-agent python -m src.main "Calculate 10 + 20"
```

#### Option C: Direct API Calls

Test Executor Agent directly:

```bash
# Get Agent Card
curl http://localhost:8000/agent-card

# Create a task
curl -X POST http://localhost:8000/task \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "role": "user",
      "parts": [
        {
          "type": "text",
          "text": "Calculate 15 * 3"
        },
        {
          "type": "data",
          "data": {
            "task_type": "calculation",
            "parameters": {
              "expression": "15 * 3"
            }
          }
        }
      ]
    },
    "agent_id": "test-client"
  }'

# Check task status (replace TASK_ID with actual task ID from previous response)
curl http://localhost:8000/task/TASK_ID
```

## Configuration

### Environment Variables

#### Planner Agent

- `EXECUTOR_AGENT_URL`: URL of Executor Agent (default: `http://executor-agent:8000`)
- `LOCAL_LLM_URL`: Local SLM server URL (default: `http://localhost:11434`)
- `LOCAL_LLM_MODEL`: Model to use (default: `phi3:mini`)
- `LOG_LEVEL`: Logging level (default: `INFO`)

#### Executor Agent

- `DATABASE_URL`: PostgreSQL connection string (default: `postgresql://a2a_user:a2a_password@postgres:5432/a2a_db`)
- `LOCAL_LLM_URL`: Local SLM server URL (default: `http://localhost:11434`)
- `LOCAL_LLM_MODEL`: Model to use (default: `phi3:mini`)
- `AGENT_NAME`: Agent name (default: `ExecutorAgent`)
- `AGENT_VERSION`: Agent version (default: `1.0.0`)
- `PORT`: HTTP server port (default: `8000`)
- `BASE_URL`: Base URL for Agent Card endpoints
- `LOG_LEVEL`: Logging level (default: `INFO`)

#### PostgreSQL

- `POSTGRES_USER`: Database user (default: `a2a_user`)
- `POSTGRES_PASSWORD`: Database password (default: `a2a_password`)
- `POSTGRES_DB`: Database name (default: `a2a_db`)

### Docker Compose Configuration

Edit `docker-compose.yml` to customize:
- Port mappings
- Resource limits
- Volume mounts
- Network configuration

## API Documentation

### Executor Agent Endpoints (A2A Server)

#### GET `/`

Root endpoint providing service information.

**Response:**
```json
{
  "service": "Executor Agent",
  "protocol": "A2A",
  "version": "1.0.0",
  "status": "running"
}
```

#### GET `/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "database": "connected"
}
```

#### GET `/agent-card`

A2A Protocol Agent Card endpoint. Returns agent capabilities and endpoint information.

**Response:**
```json
{
  "name": "ExecutorAgent",
  "version": "1.0.0",
  "description": "A2A Protocol compliant executor agent...",
  "capabilities": [
    {
      "name": "generic_task_execution",
      "description": "Executes generic tasks...",
      "input_schema": {...},
      "output_schema": {...}
    }
  ],
  "endpoints": {
    "agent_card": "http://executor-agent:8000/agent-card",
    "task": "http://executor-agent:8000/task",
    "task_status": "http://executor-agent:8000/task/{task_id}",
    "task_stream": "http://executor-agent:8000/task/{task_id}/stream"
  }
}
```

#### POST `/task`

A2A Protocol task creation endpoint.

**Request Body:**
```json
{
  "message": {
    "role": "user",
    "parts": [
      {
        "type": "text",
        "text": "Task instruction"
      },
      {
        "type": "data",
        "data": {
          "task_type": "calculation",
          "parameters": {
            "expression": "10 + 20"
          }
        },
        "mime_type": "application/json"
      }
    ]
  },
  "agent_id": "planner-agent"
}
```

**Response:**
```json
{
  "task_id": "uuid-here",
  "status": "created",
  "created_at": "2024-01-01T00:00:00Z",
  "message": null
}
```

#### GET `/task/{task_id}`

A2A Protocol task status endpoint.

**Response:**
```json
{
  "task_id": "uuid-here",
  "status": "completed",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:05Z",
  "completed_at": "2024-01-01T00:00:05Z",
  "result": {
    "type": "calculation",
    "expression": "10 + 20",
    "result": 30
  },
  "message": {
    "role": "assistant",
    "parts": [...]
  }
}
```

#### GET `/task/{task_id}/stream`

A2A Protocol task streaming endpoint (Server-Sent Events).

**Response:** Server-Sent Events stream with task status updates.

## Agent Card Specification

The Agent Card follows the A2A Protocol specification and includes:

- **name**: Agent identifier
- **version**: Agent version
- **description**: Human-readable description
- **capabilities**: List of agent capabilities with input/output schemas
- **endpoints**: Available A2A Protocol endpoints
- **authentication**: Authentication requirements (none for POC)

## Task Lifecycle

Tasks progress through the following states:

1. **created**: Task created, queued for execution
2. **running**: Task execution in progress
3. **completed**: Task completed successfully
4. **failed**: Task execution failed
5. **cancelled**: Task cancelled (not implemented in POC)

### Task Execution Flow

```
User Request
    ↓
Planner Agent (LLM Planning)
    ↓
Task Plan Created
    ↓
A2A Protocol: POST /task
    ↓
Executor Agent: Task Created (status: created)
    ↓
Executor Agent: Execution Started (status: running)
    ↓
Executor Agent: Execution Complete (status: completed/failed)
    ↓
A2A Protocol: GET /task/{task_id}
    ↓
Planner Agent: Result Aggregation
    ↓
Final Result to User
```

## Usage Examples

### Example 1: Simple Calculation

**Request:**
```
"Calculate 25 multiplied by 4"
```

**Flow:**
1. Planner Agent creates plan with calculation task
2. Delegates to Executor Agent
3. Executor performs calculation: 25 * 4 = 100
4. Returns result to Planner Agent
5. Planner presents result to user

### Example 2: Text Processing

**Request:**
```
"Count the words in: The quick brown fox jumps over the lazy dog"
```

**Flow:**
1. Planner Agent identifies text processing task
2. Delegates to Executor Agent with text_processing task type
3. Executor counts words: 9 words
4. Returns structured result
5. Planner presents count to user

### Example 3: LLM-Enhanced Task

**Request:**
```
"Analyze the sentiment of: I love this product!"
```

**Flow:**
1. Planner Agent creates LLM-enhanced task
2. Delegates to Executor Agent
3. Executor uses OpenAI API for sentiment analysis
4. Returns analysis result
5. Planner presents sentiment to user

## Troubleshooting

### Issue: Services won't start

**Solution:**
- Check Docker and Docker Compose are running
- Verify ports 8000 and 5432 are not in use
- Check logs: `docker-compose logs`

### Issue: Database connection errors

**Solution:**
- Wait for PostgreSQL to be healthy: `docker-compose ps`
- Check database URL in environment variables
- Verify database initialization: `docker-compose logs postgres`

### Issue: LLM API errors

**Solution:**
- Verify Ollama is running at `http://localhost:11434/`
- Check LOCAL_LLM_URL environment variable is correct
- Verify the model name in LOCAL_LLM_MODEL is available on your server
- Test the endpoint directly: `curl http://localhost:11434/api/tags` or `curl http://localhost:11434/v1/models`
- Check logs: `docker-compose logs planner-agent executor-agent`
- For Docker, ensure `host.docker.internal` is accessible (configured in docker-compose.yml)

### Issue: Task execution fails

**Solution:**
- Check task format matches expected schema
- Verify task_type is supported
- Review executor logs: `docker-compose logs executor-agent`
- Check database for task details

### Issue: Planner Agent can't connect to Executor

**Solution:**
- Verify EXECUTOR_AGENT_URL is correct
- Check network connectivity: `docker-compose exec planner-agent ping executor-agent`
- Verify Executor Agent is healthy: `curl http://localhost:8000/health`
- Check service dependencies in docker-compose.yml

### Common Commands

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f executor-agent
docker-compose logs -f planner-agent
docker-compose logs -f postgres

# Restart a service
docker-compose restart executor-agent

# Rebuild and restart
docker-compose up --build -d

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Access database
docker-compose exec postgres psql -U a2a_user -d a2a_db

# Access Planner Agent shell
docker-compose exec planner-agent /bin/bash

# Access Executor Agent shell
docker-compose exec executor-agent /bin/bash
```

### Force Rebuild Docker Configuration

To force a complete rebuild of all Docker images and containers (useful after code changes):

```bash
# Stop and remove all containers, networks, and volumes
docker-compose down -v

# Force rebuild without cache
docker-compose build --no-cache

# Start services with rebuild
docker-compose up --build
```

**Single command sequence:**
```bash
docker-compose down -v && docker-compose build --no-cache && docker-compose up -d
```

**Rebuild specific service:**
```bash
# Rebuild executor agent only
docker-compose build --no-cache executor-agent
docker-compose up -d executor-agent

# Rebuild planner agent only
docker-compose build --no-cache planner-agent
docker-compose up -d planner-agent
```

**Remove all images and rebuild:**
```bash
# Remove all project images
docker-compose rm -f
docker image prune -f

# Rebuild everything
docker-compose build --no-cache
docker-compose up -d
```

## Cost Optimization

This POC is designed for cost-effective demonstration:

1. **Local SLM**: Uses `phi3:mini` (smallest available model) - **NO API COSTS**
2. **Token Limits**: Limited to 500 tokens per request
3. **Caching**: Agent Cards are cached
4. **Database**: Single PostgreSQL instance with minimal resources
5. **Optional LLM**: System works without LLM (rule-based fallback)
6. **Local Execution**: All LLM operations run locally, no external API calls

## A2A Protocol Compliance

This implementation follows the A2A Protocol specification:

- ✅ Agent Card discovery endpoint
- ✅ Task-based communication with unique task IDs
- ✅ Message/Part system (TextPart, DataPart)
- ✅ Task lifecycle states (created, running, completed, failed)
- ✅ HTTP/JSON-RPC 2.0 transport
- ✅ Server-Sent Events for async updates
- ✅ Proper error handling and status codes
- ✅ Persistent context via PostgreSQL

## License

This is a Proof of Concept implementation for demonstration purposes.

## References

- [A2A Protocol Specification](https://google.github.io/A2A/specification/)
- [A2A Protocol Documentation](https://a2a-protocol.org/latest/)
- [Google A2A GitHub Repository](https://github.com/google/a2a)
