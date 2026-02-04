#!/bin/bash
# Setup script to install docker-compose standalone in WSL2
# This script installs docker-compose (standalone) to support docker-compose commands in WSL2

set -e

echo "Installing docker-compose standalone in WSL2..."

# Check if running in WSL
if [ -f /proc/version ] && grep -qi microsoft /proc/version; then
    echo "WSL environment detected"
    IS_WSL=true
else
    IS_WSL=false
fi

# Detect OS
OS="$(uname -s)"
ARCH="$(uname -m)"

# Map architecture
case "$ARCH" in
    x86_64) ARCH="x86_64" ;;
    arm64|aarch64) ARCH="aarch64" ;;
    *) echo "Unsupported architecture: $ARCH"; exit 1 ;;
esac

# Map OS - WSL2 runs Linux
if [ "$OS" = "Linux" ]; then
    OS="Linux"
else
    echo "This script is for Linux/WSL2. For Windows, use setup-docker-compose.ps1"
    exit 1
fi

# Get latest version
echo "Fetching latest docker-compose version..."
LATEST_VERSION=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep 'tag_name' | cut -d\" -f4)

if [ -z "$LATEST_VERSION" ]; then
    echo "Failed to get latest version, using v2.24.0"
    LATEST_VERSION="v2.24.0"
fi

echo "Installing docker-compose version: $LATEST_VERSION"

# Download docker-compose
DOCKER_COMPOSE_URL="https://github.com/docker/compose/releases/download/${LATEST_VERSION}/docker-compose-${OS}-${ARCH}"

# Determine install location
# In WSL2, prefer user local bin to avoid sudo
if [ -w "/usr/local/bin" ] && [ "$EUID" -eq 0 ]; then
    INSTALL_DIR="/usr/local/bin"
    NEED_SUDO=false
elif [ -w "/usr/local/bin" ]; then
    INSTALL_DIR="/usr/local/bin"
    NEED_SUDO=false
else
    INSTALL_DIR="$HOME/.local/bin"
    mkdir -p "$INSTALL_DIR"
    NEED_SUDO=false
fi

echo "Installing to: $INSTALL_DIR"

# Download docker-compose
echo "Downloading docker-compose from: $DOCKER_COMPOSE_URL"
curl -L "$DOCKER_COMPOSE_URL" -o "${INSTALL_DIR}/docker-compose" || {
    echo "Failed to download docker-compose"
    exit 1
}

# Make executable
chmod +x "${INSTALL_DIR}/docker-compose"

# Add to PATH if installed in user directory
if [ "$INSTALL_DIR" = "$HOME/.local/bin" ]; then
    # Add to PATH if not already there
    if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
        echo "Adding $INSTALL_DIR to PATH..."
        
        # Detect shell
        if [ -n "$ZSH_VERSION" ]; then
            SHELL_RC="$HOME/.zshrc"
        elif [ -n "$BASH_VERSION" ]; then
            SHELL_RC="$HOME/.bashrc"
        else
            SHELL_RC="$HOME/.profile"
        fi
        
        # Add to shell rc file
        if ! grep -q "$INSTALL_DIR" "$SHELL_RC" 2>/dev/null; then
            echo "" >> "$SHELL_RC"
            echo "# Added by docker-compose setup script" >> "$SHELL_RC"
            echo "export PATH=\"\$PATH:$INSTALL_DIR\"" >> "$SHELL_RC"
            echo "Added to $SHELL_RC"
        fi
        
        # Add to current session
        export PATH="$PATH:$INSTALL_DIR"
    fi
fi

# Verify installation
if command -v docker-compose &> /dev/null; then
    echo ""
    echo "✓ docker-compose installed successfully!"
    docker-compose --version
    echo ""
    echo "Installation location: ${INSTALL_DIR}/docker-compose"
    
    if [ "$INSTALL_DIR" = "$HOME/.local/bin" ]; then
        echo ""
        echo "Note: Added $INSTALL_DIR to your PATH in $SHELL_RC"
        echo "Please restart your terminal or run:"
        echo "  source $SHELL_RC"
        echo "  export PATH=\"\$PATH:$INSTALL_DIR\""
    fi
    
    # Check Docker Desktop WSL integration
    if [ "$IS_WSL" = true ]; then
        echo ""
        echo "WSL2 detected. To use Docker commands, ensure:"
        echo "1. Docker Desktop is running on Windows"
        echo "2. WSL integration is enabled in Docker Desktop settings:"
        echo "   Settings > Resources > WSL Integration > Enable for this distro"
        echo ""
        if command -v docker &> /dev/null; then
            echo "✓ Docker command is available"
            docker --version
        else
            echo "⚠ Docker command not found. Enable WSL integration in Docker Desktop."
        fi
    fi
else
    echo "Installation completed, but docker-compose not found in PATH"
    echo "Please add ${INSTALL_DIR} to your PATH or restart your terminal"
    if [ "$INSTALL_DIR" = "$HOME/.local/bin" ]; then
        echo "Run: export PATH=\"\$PATH:$INSTALL_DIR\""
    fi
    exit 1
fi
