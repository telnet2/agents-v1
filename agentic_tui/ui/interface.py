"""Terminal User Interface for the agentic system."""

import asyncio
from datetime import datetime
from typing import List, Optional

from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.styles import Style
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.prompt import Prompt

from agentic_tui.agent.controller import AgentController

console = Console()


class TUIInterface:
    """Terminal User Interface for interacting with the agent."""
    
    def __init__(self, agent: AgentController, config: dict):
        """Initialize the TUI interface."""
        self.agent = agent
        self.config = config
        self.history: List[str] = []
        self.session = PromptSession(history=InMemoryHistory())
        self.style = Style.from_dict({
            'prompt': '#00aa00 bold',
            'timestamp': '#888888',
        })
        self.ollama_manager = None  # Will be set by main.py
        self.show_llm_output = True  # Toggle for showing LLM responses
    
    def _get_prompt(self) -> HTML:
        """Generate the prompt with timestamp if configured."""
        timestamp = ""
        if self.config.get("show_timestamps", True):
            timestamp = f"<timestamp>[{datetime.now().strftime('%H:%M:%S')}]</timestamp> "
        return HTML(f"{timestamp}<prompt>User ></prompt> ")
    
    async def run(self):
        """Run the main TUI loop."""
        console.print("\n[green]Ready! Type your requests in natural language.[/green]\n")
        
        while True:
            try:
                # Get user input
                user_input = await self.session.prompt_async(
                    self._get_prompt(),
                    style=self.style
                )
                
                # Handle special commands
                if user_input.lower() in ['exit', 'quit', 'q']:
                    console.print("[yellow]Goodbye! 👋[/yellow]")
                    break
                
                if user_input.lower() == 'help':
                    self._show_help()
                    continue
                
                if user_input.lower() == 'models':
                    await self._manage_models()
                    continue
                
                if user_input.lower() == 'model':
                    await self._show_current_model()
                    continue
                
                if user_input.lower().startswith('switch '):
                    model_name = user_input[7:].strip()
                    await self._switch_model(model_name)
                    continue
                
                if user_input.lower() == 'history':
                    self._show_history()
                    continue
                
                if user_input.lower() == 'clear':
                    console.clear()
                    continue
                
                if user_input.lower() == 'debug':
                    self.show_llm_output = not self.show_llm_output
                    status = "ON" if self.show_llm_output else "OFF"
                    console.print(f"[yellow]🔧 LLM output display: {status}[/yellow]")
                    continue
                
                if user_input.strip() == '':
                    continue
                
                # Add to history
                self.history.append(user_input)
                if len(self.history) > self.config.get("max_history", 100):
                    self.history.pop(0)
                
                # Process with agent, passing the show_llm_output flag
                await self.agent.process_request(user_input, show_llm_output=self.show_llm_output)
                console.print()  # Add spacing
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Use 'exit' to quit properly.[/yellow]")
            except EOFError:
                break
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
        
        # Cleanup
        await self.agent.close()
    
    def _show_help(self):
        """Display help information."""
        help_table = Table(title="Available Commands", border_style="blue")
        help_table.add_column("Command", style="cyan")
        help_table.add_column("Description", style="white")
        
        help_table.add_row("help", "Show this help message")
        help_table.add_row("models", "Manage Ollama models")
        help_table.add_row("model", "Show current model")
        help_table.add_row("switch <model>", "Switch to a different model")
        help_table.add_row("debug", "Toggle LLM response display (for debugging)")
        help_table.add_row("history", "Show command history")
        help_table.add_row("clear", "Clear the screen")
        help_table.add_row("exit/quit/q", "Exit the application")
        
        console.print(help_table)
        console.print("\n[yellow]Natural Language Examples:[/yellow]")
        console.print("  • 'Show me all Python files'")
        console.print("  • 'What's the system load?'")
        console.print("  • 'List files in the current directory'")
        console.print("  • 'Read the config.toml file'")
    
    def _show_history(self):
        """Display command history."""
        if not self.history:
            console.print("[yellow]No history yet.[/yellow]")
            return
        
        history_panel = Panel(
            "\n".join(f"{i+1}. {cmd}" for i, cmd in enumerate(self.history[-10:])),
            title="Recent History (last 10)",
            border_style="blue"
        )
        console.print(history_panel)
    
    async def _manage_models(self):
        """Open model management interface."""
        if not self.ollama_manager:
            console.print("[red]Model manager not available[/red]")
            return
        
        console.print("\n[cyan]Opening model management...[/cyan]\n")
        selected = await self.ollama_manager.show_model_menu()
        
        if selected:
            if not await self.ollama_manager.model_exists(selected):
                console.print(f"\n[yellow]Downloading {selected}...[/yellow]")
                if await self.ollama_manager.pull_model(selected):
                    console.print(f"[green]✓ Model {selected} ready to use[/green]")
                    switch = Prompt.ask(
                        f"[cyan]Switch to {selected}?[/cyan]",
                        choices=["y", "n"],
                        default="n"
                    )
                    if switch.lower() == 'y':
                        await self._switch_model(selected)
            else:
                console.print(f"[green]✓ Model {selected} is already installed[/green]")
                switch = Prompt.ask(
                    f"[cyan]Switch to {selected}?[/cyan]",
                    choices=["y", "n"],
                    default="n"
                )
                if switch.lower() == 'y':
                    await self._switch_model(selected)
    
    async def _show_current_model(self):
        """Show the currently active model."""
        current_model = self.agent.llm_client.model
        console.print(f"\n[cyan]Current model:[/cyan] [green]{current_model}[/green]")
        
        if self.ollama_manager:
            # Show model info if available
            models = await self.ollama_manager.list_models()
            for model in models:
                if model.get("name") == current_model:
                    size = model.get("size", 0)
                    if size > 0:
                        size_gb = f"{size / (1024**3):.1f} GB"
                        console.print(f"[cyan]Size:[/cyan] {size_gb}")
                    modified = model.get("modified_at", "")
                    if modified:
                        console.print(f"[cyan]Last modified:[/cyan] {modified}")
                    break
    
    async def _switch_model(self, model_name: str):
        """Switch to a different model."""
        if not self.ollama_manager:
            console.print("[red]Model manager not available[/red]")
            return
        
        # Check if model exists
        if not await self.ollama_manager.model_exists(model_name):
            console.print(f"[yellow]Model {model_name} is not installed.[/yellow]")
            download = Prompt.ask(
                f"[cyan]Download {model_name}?[/cyan]",
                choices=["y", "n"],
                default="y"
            )
            if download.lower() == 'y':
                if not await self.ollama_manager.pull_model(model_name):
                    console.print("[red]Failed to download model[/red]")
                    return
            else:
                return
        
        # Switch the model
        console.print(f"[yellow]Switching to {model_name}...[/yellow]")
        self.agent.llm_client.model = model_name
        
        # Test the new model
        if await self.agent.llm_client.test_connection():
            console.print(f"[green]✓ Switched to {model_name}[/green]")
        else:
            console.print(f"[red]Failed to switch to {model_name}[/red]")