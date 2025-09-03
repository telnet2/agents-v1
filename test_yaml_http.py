#!/usr/bin/env python3
"""Test YAML-defined HTTP commands."""

import asyncio
from rich.console import Console
from agentic_tui.tools.registry import ToolRegistry

console = Console()


async def test_yaml_http():
    """Test YAML-defined HTTP commands."""
    console.print("[bold cyan]Testing YAML HTTP Commands[/bold cyan]\n")
    
    # Load registry with YAML tools
    registry = ToolRegistry("tools/*.yaml")
    await registry.load_tools()
    
    # Check if http_api tool is loaded
    if "http_api" in registry.tools:
        console.print("[green]✓ http_api tool loaded from YAML[/green]")
        
        # List available commands
        commands = registry.tools["http_api"].get("commands", {})
        console.print(f"\nAvailable commands: {list(commands.keys())}\n")
        
        # Test 1: call_webhook command
        console.print("[cyan]Test 1: call_webhook command[/cyan]")
        result = await registry.execute(
            "http_api",
            "call_webhook", 
            {
                "url": "https://httpbin.org/post",
                "event_type": "test_event",
                "event_data": {"user": "test_user", "action": "test_action"}
            }
        )
        
        if result["success"]:
            console.print("[green]✓ call_webhook executed successfully[/green]")
            output = result.get("output", {})
            if output.get("status_code") == 200:
                console.print("[green]✓ Webhook sent successfully[/green]")
        else:
            console.print(f"[red]✗ call_webhook failed: {result.get('error')}[/red]")
        
        # Test 2: send_notification command
        console.print("\n[cyan]Test 2: send_notification command[/cyan]")
        result = await registry.execute(
            "http_api",
            "send_notification",
            {
                "service_url": "https://httpbin.org/post",
                "title": "Test Notification",
                "message": "This is a test notification from Agentic TUI",
                "priority": "high"
            }
        )
        
        if result["success"]:
            console.print("[green]✓ send_notification executed successfully[/green]")
            output = result.get("output", {})
            if output.get("status_code") == 200:
                console.print("[green]✓ Notification sent successfully[/green]")
        else:
            console.print(f"[red]✗ send_notification failed: {result.get('error')}[/red]")
        
        # Test 3: query_api command
        console.print("\n[cyan]Test 3: query_api command[/cyan]")
        result = await registry.execute(
            "http_api",
            "query_api",
            {
                "base_url": "https://httpbin.org",
                "endpoint": "get",
                "api_key": "test-api-key"
            }
        )
        
        if result["success"]:
            console.print("[green]✓ query_api executed successfully[/green]")
            output = result.get("output", {})
            if output.get("status_code") == 200:
                console.print("[green]✓ API query successful[/green]")
        else:
            console.print(f"[red]✗ query_api failed: {result.get('error')}[/red]")
        
    else:
        console.print("[red]✗ http_api tool not found[/red]")
    
    # Also test if built-in http tool still works
    if "http" in registry.tools:
        console.print("\n[cyan]Test 4: Built-in http tool[/cyan]")
        result = await registry.execute(
            "http",
            "get",
            {"url": "https://httpbin.org/get"}
        )
        
        if result["success"]:
            console.print("[green]✓ Built-in http.get still works[/green]")
        else:
            console.print(f"[red]✗ Built-in http.get failed: {result.get('error')}[/red]")


if __name__ == "__main__":
    console.print("[bold]Testing YAML-defined HTTP Commands[/bold]\n")
    
    try:
        asyncio.run(test_yaml_http())
        console.print("\n[green]✓ All tests completed![/green]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]Test failed: {e}[/red]")