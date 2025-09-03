#!/usr/bin/env python3
"""Test script for HTTP tool functionality."""

import asyncio
import json
from rich.console import Console
from agentic_tui.tools.http_client import HTTPTool

console = Console()


async def test_http_tool():
    """Test the HTTP tool with various scenarios."""
    console.print("[bold cyan]HTTP Tool Test Suite[/bold cyan]\n")
    
    tool = HTTPTool()
    
    try:
        # Test 1: Simple GET request
        console.print("\n[cyan]Test 1: Simple GET Request[/cyan]")
        console.print("Testing GET request to httpbin.org/get")
        
        result = await tool.request(
            method="GET",
            url="https://httpbin.org/get",
            headers={"User-Agent": "Agentic-TUI/1.0"}
        )
        
        if result["success"]:
            console.print("[green]✓ GET request successful[/green]")
        else:
            console.print(f"[red]✗ GET request failed: {result.get('error')}[/red]")
        
        # Test 2: POST with JSON body
        console.print("\n[cyan]Test 2: POST Request with JSON Body[/cyan]")
        console.print("Testing POST request with JSON data")
        
        result = await tool.request(
            method="POST",
            url="https://httpbin.org/post",
            headers={"Content-Type": "application/json"},
            body={"message": "Hello from Agentic TUI", "test": True}
        )
        
        if result["success"]:
            console.print("[green]✓ POST request successful[/green]")
        else:
            console.print(f"[red]✗ POST request failed: {result.get('error')}[/red]")
        
        # Test 3: Template filling
        console.print("\n[cyan]Test 3: Template Filling[/cyan]")
        console.print("Testing template placeholders")
        
        result = await tool.request(
            method="POST",
            url="https://httpbin.org/anything/{{endpoint}}",
            headers={"X-Custom-Header": "{{header_value}}"},
            body={
                "event": "{{event_type}}",
                "user": "{{username}}",
                "data": {"action": "{{action}}", "timestamp": "{{timestamp}}"}
            },
            template_values={
                "endpoint": "test-endpoint",
                "header_value": "CustomValue123",
                "event_type": "user_login",
                "username": "test_user",
                "action": "login",
                "timestamp": "2024-01-01T12:00:00Z"
            }
        )
        
        if result["success"]:
            console.print("[green]✓ Template filling successful[/green]")
            # Check if values were properly filled
            if result.get("body") and isinstance(result["body"], dict):
                json_data = result["body"].get("json", {})
                if json_data.get("event") == "user_login":
                    console.print("[green]✓ Template values correctly applied[/green]")
        else:
            console.print(f"[red]✗ Template request failed: {result.get('error')}[/red]")
        
        # Test 4: Using predefined template
        console.print("\n[cyan]Test 4: Predefined Webhook Template[/cyan]")
        console.print("Testing webhook template")
        
        result = await tool.request(
            method="POST",
            url="https://httpbin.org/post",
            template_name="webhook",
            template_values={
                "event_type": "test_event",
                "event_data": {"key": "value", "test": True}
            }
        )
        
        if result["success"]:
            console.print("[green]✓ Webhook template request successful[/green]")
        else:
            console.print(f"[red]✗ Webhook template failed: {result.get('error')}[/red]")
        
        # Test 5: Error handling
        console.print("\n[cyan]Test 5: Error Handling[/cyan]")
        console.print("Testing invalid URL handling")
        
        result = await tool.request(
            method="GET",
            url="not-a-valid-url",
            show_response=False
        )
        
        if not result["success"]:
            console.print("[green]✓ Invalid URL correctly rejected[/green]")
        else:
            console.print("[red]✗ Invalid URL was not rejected[/red]")
        
        # Test 6: Headers and status codes
        console.print("\n[cyan]Test 6: Status Code Handling[/cyan]")
        console.print("Testing 404 response")
        
        result = await tool.request(
            method="GET",
            url="https://httpbin.org/status/404",
            show_request=False
        )
        
        if result["success"] and result["status_code"] == 404:
            console.print("[green]✓ 404 status correctly handled[/green]")
        else:
            console.print("[red]✗ Status code handling failed[/red]")
        
        console.print("\n[green]✓ All tests completed![/green]")
        
    except Exception as e:
        console.print(f"[red]Test suite failed with error: {e}[/red]")
    finally:
        await tool.close()


async def test_integration():
    """Test integration with the tool registry."""
    console.print("\n[bold cyan]Testing Tool Registry Integration[/bold cyan]\n")
    
    from agentic_tui.tools.registry import ToolRegistry
    
    registry = ToolRegistry("tools/*.yaml")
    await registry.load_tools()
    
    # Check if HTTP tool is registered
    if "http" in registry.tools:
        console.print("[green]✓ HTTP tool registered in registry[/green]")
        
        # Test execution through registry
        result = await registry.execute(
            "http",
            "get",
            {"url": "https://httpbin.org/get"}
        )
        
        if result["success"]:
            console.print("[green]✓ HTTP tool execution through registry successful[/green]")
        else:
            console.print(f"[red]✗ Registry execution failed: {result.get('error')}[/red]")
    else:
        console.print("[red]✗ HTTP tool not found in registry[/red]")


if __name__ == "__main__":
    console.print("[bold]Testing HTTP Tool for Agentic TUI[/bold]\n")
    
    try:
        # Run HTTP tool tests
        asyncio.run(test_http_tool())
        
        # Run integration tests
        asyncio.run(test_integration())
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]Test failed: {e}[/red]")