# Google Agent2Agent (A2A) Protocol POC

A complete working Proof of Concept demonstrating the Google Agent2Agent (A2A) Protocol for standardized communication between intelligent systems.

## Overview

This POC implements a two-agent system:

- **Planner Agent (A2A Client)**: Receives user requests, creates execution plans using LLM, and delegates tasks
- **Executor Agent (A2A Server)**: Processes delegated tasks and returns structured results

Agents communicate via the A2A Protocol, enabling task delegation, shared memory, and coordination across environments with persistent context.

## Architecture

```
┌─────────────────┐         A2A Protocol          ┌─────────────────┐
│  Planner Agent  │ ────────────────────────────> │ Executor Agent  │
│  (A2A Client)   │  HTTP/JSON-RPC 2.0 + SSE      │ (A2A Server)    │
│                 │ <──────────────────────────── │                 │
└────────┬────────┘      Task Delegation          └────────┬────────┘
         │                                                 │
         └──────────────────┬────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │  PostgreSQL 16 │
                    │  (Persistence) │
                    └────────────────┘
```

## Quick Start

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+ (or docker-compose standalone)
- Local SLM server running at `http://localhost:11434/` (Ollama default port)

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
```

**Linux/Mac:**
```bash
# Run the setup script
chmod +x setup-docker-compose.sh
./setup-docker-compose.sh
```

**Windows (PowerShell - Native Windows):**
```powershell
# Run as Administrator
.\setup-docker-compose.ps1
```

**Windows (Command Prompt - Native Windows):**
```cmd
# Run as Administrator
setup-docker-compose.bat
```

**Manual Installation (Linux/Mac/WSL2):**
```bash
# Download and install docker-compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

**Verify Installation:**
```bash
docker-compose --version
```

**For WSL2 Users:**
- See [WSL2-SETUP.md](WSL2-SETUP.md) for detailed WSL2 setup instructions
- Ensure Docker Desktop is running on Windows
- Enable WSL integration in Docker Desktop settings

The setup scripts automatically:
- Detect your OS and architecture (including WSL2)
- Download the latest docker-compose standalone binary
- Install it to the appropriate location
- Add it to your PATH

### Setup

1. **Install docker-compose standalone** (if not already available):

```bash
# Linux/Mac
chmod +x setup-docker-compose.sh
./setup-docker-compose.sh

# Windows PowerShell (Run as Administrator)
.\setup-docker-compose.ps1

# Windows Command Prompt (Run as Administrator)
setup-docker-compose.bat
```

Verify installation:
```bash
docker-compose --version
```

2. **Start your local SLM server** (must be running before starting the POC):

The POC uses the smallest available model `phi3:mini` by default. Ensure Ollama is running and accessible at `http://localhost:11434/`.

3. **Set environment variables** (optional):

```bash
export LOCAL_LLM_URL=http://localhost:11434
# export LOCAL_LLM_MODEL=phi3:mini
export LOCAL_LLM_MODEL=omic-embed-text

```

Available models: `phi3:mini`, `mistral-small`, `mistral-small`, `thewindmom/llama3-med42-8b`, `mistral-small`

4. **Start all services**:

```bash
docker-compose up --build
```

5. **Verify services are running**:

```bash
# Check health
curl http://localhost:8000/health

# Get Agent Card
curl http://localhost:8000/agent-card
```

6. **Use the Planner Agent**:

```bash
# Interactive mode
docker-compose exec planner-agent python -m src.main

# CLI mode
docker-compose exec planner-agent python -m src.main 
```

## Usage Examples

### Example 1: Calculation

```bash
docker-compose exec planner-agent python -m src.main "Calculate 10 + 20"
```

### Example 2: Text Processing

```bash
docker-compose exec planner-agent python -m src.main "Count words in: The quick brown fox"
```

### Example 3: LLM-Enhanced Task

```bash
docker-compose exec planner-agent python -m src.main "Analyze sentiment: I love this product!"
```

