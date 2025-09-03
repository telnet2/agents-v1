#!/usr/bin/env python3
"""Test script for Ollama tool functionality."""

import asyncio
from rich.console import Console
from agentic_tui.tools.registry import ToolRegistry

console = Console()


async def test_ollama_tool():
    """Test the Ollama tool functions."""
    console.print("[bold cyan]Testing Ollama Tool[/bold cyan]\n")
    
    # Load registry with Ollama tool
    registry = ToolRegistry("tools/*.yaml")
    await registry.load_tools()
    
    # Check if ollama tool is loaded
    if "ollama" in registry.tools:
        console.print("[green]✓ Ollama tool loaded from built-in registry[/green]")
        
        # List available commands
        commands = registry.tools["ollama"].get("commands", {})
        console.print(f"\nAvailable commands: {list(commands.keys())}\n")
        
        # Test 1: List models
        console.print("[cyan]Test 1: List installed models[/cyan]")
        result = await registry.execute("ollama", "list", {})
        
        if result["success"]:
            console.print("[green]✓ List command executed successfully[/green]")
            output = result.get("output", {})
            if "models" in output:
                console.print(f"Found {len(output['models'])} models")
        else:
            console.print(f"[yellow]⚠ List command failed: {result.get('error')}[/yellow]")
        
        # Test 2: Show running models
        console.print("\n[cyan]Test 2: Show running models[/cyan]")
        result = await registry.execute("ollama", "ps", {})
        
        if result["success"]:
            console.print("[green]✓ PS command executed successfully[/green]")
            output = result.get("output", {})
            if "models" in output:
                console.print(f"Found {len(output['models'])} running models")
        else:
            console.print(f"[yellow]⚠ PS command failed: {result.get('error')}[/yellow]")
        
        # Test 3: Show model info (if any models exist)
        console.print("\n[cyan]Test 3: Show model information[/cyan]")
        list_result = await registry.execute("ollama", "list", {})
        if list_result["success"] and list_result.get("output", {}).get("models"):
            first_model = list_result["output"]["models"][0]["name"]
            console.print(f"Testing with model: {first_model}")
            
            result = await registry.execute(
                "ollama", 
                "show",
                {"model_name": first_model}
            )
            
            if result["success"]:
                console.print("[green]✓ Show command executed successfully[/green]")
            else:
                console.print(f"[yellow]⚠ Show command failed: {result.get('error')}[/yellow]")
        else:
            console.print("[yellow]No models installed to test with[/yellow]")
    
    else:
        console.print("[red]✗ Ollama tool not found in registry[/red]")
    
    # Check if YAML-defined ollama_models tool is loaded
    if "ollama_models" in registry.tools:
        console.print("\n[green]✓ ollama_models tool loaded from YAML[/green]")
        
        # List YAML commands
        yaml_commands = registry.tools["ollama_models"].get("commands", {})
        console.print(f"YAML commands: {list(yaml_commands.keys())}")
    else:
        console.print("\n[yellow]⚠ ollama_models YAML tool not loaded[/yellow]")


if __name__ == "__main__":
    console.print("[bold]Testing Ollama Tool Integration[/bold]\n")
    
    try:
        asyncio.run(test_ollama_tool())
        console.print("\n[green]✓ All tests completed![/green]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]Test failed: {e}[/red]")