# WSL2 Setup Guide for Docker Compose

This guide helps you set up `docker-compose` in WSL2 on Windows 11 Pro.

## Prerequisites

- Windows 11 Pro with WSL2 enabled
- Docker Desktop for Windows installed
- WSL2 distro (Ubuntu, Debian, etc.) installed

## Step 1: Enable Docker Desktop WSL Integration

1. Open **Docker Desktop** on Windows
2. Go to **Settings** (gear icon)
3. Navigate to **Resources** > **WSL Integration**
4. Enable integration for your WSL distro (e.g., Ubuntu)
5. Click **Apply & Restart**

## Step 2: Install docker-compose in WSL2

Open your WSL2 terminal and run:

```bash
# Navigate to project directory
cd /mnt/d/wip/ai_solutions/poc-gogle_a2a

# Make script executable
chmod +x setup-docker-compose.sh

# Run installation script
./setup-docker-compose.sh
```

Or use the WSL-specific script:

```bash
chmod +x setup-docker-compose-wsl.sh
./setup-docker-compose-wsl.sh
```

## Step 3: Verify Installation

```bash
# Check docker-compose
docker-compose --version

# Check Docker (should work if WSL integration is enabled)
docker --version

# Test Docker connectivity
docker ps
```

## Step 4: Reload Shell Configuration

If docker-compose was installed to `~/.local/bin`, reload your shell:

```bash
# For bash
source ~/.bashrc

# For zsh
source ~/.zshrc

# Or restart your WSL terminal
```

## Troubleshooting

### Issue: "docker-compose: command not found"

**Solution:**
```bash
# Check if installed
ls -la ~/.local/bin/docker-compose
# or
ls -la /usr/local/bin/docker-compose

# Add to PATH manually
export PATH="$PATH:$HOME/.local/bin"

# Verify
which docker-compose
docker-compose --version
```

### Issue: "Docker command not found" in WSL

**Solution:**
1. Ensure Docker Desktop is running on Windows
2. Check WSL integration is enabled:
   - Docker Desktop > Settings > Resources > WSL Integration
   - Enable for your distro
3. Restart Docker Desktop
4. Restart WSL terminal

### Issue: "Cannot connect to Docker daemon"

**Solution:**
```bash
# Check if Docker Desktop is running on Windows
# Restart Docker Desktop
# Restart WSL terminal

# Verify Docker socket
ls -la /var/run/docker.sock
```

### Manual Installation (Alternative)

If the script doesn't work, install manually:

```bash
# Download docker-compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

# Make executable
sudo chmod +x /usr/local/bin/docker-compose

# Verify
docker-compose --version
```

## Quick Test

After setup, test the installation:

```bash
# Navigate to project
cd /mnt/d/wip/ai_solutions/poc-gogle_a2a

# Start services
docker-compose up --build
```

## Notes

- Docker Desktop must be running on Windows for Docker commands to work in WSL2
- WSL integration must be enabled for your specific distro
- docker-compose is installed in the WSL distro, not on Windows
- Use forward slashes in WSL paths: `/mnt/d/...` not `D:\...`
