#!/usr/bin/env python3
"""Test script for Ollama manager functionality."""

import asyncio
from rich.console import Console
from agentic_tui.ollama_manager import OllamaManager

console = Console()


async def test_ollama_manager():
    """Test the Ollama manager functions."""
    console.print("[cyan]Testing Ollama Manager...[/cyan]\n")
    
    manager = OllamaManager()
    
    # Test 1: Check if Ollama is installed
    console.print("1. Checking if Ollama is installed...")
    is_installed = await manager.is_installed()
    if is_installed:
        console.print("   [green]✓ Ollama is installed[/green]")
    else:
        console.print("   [yellow]⚠ Ollama is not installed[/yellow]")
        console.print("   [cyan]Run the main app to get installation instructions[/cyan]")
        return
    
    # Test 2: Check if server is running
    console.print("\n2. Checking if Ollama server is running...")
    is_running = await manager.is_running()
    if is_running:
        console.print("   [green]✓ Server is running[/green]")
    else:
        console.print("   [yellow]⚠ Server is not running[/yellow]")
        console.print("   [cyan]Attempting to start server...[/cyan]")
        if await manager.start_server():
            console.print("   [green]✓ Server started successfully[/green]")
        else:
            console.print("   [red]✗ Failed to start server[/red]")
            return
    
    # Test 3: List installed models
    console.print("\n3. Listing installed models...")
    models = await manager.list_models()
    if models:
        console.print(f"   [green]Found {len(models)} model(s):[/green]")
        for model in models[:3]:  # Show first 3
            name = model.get("name", "unknown")
            size = model.get("size", 0)
            size_gb = f"{size / (1024**3):.1f} GB" if size > 0 else "N/A"
            console.print(f"   • {name} ({size_gb})")
    else:
        console.print("   [yellow]No models installed yet[/yellow]")
    
    # Test 4: List available models
    console.print("\n4. Popular models available for download:")
    available = await manager.list_available_models()
    for model in available[:5]:  # Show first 5
        console.print(f"   • {model}")
    
    # Test 5: Check specific model
    console.print("\n5. Checking for llama3.2:3b model...")
    test_model = "llama3.2:3b"
    exists = await manager.model_exists(test_model)
    if exists:
        console.print(f"   [green]✓ {test_model} is installed[/green]")
    else:
        console.print(f"   [yellow]⚠ {test_model} is not installed[/yellow]")
        console.print("   [cyan]Run 'python -m agentic_tui.main' to download it[/cyan]")
    
    # Cleanup
    console.print("\n[cyan]Cleaning up...[/cyan]")
    await manager.cleanup()
    console.print("[green]✓ Test complete![/green]")


if __name__ == "__main__":
    console.print("[bold cyan]Ollama Manager Test Suite[/bold cyan]\n")
    try:
        asyncio.run(test_ollama_manager())
    except KeyboardInterrupt:
        console.print("\n[yellow]Test interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]Test failed: {e}[/red]")