# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

This is the `agents-v1` repository containing an Agentic TUI (Terminal User Interface) application that uses local LLM via Ollama to interpret natural language commands. The repository is hosted at `git@github.com:telnet2/agents-v1.git`.

## Project Structure

```
agents-v1/
├── agentic_tui/           # Main application package
│   ├── agent/             # Agent controller and orchestration
│   ├── llm/               # LLM client (Ollama integration)
│   ├── tools/             # Tool registry and built-in tools
│   └── ui/                # Terminal user interface
├── tools/                 # YAML tool definitions
├── plans/                 # Design documents
├── config.toml           # Application configuration
├── pyproject.toml        # Python project configuration
└── demo.py               # Demo script (runs without Ollama)
```

## Development Commands

### Installation
```bash
# Install in development mode
pip install -e .

# Install with all dependencies
pip install -r requirements.txt  # (if created)
```

### Running the Application
```bash
# Run with automatic Ollama setup
python -m agentic_tui.main

# Run without server management (if Ollama already running)
python -m agentic_tui.main --no-server

# Run with custom config
python -m agentic_tui.main --config custom-config.toml

# Manage models interactively
python -m agentic_tui.main models

# Run demo mode (no Ollama required)
python demo.py
```

### Testing
```bash
# Run tests (when implemented)
pytest tests/

# Run with coverage
pytest --cov=agentic_tui tests/
```

### Code Quality
```bash
# Format code
black agentic_tui/

# Type checking
mypy agentic_tui/
```

## Architecture Overview

The application follows a layered architecture:

1. **UI Layer** (`ui/interface.py`): Handles user input and display using rich/prompt_toolkit
2. **Agent Layer** (`agent/controller.py`): Orchestrates LLM requests and tool execution
3. **LLM Layer** (`llm/client.py`): Manages communication with Ollama server
4. **Tool Layer** (`tools/registry.py`): Manages and executes system commands
5. **Ollama Manager** (`ollama_manager.py`): Handles server lifecycle and model management

Key design patterns:
- **Async/Await**: All I/O operations are async for responsive UI
- **Registry Pattern**: Tools are dynamically loaded and registered
- **Mock Testing**: Demo mode uses mock LLM client for testing without Ollama
- **Lifecycle Management**: Automatic server startup/shutdown and model downloading

## Configuration

The application uses TOML configuration (`config.toml`) with sections for:
- `[llm]`: Ollama model and connection settings
- `[system]`: System prompt for the LLM
- `[tools]`: Tool loading patterns and enabled tools
- `[ui]`: UI preferences (colors, timestamps, history)

## LLM Integration

The application expects structured JSON responses from the LLM:
```json
{
  "intent": "user intent description",
  "confidence": 0.0-1.0,
  "action": {
    "tool": "tool_name",
    "command": "command_name",
    "parameters": {}
  },
  "explanation": "what this will do",
  "requires_confirmation": true/false
}
```

## Extending the Application

### Adding New Tools
Create YAML files in `tools/` directory or add to built-in tools in `tools/registry.py`

### Customizing LLM Behavior
Modify the system prompt in `config.toml` or `agent/controller.py`

### UI Customization
Modify `ui/interface.py` for display changes and color schemes

## Git Workflow

- Main branch: `main`
- Remote: `origin` at `git@github.com:telnet2/agents-v1.git`
- Commit message format: conventional commits (feat:, fix:, docs:, etc.)