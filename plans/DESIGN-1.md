# Agentic TUI Design Document v1

## Overview

An intelligent Terminal User Interface that leverages a locally-hosted LLM (via Ollama) to interpret natural language commands and execute system operations. The TUI acts as an intelligent agent between the user and the system, translating intent into action.

## Technology Stack

**Language**: Python 3.10+
- Rich ecosystem for TUI libraries and LLM integration
- Excellent support for async operations
- Strong tooling for system operations

**Key Libraries**:
- `rich`: Beautiful terminal rendering with colors and formatting
- `prompt_toolkit`: Advanced input handling and auto-completion
- `httpx`: Async HTTP client for Ollama API communication
- `pydantic`: Data validation and structured output parsing
- `typer`: CLI framework for configuration management
- `toml`: Configuration file parsing

## Architecture

### Component Overview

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
└────────────────────┘  └────────────────────────┘
```

### Core Components

1. **TUI Interface** (`tui/interface.py`)
   - Handles user input with rich formatting
   - Displays agent responses with syntax highlighting
   - Shows command execution results with appropriate colors
   - Provides real-time status updates

2. **Agent Controller** (`agent/controller.py`)
   - Maintains conversation context
   - Routes user input to LLM
   - Parses structured LLM responses
   - Executes commands via Tool Registry
   - Handles error recovery

3. **LLM Interface** (`llm/client.py`)
   - Manages connection to Ollama server
   - Formats prompts with system instructions
   - Validates model availability
   - Handles streaming responses

4. **Tool Registry** (`tools/registry.py`)
   - Dynamically loads tool definitions
   - Validates command parameters
   - Executes system operations safely
   - Returns structured results

## Configuration Schema

```toml
# config.toml
[llm]
model = "llama3.2:3b"  # Ollama model to use
base_url = "http://localhost:11434"
timeout = 30.0
temperature = 0.7
max_tokens = 2000

[system]
prompt = """You are an intelligent terminal assistant that helps users execute system commands.
You interpret natural language requests and translate them into structured commands.
Always respond with valid JSON in the specified format."""

[tools]
pattern = "tools/*.yaml"  # Pattern for tool definition files
enabled = ["file_ops", "system_info", "process_mgmt"]

[ui]
theme = "monokai"
show_timestamps = true
enable_syntax_highlighting = true
max_history = 100
```

## LLM Prompt Engineering

### System Prompt Template

```python
SYSTEM_PROMPT = """You are an intelligent terminal assistant with access to system tools.

Your role:
1. Understand the user's intent from natural language
2. Determine which tool(s) to use
3. Extract necessary parameters
4. Respond with structured JSON

Available tools:
{tool_descriptions}

Response format:
{
  "intent": "Brief description of understood intent",
  "confidence": 0.0-1.0,
  "action": {
    "tool": "tool_name",
    "command": "specific_command",
    "parameters": {
      "param1": "value1",
      "param2": "value2"
    }
  },
  "explanation": "What this will do",
  "requires_confirmation": true/false
}

If you cannot fulfill the request, respond with:
{
  "intent": "understood intent",
  "confidence": 0.0-1.0,
  "error": "explanation of why",
  "suggestions": ["alternative1", "alternative2"]
}
"""
```

### Structured Output Format

```json
{
  "intent": "List all Python files in the current directory",
  "confidence": 0.95,
  "action": {
    "tool": "file_ops",
    "command": "list_files",
    "parameters": {
      "path": ".",
      "pattern": "*.py",
      "recursive": false
    }
  },
  "explanation": "This will list all Python files in the current directory",
  "requires_confirmation": false
}
```

## Tool Definition Format

```yaml
# tools/file_ops.yaml
name: file_ops
description: File system operations
commands:
  list_files:
    description: List files in a directory
    parameters:
      path:
        type: string
        description: Directory path
        default: "."
      pattern:
        type: string
        description: File pattern (glob)
        required: false
      recursive:
        type: boolean
        description: Search recursively
        default: false
    dangerous: false
    
  delete_file:
    description: Delete a file
    parameters:
      path:
        type: string
        description: File to delete
        required: true
    dangerous: true
    requires_confirmation: true
