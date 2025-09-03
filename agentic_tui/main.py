#!/usr/bin/env python3
"""Main entry point for the Agentic TUI application."""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import toml
import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt

from agentic_tui.agent.controller import AgentController
from agentic_tui.llm.client import OllamaClient
from agentic_tui.ollama_manager import OllamaManager
from agentic_tui.tools.registry import ToolRegistry
from agentic_tui.ui.interface import TUIInterface

app = typer.Typer(help="Agentic TUI - Natural language terminal interface")
console = Console()


def load_config(config_path: Path) -> dict:
    """Load configuration from TOML file."""
    if not config_path.exists():
        console.print(f"[red]Config file not found: {config_path}[/red]")
        sys.exit(1)
    
    try:
        return toml.load(config_path)
    except Exception as e:
        console.print(f"[red]Error loading config: {e}[/red]")
        sys.exit(1)


async def setup_ollama(config: dict) -> OllamaManager:
    """Setup Ollama server and ensure model is available."""
    manager = OllamaManager(config["llm"]["base_url"])
    
    # Check if Ollama is installed
    if not await manager.is_installed():
        console.print("[red]✗ Ollama is not installed[/red]")
        await manager.install_ollama()
        sys.exit(1)
    
    # Start server if not running
    if not await manager.is_running():
        console.print("[yellow]Ollama server is not running. Starting it now...[/yellow]")
        if not await manager.start_server():
            console.print("[red]✗ Failed to start Ollama server[/red]")
            console.print("[yellow]Try starting it manually with: ollama serve[/yellow]")
            sys.exit(1)
    
    # Check/download model
    model_name = config["llm"]["model"]
    if not await manager.model_exists(model_name):
        console.print(f"\n[yellow]Model '{model_name}' is not installed.[/yellow]")
        
        # Show model menu
        console.print("\n[cyan]Available options:[/cyan]")
        console.print(f"1. Download '{model_name}' (recommended)")
        console.print("2. Choose a different model")
        console.print("3. Exit")
        
        choice = Prompt.ask(
            "[cyan]Your choice[/cyan]",
            choices=["1", "2", "3"],
            default="1"
        )
        
        if choice == "1":
            if not await manager.pull_model(model_name):
                console.print("[red]✗ Failed to download model[/red]")
                sys.exit(1)
        elif choice == "2":
            # Show model selection menu
            selected_model = await manager.show_model_menu()
            if selected_model:
                if not await manager.model_exists(selected_model):
                    if not await manager.pull_model(selected_model):
                        console.print("[red]✗ Failed to download model[/red]")
                        sys.exit(1)
                # Update config with selected model
                config["llm"]["model"] = selected_model
                console.print(f"[green]✓ Using model: {selected_model}[/green]")
            else:
                console.print("[yellow]No model selected. Exiting.[/yellow]")
                sys.exit(0)
        else:
            console.print("[yellow]Exiting...[/yellow]")
            sys.exit(0)
    
    return manager


async def run_tui(config: dict):
    """Run the main TUI application."""
    # Setup Ollama
    ollama_manager = await setup_ollama(config)
    
    try:
        # Initialize components
        llm_client = OllamaClient(
            base_url=config["llm"]["base_url"],
            model=config["llm"]["model"],
            timeout=config["llm"]["timeout"]
        )
        
        # Test LLM connection
        if not await llm_client.test_connection():
            console.print("[red]Failed to connect to Ollama after setup.[/red]")
            sys.exit(1)
        
        tool_registry = ToolRegistry(config["tools"]["pattern"])
        await tool_registry.load_tools()
        
        agent = AgentController(
            llm_client=llm_client,
            tool_registry=tool_registry,
            system_prompt=config["system"]["prompt"]
        )
        
        tui = TUIInterface(
            agent=agent,
            config=config["ui"]
        )
        
        # Display welcome message
        welcome = Panel(
            Text.from_markup(
                f"[cyan]Agentic TUI v0.1.0[/cyan]\n"
                f"[green]Model:[/green] {config['llm']['model']}\n"
                f"[green]Server:[/green] {config['llm']['base_url']}\n"
                f"[green]Tools:[/green] {len(tool_registry.tools)} loaded\n"
                f"[yellow]Type 'help' for assistance, 'models' to manage models, 'exit' to quit[/yellow]"
            ),
            title="Welcome",
            border_style="blue"
        )
        console.print(welcome)
        
        # Store manager reference for model management
        tui.ollama_manager = ollama_manager
        
        # Run the interface
        await tui.run()
        
    finally:
        # Cleanup
        await ollama_manager.cleanup()


@app.command()
def main(
    config: Optional[Path] = typer.Option(
        Path("config.toml"),
        "--config", "-c",
        help="Path to configuration file"
    ),
    no_server_management: bool = typer.Option(
        False,
        "--no-server",
        help="Don't manage Ollama server (assume it's already running)"
    )
):
    """Start the Agentic TUI application."""
    config_data = load_config(config)
    
    # Override server management if requested
    if no_server_management:
        config_data["_no_server_management"] = True
    
    try:
        asyncio.run(run_tui(config_data))
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down...[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/red]")
        sys.exit(1)


@app.command()
def models():
    """Manage Ollama models interactively."""
    async def manage_models():
        manager = OllamaManager()
        
        if not await manager.is_installed():
            console.print("[red]✗ Ollama is not installed[/red]")
            await manager.install_ollama()
            return
        
        if not await manager.is_running():
            console.print("[yellow]Starting Ollama server...[/yellow]")
            if not await manager.start_server():
                console.print("[red]✗ Failed to start server[/red]")
                return
        
        try:
            while True:
                selected = await manager.show_model_menu()
                if not selected:
                    break
                
                if not await manager.model_exists(selected):
                    await manager.pull_model(selected)
                else:
                    console.print(f"[green]✓ Model {selected} is already installed[/green]")
                
                console.print()
                continue_choice = Prompt.ask(
                    "[cyan]Continue managing models?[/cyan]",
                    choices=["y", "n"],
                    default="n"
                )
                if continue_choice.lower() != 'y':
                    break
        finally:
            await manager.cleanup()
    
    try:
        asyncio.run(manage_models())
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting model management...[/yellow]")


if __name__ == "__main__":
    app()