## Force Rebuild Docker Configuration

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
docker-compose build --no-cache executor-agent
docker-compose build --no-cache planner-agent
docker-compose up -d
```

## Planner Agent Prompt Examples

When running the Planner Agent in interactive mode, you can submit various types of requests:

### Mathematical Calculations
```
Calculate 25 multiplied by 4
What is 100 divided by 5?
Compute the sum of 15, 30, and 45
Calculate 10 * 5 + 20
```

### Text Processing
```
Count the words in: The quick brown fox jumps over the lazy dog
Convert this to uppercase: hello world
Analyze this text: I am feeling great today
Count characters in: Hello World
```

### Data Operations
```
Process this list: [1, 2, 3, 4, 5] and return only even numbers
Transform the data: {"name": "John", "age": 30}
```

### LLM-Enhanced Tasks
```
Analyze the sentiment of: I love this new product!
Summarize: The weather is beautiful today and I'm going for a walk
Explain what A2A Protocol means in simple terms
What is the meaning of artificial intelligence?
```

### Complex Multi-Step Tasks
```
First calculate 10 * 5, then add 20 to the result
Count words in "Hello World" and then multiply by 2
```

### Example Interactive Session

```bash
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

## Project Structure

```
poc-gogle_a2a/
├── planner-agent/          # A2A Client
│   ├── src/
│   ├── requirements.txt
│   └── Dockerfile
├── executor-agent/         # A2A Server
│   ├── src/
│   ├── requirements.txt
│   └── Dockerfile
├── database/
│   └── init.sql           # PostgreSQL schema
├── docker-compose.yml
├── requirements.md        # Complete documentation
└── README.md              # This file
```

## API Endpoints

### Executor Agent (A2A Server)

- `GET /` - Service information
- `GET /health` - Health check
- `GET /agent-card` - A2A Agent Card
- `POST /task` - Create task
- `GET /task/{task_id}` - Get task status
- `GET /task/{task_id}/stream` - Stream task updates (SSE)

## Features

- ✅ A2A Protocol compliant communication
- ✅ Agent Card discovery
- ✅ Task delegation and execution
- ✅ Persistent context via PostgreSQL
- ✅ LLM-enhanced task planning and execution
- ✅ Server-Sent Events for async updates
- ✅ Dockerized complete solution
- ✅ Cost-optimized for POC demonstration

## Configuration

Key environment variables:

- `LOCAL_LLM_URL`: Local SLM server URL (default: `http://localhost:11434`)
- `LOCAL_LLM_MODEL`: Model to use (default: `phi3:mini`)
  - Available: `phi3:mini`, `mistral-small`, `mistral-small`, `thewindmom/llama3-med42-8b`, `mistral-small`
- `EXECUTOR_AGENT_URL`: Executor Agent URL (default: `http://executor-agent:8000`)
- `DATABASE_URL`: PostgreSQL connection string
- `LOG_LEVEL`: Logging level (default: `INFO`)

## Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs

# Restart services
docker-compose restart
```

### Database connection issues

```bash
# Check PostgreSQL health
docker-compose ps postgres

# View database logs
docker-compose logs postgres
```

### LLM API errors

- Verify Ollama is running at `http://localhost:11434/`
- Check `LOCAL_LLM_URL` environment variable is correct
- Verify the model name in `LOCAL_LLM_MODEL` is available on your server
- Test the endpoint directly: `curl http://localhost:11434/api/tags` or `curl http://localhost:11434/v1/models`

For detailed troubleshooting, see [requirements.md](requirements.md).

## Documentation

- **[requirements.md](requirements.md)**: Complete documentation with setup instructions, API docs, and troubleshooting
- **[A2A Protocol Specification](https://google.github.io/A2A/specification/)**: Official protocol documentation

## Cost Optimization

This POC is designed for cost-effective demonstration:

- Uses local SLM (`phi3:mini` - smallest available model)
- No API costs - runs entirely locally
- Limited token usage (500 tokens per request)
- Works without LLM (rule-based fallback)
- Minimal resource requirements

## Development

### Running Locally (without Docker)

1. Install dependencies:

```bash
cd planner-agent && pip install -r requirements.txt
cd ../executor-agent && pip install -r requirements.txt
```

2. Start PostgreSQL:

```bash
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=a2a_user \
  -e POSTGRES_PASSWORD=a2a_password \
  -e POSTGRES_DB=a2a_db \
  -v $(pwd)/database/init.sql:/docker-entrypoint-initdb.d/init.sql \
  postgres:16
```

3. Set environment variables and run:

```bash
# Terminal 1: Executor Agent
cd executor-agent
export DATABASE_URL=postgresql://a2a_user:a2a_password@localhost:5432/a2a_db
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Planner Agent
cd planner-agent
export EXECUTOR_AGENT_URL=http://localhost:8000
python -m src.main
```

## License

This is a Proof of Concept implementation for demonstration purposes.

## References

- [A2A Protocol Specification](https://google.github.io/A2A/specification/)
- [A2A Protocol Documentation](https://a2a-protocol.org/latest/)
- [Google A2A GitHub](https://github.com/google/a2a)
