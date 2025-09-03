#!/bin/bash

echo "🚀 Agentic TUI Quick Start"
echo "========================="
echo ""

# Check if Python 3.10+ is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.10 or higher."
    exit 1
fi

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
required_version="3.10"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python $python_version detected. Python 3.10+ is required."
    exit 1
fi

echo "✅ Python $python_version detected"

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip3 install -q rich prompt-toolkit httpx pydantic typer toml pyyaml

# Check if Ollama is running
echo ""
echo "🔍 Checking Ollama status..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama is running"
    
    # Check for model
    if ollama list 2>/dev/null | grep -q "llama3.2:3b"; then
        echo "✅ Model llama3.2:3b is available"
        echo ""
        echo "🎉 Ready to run full TUI!"
        echo "Run: python3 -m agentic_tui.main"
    else
        echo "⚠️  Model llama3.2:3b not found"
        echo "Pull it with: ollama pull llama3.2:3b"
        echo ""
        echo "💡 You can still run the demo:"
        echo "Run: python3 demo.py"
    fi
else
    echo "⚠️  Ollama is not running"
    echo "Start it with: ollama serve"
    echo ""
    echo "💡 You can run the demo without Ollama:"
    echo "Run: python3 demo.py"
fi

echo ""
echo "📚 For more information, see README.md"