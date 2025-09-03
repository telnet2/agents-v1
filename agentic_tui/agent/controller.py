"""Agent controller for orchestrating LLM and tool execution."""

import json
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from agentic_tui.llm.client import OllamaClient
from agentic_tui.tools.registry import ToolRegistry

console = Console()


class AgentController:
    """Controls the agent's decision-making and execution flow."""
    
    def __init__(self, llm_client: OllamaClient, tool_registry: ToolRegistry, system_prompt: str):
        """Initialize the agent controller."""
        self.llm_client = llm_client
        self.tool_registry = tool_registry
        self.system_prompt = system_prompt
        self.context: List[Dict[str, str]] = []
    
    def _build_prompt(self, user_input: str) -> str:
        """Build a complete prompt with tool descriptions."""
        tool_descriptions = self.tool_registry.get_tool_descriptions()
        
        # Create a more LLM-friendly format with examples
        tools_text = self._format_tools_for_llm(tool_descriptions)
        
        enhanced_prompt = f"""{self.system_prompt}

Available tools and their commands:
{tools_text}

Based on the user's request, select the most appropriate tool and command.
Consider:
- Intent: What is the user trying to accomplish?
- Context: Are there specific names, parameters, or values mentioned?
- Action: Which tool.command best matches the intent?

User request: {user_input}

Respond with valid JSON following the specified format."""
        
        return enhanced_prompt
    
    def _format_tools_for_llm(self, tool_descriptions: dict) -> str:
        """Format tool descriptions in a more LLM-friendly way."""
        formatted = []
        
        for tool_name, tool_info in tool_descriptions.items():
            formatted.append(f"\n{tool_name}: {tool_info.get('description', '')}")
            
            commands = tool_info.get('commands', {})
            for cmd_name, cmd_info in commands.items():
                desc = cmd_info.get('description', '')
                formatted.append(f"  - {tool_name}.{cmd_name}: {desc}")
                
                # Add parameter hints for common parameters
                params = cmd_info.get('parameters', {})
                if params:
                    param_list = []
                    for param_name, param_info in params.items():
                        if param_info.get('required', False):
                            param_list.append(f"{param_name}*")
                        else:
                            param_list.append(param_name)
                    if param_list:
                        formatted.append(f"      Parameters: {', '.join(param_list)}")
        
        return '\n'.join(formatted)
    
    async def process_request(self, user_input: str, show_llm_output: bool = True) -> Dict[str, Any]:
        """Process a user request through the LLM and execute actions."""
        # Add to context
        self.context.append({"role": "user", "content": user_input})
        
        # Build and send prompt
        prompt = self._build_prompt(user_input)
        
        console.print("[blue]🤔 Understanding request...[/blue]")
        
        # Get LLM response
        response = await self.llm_client.generate(prompt, self.system_prompt)
        
        # Show raw LLM output if enabled and no error
        if show_llm_output and response and not response.get("error"):
            # Display the raw JSON response in a panel
            raw_json = json.dumps(response, indent=2)
            syntax = Syntax(raw_json, "json", theme="monokai", line_numbers=False)
            console.print(Panel(
                syntax, 
                title="🤖 LLM Response", 
                border_style="dim blue",
                expand=False
            ))
            console.print()  # Add spacing
        
        if "error" in response:
            console.print(f"[red]❌ LLM Error: {response['error']}[/red]")
            return response
        
        # Display intent
        if "intent" in response:
            console.print(f"[cyan]💡 Intent: {response['intent']}[/cyan]")
            if "confidence" in response:
                confidence_pct = response['confidence'] * 100
                color = "green" if confidence_pct > 80 else "yellow" if confidence_pct > 60 else "red"
                console.print(f"[{color}]   Confidence: {confidence_pct:.1f}%[/{color}]")
        
        # Handle errors
        if "error" in response and "action" not in response:
            console.print(f"[red]❌ {response['error']}[/red]")
            if "suggestions" in response:
                console.print("[yellow]💡 Suggestions:[/yellow]")
                for suggestion in response['suggestions']:
                    console.print(f"  • {suggestion}")
            return response
        
        # Execute action if present
        if "action" in response:
            action = response["action"]
            
            # Check if this is an informational request (no command specified)
            if "command" not in action:
                # Show available commands for the tool
                if "tool" in action and action["tool"] in self.tool_registry.tools:
                    tool = self.tool_registry.tools[action["tool"]]
                    console.print(f"\n[cyan]Available commands for {action['tool']}:[/cyan]")
                    console.print(f"[dim]{tool.get('description', '')}[/dim]\n")
                    
                    commands = tool.get("commands", {})
                    for cmd_name, cmd_data in commands.items():
                        desc = cmd_data.get("description", "No description")
                        console.print(f"  [green]• {cmd_name}[/green]: {desc}")
                        params = cmd_data.get("parameters", {})
                        if params:
                            for param_name, param_info in params.items():
                                required = param_info.get("required", False)
                                param_desc = param_info.get("description", "")
                                req_marker = "[red]*[/red]" if required else ""
                                console.print(f"      - {param_name}{req_marker}: {param_desc}")
                    
                    console.print("\n[dim]* = required parameter[/dim]")
                    return {"info_displayed": True}
                else:
                    console.print("[yellow]⚠ No specific tool or command provided[/yellow]")
                    return {"error": "No command specified"}
            
            # Check for confirmation
            if response.get("requires_confirmation", False):
                console.print(f"[yellow]⚠️  {response.get('explanation', 'This action requires confirmation')}[/yellow]")
                confirm = console.input("[yellow]Proceed? (y/N): [/yellow]").lower()
                if confirm != 'y':
                    console.print("[red]Cancelled by user[/red]")
                    return {"cancelled": True}
            
            console.print(f"[yellow]⚡ Executing: {action['tool']}.{action['command']}[/yellow]")
            
            # Execute the tool
            result = await self.tool_registry.execute(
                action["tool"],
                action["command"],
                action.get("parameters", {})
            )
            
            if result["success"]:
                console.print("[green]✅ Success![/green]")
                if "output" in result:
                    self._display_output(result["output"])
            else:
                console.print(f"[red]❌ Execution failed: {result.get('error', 'Unknown error')}[/red]")
            
            return result
        
        return response
    
    def _display_output(self, output: Any):
        """Display command output with appropriate formatting."""
        if isinstance(output, dict):
            json_str = json.dumps(output, indent=2)
            syntax = Syntax(json_str, "json", theme="monokai")
            console.print(Panel(syntax, title="Output", border_style="green"))
        elif isinstance(output, list):
            console.print("[green]Results:[/green]")
            for item in output:
                console.print(f"  • {item}")
        else:
            console.print(Panel(str(output), title="Output", border_style="green"))
    
    async def close(self):
        """Clean up resources."""
        await self.llm_client.close()