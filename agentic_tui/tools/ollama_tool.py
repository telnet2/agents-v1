"""Ollama tool for managing models and running inference."""

import asyncio
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

console = Console()


class OllamaTool:
    """Tool for interacting with Ollama CLI and API."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        """Initialize the Ollama tool."""
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=300.0)  # Long timeout for model operations
    
    async def serve(self, host: str = "127.0.0.1", port: int = 11434) -> Dict[str, Any]:
        """Start the Ollama server."""
        try:
            # Check if already running
            try:
                response = await self.client.get(f"http://{host}:{port}/api/tags")
                if response.status_code == 200:
                    return {
                        "success": True,
                        "message": f"Ollama server already running on {host}:{port}"
                    }
            except:
                pass
            
            # Start server
            process = subprocess.Popen(
                ["ollama", "serve", "--host", f"{host}:{port}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Wait for server to be ready
            for _ in range(30):
                await asyncio.sleep(1)
                try:
                    response = await self.client.get(f"http://{host}:{port}/api/tags")
                    if response.status_code == 200:
                        return {
                            "success": True,
                            "message": f"Ollama server started on {host}:{port}",
                            "pid": process.pid
                        }
                except:
                    continue
            
            return {
                "success": False,
                "error": "Failed to start Ollama server"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Error starting server: {str(e)}"
            }
    
    async def list_models(self) -> Dict[str, Any]:
        """List all available models."""
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                models = []
                
                # Parse the output (skip header)
                for line in lines[1:]:
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 4:
                            models.append({
                                "name": parts[0],
                                "id": parts[1] if len(parts) > 1 else "",
                                "size": parts[2] if len(parts) > 2 else "",
                                "modified": " ".join(parts[3:]) if len(parts) > 3 else ""
                            })
                
                # Display in a nice table
                if models:
                    table = Table(title="Installed Models", border_style="blue")
                    table.add_column("Name", style="cyan")
                    table.add_column("ID", style="dim")
                    table.add_column("Size", style="yellow")
                    table.add_column("Modified", style="green")
                    
                    for model in models:
                        table.add_row(
                            model["name"],
                            model["id"][:12] + "..." if len(model["id"]) > 12 else model["id"],
                            model["size"],
                            model["modified"]
                        )
                    
                    console.print(table)
                
                return {
                    "success": True,
                    "models": models,
                    "count": len(models)
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error listing models: {str(e)}"
            }
    
    async def list_running(self) -> Dict[str, Any]:
        """List running models (ps command)."""
        try:
            result = subprocess.run(
                ["ollama", "ps"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                running = []
                
                # Parse the output
                for line in lines[1:]:
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 4:
                            running.append({
                                "name": parts[0],
                                "id": parts[1],
                                "size": parts[2],
                                "processor": parts[3] if len(parts) > 3 else "",
                                "until": " ".join(parts[4:]) if len(parts) > 4 else ""
                            })
                
                if running:
                    table = Table(title="Running Models", border_style="green")
                    table.add_column("Name", style="cyan")
                    table.add_column("ID", style="dim")
                    table.add_column("Size", style="yellow")
                    table.add_column("Processor", style="magenta")
                    table.add_column("Until", style="blue")
                    
                    for model in running:
                        table.add_row(
                            model["name"],
                            model["id"][:12] + "...",
                            model["size"],
                            model["processor"],
                            model["until"]
                        )
                    
                    console.print(table)
                else:
                    console.print("[yellow]No models currently running[/yellow]")
                
                return {
                    "success": True,
                    "running": running,
                    "count": len(running)
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error listing running models: {str(e)}"
            }
    
    async def pull(self, model_name: str, insecure: bool = False) -> Dict[str, Any]:
        """Pull a model from the registry."""
        try:
            console.print(f"[cyan]Pulling model: {model_name}[/cyan]")
            
            # Build command
            cmd = ["ollama", "pull"]
            if insecure:
                cmd.append("--insecure")
            cmd.append(model_name)
            
            # Run with live output
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Stream output
            with Live(console=console, refresh_per_second=4) as live:
                output_lines = []
                for line in process.stdout:
                    if line.strip():
                        output_lines.append(line.strip())
                        # Keep last 5 lines
                        if len(output_lines) > 5:
                            output_lines.pop(0)
                        
                        # Create display
                        display = Text()
                        for output_line in output_lines:
                            if "pulling" in output_line.lower():
                                display.append(output_line, style="cyan")
                            elif "success" in output_line.lower() or "complete" in output_line.lower():
                                display.append(output_line, style="green")
                            elif "error" in output_line.lower() or "failed" in output_line.lower():
                                display.append(output_line, style="red")
                            else:
                                display.append(output_line, style="yellow")
                            display.append("\n")
                        
                        live.update(Panel(display, title=f"Pulling {model_name}", border_style="blue"))
            
            process.wait()
            
            if process.returncode == 0:
                console.print(f"[green]✓ Successfully pulled {model_name}[/green]")
                return {
                    "success": True,
                    "message": f"Model {model_name} pulled successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to pull model {model_name}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error pulling model: {str(e)}"
            }
    
    async def push(self, model_name: str, insecure: bool = False) -> Dict[str, Any]:
        """Push a model to the registry."""
        try:
            console.print(f"[cyan]Pushing model: {model_name}[/cyan]")
            
            cmd = ["ollama", "push"]
            if insecure:
                cmd.append("--insecure")
            cmd.append(model_name)
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                console.print(f"[green]✓ Successfully pushed {model_name}[/green]")
                return {
                    "success": True,
                    "message": f"Model {model_name} pushed successfully",
                    "output": result.stdout
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error pushing model: {str(e)}"
            }
    
    async def show(self, model_name: str, show_format: Optional[str] = None) -> Dict[str, Any]:
        """Show information about a model."""
        try:
            cmd = ["ollama", "show", model_name]
            
            # Add format options
            if show_format == "modelfile":
                cmd.append("--modelfile")
            elif show_format == "parameters":
                cmd.append("--parameters")
            elif show_format == "template":
                cmd.append("--template")
            elif show_format == "license":
                cmd.append("--license")
            elif show_format == "system":
                cmd.append("--system")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                output = result.stdout.strip()
                
                # Display formatted output
                if show_format == "modelfile":
                    syntax = Syntax(output, "dockerfile", theme="monokai")
                    console.print(Panel(syntax, title=f"Modelfile for {model_name}", border_style="blue"))
                elif output:
                    console.print(Panel(output, title=f"Info for {model_name}", border_style="blue"))
                
                return {
                    "success": True,
                    "model": model_name,
                    "info": output
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error showing model info: {str(e)}"
            }
    
    async def run(
        self,
        model_name: str,
        prompt: Optional[str] = None,
        format: Optional[str] = None,
        insecure: bool = False,
        nowordwrap: bool = False,
        verbose: bool = False
    ) -> Dict[str, Any]:
        """Run a model interactively or with a single prompt."""
        try:
            cmd = ["ollama", "run"]
            
            if format:
                cmd.extend(["--format", format])
            if insecure:
                cmd.append("--insecure")
            if nowordwrap:
                cmd.append("--nowordwrap")
            if verbose:
                cmd.append("--verbose")
            
            cmd.append(model_name)
            
            if prompt:
                # Single prompt mode
                cmd.append(prompt)
                
                console.print(f"[cyan]Running {model_name} with prompt...[/cyan]")
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    output = result.stdout.strip()
                    
                    # Display response
                    if format == "json":
                        try:
                            json_output = json.loads(output)
                            syntax = Syntax(json.dumps(json_output, indent=2), "json", theme="monokai")
                            console.print(Panel(syntax, title="Response", border_style="green"))
                        except:
                            console.print(Panel(output, title="Response", border_style="green"))
                    else:
                        console.print(Panel(output, title="Response", border_style="green"))
                    
                    return {
                        "success": True,
                        "model": model_name,
                        "prompt": prompt,
                        "response": output
                    }
                else:
                    return {
                        "success": False,
                        "error": result.stderr
                    }
            else:
                # Interactive mode - just print instructions
                console.print(f"[yellow]To run {model_name} interactively, use:[/yellow]")
                console.print(f"[cyan]ollama run {model_name}[/cyan]")
                
                return {
                    "success": True,
                    "message": "Use 'ollama run' command directly for interactive mode"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error running model: {str(e)}"
            }
    
    async def stop(self, model_name: str) -> Dict[str, Any]:
        """Stop a running model."""
        try:
            result = subprocess.run(
                ["ollama", "stop", model_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                console.print(f"[green]✓ Stopped model {model_name}[/green]")
                return {
                    "success": True,
                    "message": f"Model {model_name} stopped"
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error stopping model: {str(e)}"
            }
    
    async def create(
        self,
        model_name: str,
        modelfile: str,
        quantize: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new model from a Modelfile."""
        try:
            # Write modelfile to temp file
            temp_file = Path(f"/tmp/modelfile_{model_name.replace('/', '_')}")
            temp_file.write_text(modelfile)
            
            cmd = ["ollama", "create"]
            if quantize:
                cmd.extend(["--quantize", quantize])
            cmd.extend([model_name, "-f", str(temp_file)])
            
            console.print(f"[cyan]Creating model {model_name}...[/cyan]")
            
            # Run with live output
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Stream output
            for line in process.stdout:
                if line.strip():
                    if "success" in line.lower():
                        console.print(f"[green]{line.strip()}[/green]")
                    elif "error" in line.lower():
                        console.print(f"[red]{line.strip()}[/red]")
                    else:
                        console.print(f"[yellow]{line.strip()}[/yellow]")
            
            process.wait()
            
            # Clean up temp file
            temp_file.unlink(missing_ok=True)
            
            if process.returncode == 0:
                console.print(f"[green]✓ Successfully created {model_name}[/green]")
                return {
                    "success": True,
                    "message": f"Model {model_name} created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to create model {model_name}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error creating model: {str(e)}"
            }
    
    async def copy(self, source: str, destination: str) -> Dict[str, Any]:
        """Copy a model."""
        try:
            result = subprocess.run(
                ["ollama", "cp", source, destination],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                console.print(f"[green]✓ Copied {source} to {destination}[/green]")
                return {
                    "success": True,
                    "message": f"Model copied from {source} to {destination}"
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error copying model: {str(e)}"
            }
    
    async def remove(self, model_name: str) -> Dict[str, Any]:
        """Remove a model."""
        try:
            # Confirm deletion
            console.print(f"[yellow]⚠️  About to delete model: {model_name}[/yellow]")
            
            result = subprocess.run(
                ["ollama", "rm", model_name],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                console.print(f"[green]✓ Removed model {model_name}[/green]")
                return {
                    "success": True,
                    "message": f"Model {model_name} removed"
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error removing model: {str(e)}"
            }
    
    async def embed(self, model_name: str, text: str) -> Dict[str, Any]:
        """Generate embeddings for text."""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/embeddings",
                json={
                    "model": model_name,
                    "prompt": text
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                embeddings = data.get("embedding", [])
                
                console.print(f"[green]✓ Generated embeddings (dimension: {len(embeddings)})[/green]")
                
                # Show first few values
                if embeddings:
                    console.print(f"[cyan]First 10 values: {embeddings[:10]}[/cyan]")
                
                return {
                    "success": True,
                    "model": model_name,
                    "embedding": embeddings,
                    "dimension": len(embeddings)
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error generating embeddings: {str(e)}"
            }
    
    async def close(self):
        """Clean up resources."""
        await self.client.aclose()


# Convenience functions for tool registry
async def ollama_list(params: Dict[str, Any]) -> Dict[str, Any]:
    """List models."""
    tool = OllamaTool()
    try:
        return await tool.list_models()
    finally:
        await tool.close()


async def ollama_pull(params: Dict[str, Any]) -> Dict[str, Any]:
    """Pull a model."""
    tool = OllamaTool()
    try:
        return await tool.pull(
            model_name=params["model"],
            insecure=params.get("insecure", False)
        )
    finally:
        await tool.close()


async def ollama_run(params: Dict[str, Any]) -> Dict[str, Any]:
    """Run a model."""
    tool = OllamaTool()
    try:
        return await tool.run(
            model_name=params["model"],
            prompt=params.get("prompt"),
            format=params.get("format"),
            insecure=params.get("insecure", False),
            nowordwrap=params.get("nowordwrap", False),
            verbose=params.get("verbose", False)
        )
    finally:
        await tool.close()


async def ollama_show(params: Dict[str, Any]) -> Dict[str, Any]:
    """Show model info."""
    tool = OllamaTool()
    try:
        return await tool.show(
            model_name=params.get("model_name") or params.get("model"),
            show_format=params.get("format")
        )
    finally:
        await tool.close()


async def ollama_remove(params: Dict[str, Any]) -> Dict[str, Any]:
    """Remove a model."""
    tool = OllamaTool()
    try:
        return await tool.remove(params.get("model_name") or params.get("model"))
    finally:
        await tool.close()


async def ollama_copy(params: Dict[str, Any]) -> Dict[str, Any]:
    """Copy a model."""
    tool = OllamaTool()
    try:
        return await tool.copy(
            source=params["source"],
            destination=params["destination"]
        )
    finally:
        await tool.close()


async def ollama_ps(params: Dict[str, Any]) -> Dict[str, Any]:
    """List running models."""
    tool = OllamaTool()
    try:
        return await tool.list_running()
    finally:
        await tool.close()


async def ollama_stop(params: Dict[str, Any]) -> Dict[str, Any]:
    """Stop a model."""
    tool = OllamaTool()
    try:
        return await tool.stop(params.get("model_name") or params.get("model"))
    finally:
        await tool.close()


async def ollama_create(params: Dict[str, Any]) -> Dict[str, Any]:
    """Create a model."""
    tool = OllamaTool()
    try:
        return await tool.create(
            model_name=params.get("model_name") or params.get("name"),
            modelfile=params["modelfile"],
            quantize=params.get("quantize")
        )
    finally:
        await tool.close()


async def ollama_embed(params: Dict[str, Any]) -> Dict[str, Any]:
    """Generate embeddings."""
    tool = OllamaTool()
    try:
        return await tool.embed(
            model_name=params.get("model_name") or params.get("model"),
            text=params["text"]
        )
    finally:
        await tool.close()


async def ollama_push(params: Dict[str, Any]) -> Dict[str, Any]:
    """Push a model to registry."""
    tool = OllamaTool()
    try:
        return await tool.push(
            model_name=params["model_name"],
            insecure=params.get("insecure", False)
        )
    finally:
        await tool.close()


async def ollama_serve(params: Dict[str, Any]) -> Dict[str, Any]:
    """Start the Ollama server."""
    tool = OllamaTool()
    try:
        return await tool.serve()
    finally:
        await tool.close()