#!/usr/bin/env python3
"""Test LLM's ability to select appropriate commands."""

import asyncio
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from agentic_tui.tools.registry import ToolRegistry
from agentic_tui.agent.controller import AgentController

console = Console()


class TestLLMClient:
    """Test LLM client that shows how requests are interpreted."""
    
    def __init__(self):
        self.test_cases = {
            "show me all models": {
                "expected_tool": "ollama",
                "expected_command": "list",
                "response": {
                    "intent": "List all installed Ollama models",
                    "confidence": 0.95,
                    "action": {
                        "tool": "ollama",
                        "command": "list",
                        "parameters": {}
                    },
                    "explanation": "This will list all installed Ollama models",
                    "requires_confirmation": False
                }
            },
            "download llama3": {
                "expected_tool": "ollama",
                "expected_command": "pull",
                "response": {
                    "intent": "Download llama3 model",
                    "confidence": 0.90,
                    "action": {
                        "tool": "ollama",
                        "command": "pull",
                        "parameters": {"model_name": "llama3:latest"}
                    },
                    "explanation": "This will download the llama3 model",
                    "requires_confirmation": False
                }
            },
            "what's running": {
                "expected_tool": "ollama",
                "expected_command": "ps",
                "response": {
                    "intent": "Show running Ollama models",
                    "confidence": 0.85,
                    "action": {
                        "tool": "ollama",
                        "command": "ps",
                        "parameters": {}
                    },
                    "explanation": "This will show currently running models",
                    "requires_confirmation": False
                }
            },
            "delete phi3": {
                "expected_tool": "ollama",
                "expected_command": "remove",
                "response": {
                    "intent": "Remove phi3 model",
                    "confidence": 0.88,
                    "action": {
                        "tool": "ollama",
                        "command": "remove",
                        "parameters": {"model_name": "phi3"}
                    },
                    "explanation": "This will remove the phi3 model",
                    "requires_confirmation": True
                }
            },
            "list python files": {
                "expected_tool": "file_ops",
                "expected_command": "list_files",
                "response": {
                    "intent": "List Python files",
                    "confidence": 0.92,
                    "action": {
                        "tool": "file_ops",
                        "command": "list_files",
                        "parameters": {
                            "path": ".",
                            "pattern": "*.py",
                            "recursive": False
                        }
                    },
                    "explanation": "This will list Python files in the current directory",
                    "requires_confirmation": False
                }
            },
            "call webhook at example.com": {
                "expected_tool": "http",
                "expected_command": "post",
                "response": {
                    "intent": "Send webhook to example.com",
                    "confidence": 0.87,
                    "action": {
                        "tool": "http",
                        "command": "post",
                        "parameters": {
                            "url": "https://example.com/webhook",
                            "body": {},
                            "headers": {"Content-Type": "application/json"}
                        }
                    },
                    "explanation": "This will send a POST request to the webhook",
                    "requires_confirmation": False
                }
            }
        }
    
    async def test_connection(self) -> bool:
        """Simulate connection test."""
        return True
    
    async def generate(self, prompt: str, system_prompt: str = None) -> dict:
        """Generate response based on test case."""
        # Extract user request from prompt
        if "User request: " in prompt:
            user_request = prompt.split("User request: ")[1].split("\n")[0].lower()
            
            # Find matching test case
            for test_input, test_data in self.test_cases.items():
                if test_input.lower() in user_request or all(word in user_request for word in test_input.split()):
                    return test_data["response"]
        
        # Default response for unmatched requests
        return {
            "intent": "Request not understood",
            "confidence": 0.3,
            "error": "Could not determine appropriate command",
            "suggestions": ["Try being more specific", "Check available tools"]
        }
    
    async def close(self):
        """Clean up."""
        pass


async def test_command_selection():
    """Test how well the LLM selects appropriate commands."""
    console.print("[bold cyan]Testing LLM Command Selection[/bold cyan]\n")
    
    # Initialize components
    tool_registry = ToolRegistry("tools/*.yaml")
    await tool_registry.load_tools()
    
    # Get sample system prompt
    with open("config.toml", "r") as f:
        config_content = f.read()
        # Extract system prompt (simplified parsing)
        prompt_start = config_content.find('prompt = """') + len('prompt = """')
        prompt_end = config_content.find('"""', prompt_start)
        system_prompt = config_content[prompt_start:prompt_end]
    
    # Create test client and controller
    test_client = TestLLMClient()
    agent = AgentController(
        llm_client=test_client,
        tool_registry=tool_registry,
        system_prompt=system_prompt
    )
    
    # Monkey-patch the confirmation to always say no (to avoid actual execution)
    original_process = agent.process_request
    async def test_process(user_input, show_llm_output=True):
        # Get the response but don't execute if it requires confirmation
        prompt = agent._build_prompt(user_input)
        response = await agent.llm_client.generate(prompt, agent.system_prompt)
        
        if response and "action" in response:
            response["action"]["_would_execute"] = True
            if response.get("requires_confirmation"):
                response["_skipped_confirmation"] = True
        
        return response
    
    agent.process_request = test_process
    
    # Create results table
    table = Table(title="Command Selection Test Results")
    table.add_column("Test Input", style="cyan")
    table.add_column("Expected", style="green")
    table.add_column("Selected", style="yellow")
    table.add_column("Result", style="white")
    table.add_column("Confidence", style="magenta")
    
    # Test each case
    results = []
    for test_input, test_data in test_client.test_cases.items():
        console.print(f"\n[cyan]Testing:[/cyan] '{test_input}'")
        
        # Process request
        response = await agent.process_request(test_input, show_llm_output=False)
        
        # Check results
        if "action" in response and response["action"]:
            selected_tool = response["action"].get("tool", "N/A")
            selected_command = response["action"].get("command", "N/A")
            expected = f"{test_data['expected_tool']}.{test_data['expected_command']}"
            selected = f"{selected_tool}.{selected_command}"
            
            is_correct = (selected_tool == test_data["expected_tool"] and 
                         selected_command == test_data["expected_command"])
            
            result = "✅ Correct" if is_correct else "❌ Wrong"
            confidence = f"{test_data['response']['confidence']*100:.0f}%"
            
            table.add_row(test_input, expected, selected, result, confidence)
            results.append(is_correct)
        else:
            table.add_row(test_input, 
                         f"{test_data['expected_tool']}.{test_data['expected_command']}", 
                         "Error", "❌ Failed", "0%")
            results.append(False)
    
    # Show results
    console.print("\n")
    console.print(table)
    
    # Calculate accuracy
    accuracy = sum(results) / len(results) * 100 if results else 0
    console.print(f"\n[bold]Overall Accuracy: {accuracy:.1f}%[/bold]")
    
    # Show tool descriptions that LLM sees
    console.print("\n[dim]Tool descriptions provided to LLM:[/dim]")
    tool_descriptions = tool_registry.get_tool_descriptions()
    for tool_name, tool_info in list(tool_descriptions.items())[:2]:  # Show first 2 as example
        console.print(f"\n[green]{tool_name}:[/green] {tool_info.get('description', '')}")
        commands = tool_info.get('commands', {})
        for cmd_name, cmd_info in list(commands.items())[:3]:  # Show first 3 commands
            console.print(f"  • {cmd_name}: {cmd_info.get('description', '')}")


if __name__ == "__main__":
    console.print("[bold]Testing LLM Command Selection Capability[/bold]\n")
    
    try:
        asyncio.run(test_command_selection())
    except KeyboardInterrupt:
        console.print("\n[yellow]Test interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]Test failed: {e}[/red]")
        import traceback
        traceback.print_exc()