```

## Demo Scenario

### Example Interaction Flow

```
User > "Show me all Python files in this project"

Agent > Understanding: List Python files in project
        Executing: file_ops.list_files(pattern="*.py", recursive=true)
        
        Found 12 Python files:
        ├── main.py
        ├── config.py
        ├── agent/
        │   ├── __init__.py
        │   └── controller.py
        ├── llm/
        │   ├── __init__.py
        │   └── client.py
        └── tools/
            ├── __init__.py
            └── registry.py

User > "What's the system load?"

Agent > Understanding: Check system resource usage
        Executing: system_info.get_load()
        
        System Load:
        • CPU: 23.4% (4 cores)
        • Memory: 8.2 GB / 16.0 GB (51.2%)
        • Disk: 234.5 GB / 500.0 GB (46.9%)
        • Load Average: 1.23, 1.45, 1.67

User > "Kill the process using port 8080"

Agent > Understanding: Terminate process on port 8080
        ⚠️  This action requires confirmation
        Executing: process_mgmt.kill_by_port(port=8080)
        
        Confirm killing process 'node' (PID: 12345) on port 8080? [y/N]
```

## UI Design

### Color Scheme

- **User Input**: Cyan
- **Agent Understanding**: Blue
- **Executing**: Yellow
- **Success**: Green
- **Warning**: Orange
- **Error**: Red
- **Data/Output**: White
- **System Info**: Magenta

### Layout

```
╭─────────────────────────────────────────────────────╮
│ Agentic TUI v1.0 | Model: llama3.2:3b | Connected   │
├─────────────────────────────────────────────────────┤
│                                                     │
│ [12:34:56] User > Show me Python files             │
│ [12:34:57] Agent > Listing Python files...         │
│            Found 12 files:                         │
│            • main.py                               │
│            • config.py                             │
│            • ...                                   │
│                                                     │
│ [12:35:02] User > _                                │
│                                                     │
├─────────────────────────────────────────────────────┤
│ Ready | History: 2 | Tools: 3 loaded | Ctrl+C: Exit│
╰─────────────────────────────────────────────────────╯
```

## Error Handling

1. **LLM Connection Errors**: Graceful fallback with retry logic
2. **Invalid JSON Response**: Request clarification from LLM
3. **Tool Execution Failure**: Detailed error messages with suggestions
4. **Dangerous Operations**: Mandatory confirmation prompts
5. **Model Unavailable**: Suggest alternative models or download instructions

## Security Considerations

1. **Sandboxing**: Tools operate with restricted permissions
2. **Confirmation**: Dangerous operations require explicit user confirmation
3. **Audit Logging**: All executed commands are logged
4. **Parameter Validation**: Input sanitization before execution
5. **Rate Limiting**: Prevent resource exhaustion from rapid requests

## Performance Optimizations

1. **Async Operations**: Non-blocking LLM calls and tool execution
2. **Response Streaming**: Display partial results as they arrive
3. **Context Caching**: Maintain conversation context efficiently
4. **Tool Preloading**: Load tool definitions at startup
5. **Connection Pooling**: Reuse HTTP connections to Ollama

## Extension Points

1. **Custom Tools**: Drop YAML files in tools directory
2. **Model Selection**: Switch models via configuration
3. **Theme Customization**: Modify colors and formatting
4. **Plugin System**: Future support for Python plugins
5. **Export Capabilities**: Save session history and results

## Next Steps

1. Implement core agent controller
2. Create LLM client with Ollama integration
3. Build basic tool registry with file operations
4. Develop TUI interface with rich formatting
5. Add configuration management
6. Create demo tools and test scenarios
7. Package for easy installation and distribution