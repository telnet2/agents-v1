# Agentic TUI

An intelligent Terminal User Interface powered by local LLM via Ollama. This TUI allows you to interact with your system using natural language commands, with automatic Ollama server and model management.

## Features

- 🤖 Natural language command interpretation
- 🎨 Beautiful colored terminal output
- 🔧 Extensible tool system
- 🔒 Safe execution with confirmation prompts
- 📊 System monitoring and file operations
- ⚡ Async operation for responsive UI
- 🚀 **Automatic Ollama server management**
- 📦 **Built-in model downloading with progress tracking**
- 🔄 **Hot-swappable models during runtime**

## Prerequisites

- Python 3.10 or higher
- Ollama (will be auto-installed if missing)

## Quick Start

The TUI now handles everything automatically!

```bash
# Install the TUI
pip install -e .

# Run - it will handle Ollama setup automatically
python -m agentic_tui.main
```

The TUI will:
1. ✅ Check if Ollama is installed (guide you if not)
2. ✅ Start the Ollama server automatically
3. ✅ Download the required model if missing
4. ✅ Provide an interactive model selection menu

## Usage

### Basic Commands

Start the TUI:
```bash
python -m agentic_tui.main
```

Skip server management (if Ollama is already running):
```bash
python -m agentic_tui.main --no-server
```

Use custom configuration:
```bash
python -m agentic_tui.main --config my-config.toml
```

### Model Management

Manage models directly:
```bash
python -m agentic_tui.main models
```

### In-TUI Commands

Once running, use these commands:
```
help          - Show available commands
models        - Open model management menu
model         - Show current model info
switch <name> - Switch to a different model
history       - Show command history
clear         - Clear screen
exit          - Quit application
```

### Natural Language Examples
```
User > Show me all Python files in this directory
User > What's the current system load?
User > Read the config.toml file
User > List running processes
```

## Configuration

Edit `config.toml` to customize:

- **LLM settings**: Model, temperature, timeout
- **System prompt**: Customize the agent's behavior
- **Tools**: Enable/disable specific tools
- **UI**: Colors, timestamps, history size

## Architecture

```
┌─────────────────────────────────────────────────┐
│                 TUI Interface                    │
│          (User Input & Display Layer)            │
└─────────────────┬───────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────┐
│              Agent Controller                    │
│    (Command Parsing & Execution Orchestrator)    │
└─────────┬──────────────────────┬────────────────┘
          │                      │
┌─────────▼──────────┐  ┌───────▼────────────────┐
│   LLM Interface    │  │   Tool Registry         │
│  (Ollama Client)   │  │ (Executable Commands)   │
└────────┬───────────┘  └────────────────────────┘
         │
┌────────▼────────────────────────────────────────┐
│            Ollama Manager                       │
│  (Server Lifecycle & Model Management)          │
└─────────────────────────────────────────────────┘
```

## Extending with Custom Tools

Create YAML files in the `tools/` directory:

```yaml
name: my_tool
description: My custom tool
commands:
  my_command:
    description: Does something useful
    parameters:
      param1:
        type: string
        required: true
    dangerous: false
```

## Development

Run tests:
```bash
pytest tests/
```

Format code:
```bash
black agentic_tui/
```

## Troubleshooting

### Automatic Setup
The TUI now handles most setup automatically. If you encounter issues:

1. **Ollama Not Installing**: Follow the manual installation guide at https://ollama.ai/download
2. **Server Won't Start**: Try starting manually with `ollama serve`
3. **Model Download Fails**: Check your internet connection and disk space

### Manual Operations
If you prefer manual control:

```bash
# Install Ollama manually
brew install ollama  # macOS
curl -fsSL https://ollama.ai/install.sh | sh  # Linux

# Start server manually
ollama serve

# Pull models manually
ollama pull llama3.2:3b

# Run TUI without server management
python -m agentic_tui.main --no-server
```

## License

MIT