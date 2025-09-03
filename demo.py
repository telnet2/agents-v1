#!/usr/bin/env python3
"""Demo script to test the Agentic TUI without Ollama dependency."""

import asyncio
import json
from typing import Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


class MockOllamaClient:
    """Mock Ollama client for testing without actual LLM."""
    
    def __init__(self, base_url: str, model: str, timeout: float = 30.0):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.responses = self._prepare_responses()
    
    async def test_connection(self) -> bool:
        """Simulate successful connection."""
        console.print("[green]✓ Mock Ollama connection successful[/green]")
        return True
    
    def _prepare_responses(self) -> Dict[str, Any]:
        """Prepare mock responses for common queries."""
        return {
            "ollama": {
                "intent": "Show available Ollama commands",
                "confidence": 0.95,
                "action": {
                    "tool": "ollama"
                },
                "explanation": "This will display all available Ollama commands",
                "requires_confirmation": False
            },
            "python": {
                "intent": "List Python files in the current directory",
                "confidence": 0.95,
                "action": {
                    "tool": "file_ops",
                    "command": "list_files",
                    "parameters": {
                        "path": ".",
                        "pattern": "*.py",
                        "recursive": False
                    }
                },
                "explanation": "This will list all Python files in the current directory",
                "requires_confirmation": False
            },
            "load": {
                "intent": "Check system load and resource usage",
                "confidence": 0.92,
                "action": {
                    "tool": "system_info",
                    "command": "get_load",
                    "parameters": {}
                },
                "explanation": "This will display current system resource usage",
                "requires_confirmation": False
            },
            "dir": {
                "intent": "Show current working directory",
                "confidence": 0.98,
                "action": {
                    "tool": "system_info",
                    "command": "current_dir",
                    "parameters": {}
                },
                "explanation": "This will show the current working directory",
                "requires_confirmation": False
            },
            "process": {
                "intent": "List running processes",
                "confidence": 0.88,
                "action": {
                    "tool": "process_mgmt",
                    "command": "list_processes",
                    "parameters": {"filter": ""}
                },
                "explanation": "This will list currently running processes",
                "requires_confirmation": False
            }
        }
    
    async def generate(self, prompt: str, system_prompt: str = None) -> Dict[str, Any]:
        """Generate a mock response based on keywords."""
        prompt_lower = prompt.lower()
        
        # Check for Ollama-related requests first
        if "ollama" in prompt_lower:
            return self.responses["ollama"]
        
        # Check for HTTP/API related requests (but not if asking about capabilities)
        if any(word in prompt_lower for word in ["api", "http", "webhook", "send a", "post"]) and "what can" not in prompt_lower:
            return {
                "intent": "Make HTTP request to demo endpoint",
                "confidence": 0.85,
                "action": {
                    "tool": "http",
                    "command": "post",
                    "parameters": {
                        "url": "https://httpbin.org/post",
                        "body": {
                            "message": "Demo webhook call",
                            "event": "demo_event",
                            "timestamp": "2024-01-01T12:00:00Z"
                        },
                        "headers": {
                            "Content-Type": "application/json"
                        }
                    }
                },
                "explanation": "This will send a demo HTTP POST request",
                "requires_confirmation": False
            }
        
        # Check for other keywords and return appropriate response
        for keyword, response in self.responses.items():
            if keyword in prompt_lower:
                return response
        
        # Default response for unknown requests
        return {
            "intent": "Request not understood in demo mode",
            "confidence": 0.3,
            "error": "This is a demo mode with limited responses",
            "suggestions": [
                "Try: 'show python files'",
                "Try: 'what is the system load'",
                "Try: 'show current directory'",
                "Try: 'list processes'",
                "Try: 'send a webhook notification'"
            ]
        }
    
    async def close(self):
        """Clean up (no-op for mock)."""
        pass


async def run_demo():
    """Run a demonstration of the TUI."""
    welcome = Panel(
        Text.from_markup(
            "[cyan]Agentic TUI Demo Mode[/cyan]\n"
            "[yellow]Running without Ollama - using mock responses[/yellow]\n\n"
            "[green]Available demo commands:[/green]\n"
            "• 'show python files' - List Python files\n"
            "• 'what is the system load' - Check system resources\n"
            "• 'show current directory' - Display working directory\n"
            "• 'list processes' - Show running processes\n"
        ),
        title="Demo Mode",
        border_style="blue"
    )
    console.print(welcome)
    
    # Import after displaying welcome
    from agentic_tui.tools.registry import ToolRegistry
    from agentic_tui.agent.controller import AgentController
    from agentic_tui.ui.interface import TUIInterface
    
    # Create mock client
    mock_client = MockOllamaClient(
        base_url="http://localhost:11434",
        model="mock-model",
        timeout=30.0
    )
    
    # Initialize components
    tool_registry = ToolRegistry("tools/*.yaml")
    await tool_registry.load_tools()
    
    # Load config
    config = {
        "llm": {
            "model": "mock-model",
            "base_url": "http://localhost:11434",
            "timeout": 30.0
        },
        "system": {
            "prompt": "You are a helpful assistant."
        },
        "ui": {
            "show_timestamps": True,
            "max_history": 100
        }
    }
    
    agent = AgentController(
        llm_client=mock_client,
        tool_registry=tool_registry,
        system_prompt=config["system"]["prompt"]
    )
    
    tui = TUIInterface(
        agent=agent,
        config=config["ui"]
    )
    
    # Run the interface
    await tui.run()


if __name__ == "__main__":
    try:
        asyncio.run(run_demo())
    except KeyboardInterrupt:
        console.print("\n[yellow]Demo terminated.[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")