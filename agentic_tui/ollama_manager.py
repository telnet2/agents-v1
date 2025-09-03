"""Ollama server and model management."""

import asyncio
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, DownloadColumn
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


class OllamaManager:
    """Manages Ollama server lifecycle and model operations."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        """Initialize the Ollama manager."""
        self.base_url = base_url
        self.server_process: Optional[subprocess.Popen] = None
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def is_installed(self) -> bool:
        """Check if Ollama is installed on the system."""
        return shutil.which("ollama") is not None
    
    async def is_running(self) -> bool:
        """Check if Ollama server is running."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except:
            return False
    
    async def install_ollama(self) -> bool:
        """Guide user through Ollama installation."""
        system = platform.system().lower()
        
        console.print(Panel(
            Text.from_markup(
                "[yellow]Ollama is not installed on your system.[/yellow]\n\n"
                "Installation instructions:\n"
            ),
            title="Ollama Installation Required",
            border_style="yellow"
        ))
        
        if system == "darwin":  # macOS
            console.print("[cyan]For macOS:[/cyan]")
            console.print("  brew install ollama")
            console.print("\n[yellow]Or download from:[/yellow] https://ollama.ai/download")
            
        elif system == "linux":
            console.print("[cyan]For Linux:[/cyan]")
            console.print("  curl -fsSL https://ollama.ai/install.sh | sh")
            console.print("\n[yellow]Or download from:[/yellow] https://ollama.ai/download")
            
        elif system == "windows":
            console.print("[cyan]For Windows:[/cyan]")
            console.print("  Download installer from: https://ollama.ai/download")
        
        console.print("\n[green]After installation, restart this application.[/green]")
        
        # Offer to open download page
        open_browser = console.input("\n[cyan]Open download page in browser? (y/N):[/cyan] ").lower()
        if open_browser == 'y':
            import webbrowser
            webbrowser.open("https://ollama.ai/download")
        
        return False
    
    async def start_server(self) -> bool:
        """Start the Ollama server if not running."""
        if await self.is_running():
            console.print("[green]✓ Ollama server is already running[/green]")
            return True
        
        console.print("[yellow]Starting Ollama server...[/yellow]")
        
        try:
            # Start server in background
            if platform.system() == "Windows":
                self.server_process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                )
            else:
                self.server_process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    preexec_fn=os.setsid
                )
            
            # Wait for server to be ready
            max_retries = 30
            for i in range(max_retries):
                await asyncio.sleep(1)
                if await self.is_running():
                    console.print("[green]✓ Ollama server started successfully[/green]")
                    return True
                if i % 5 == 0:
                    console.print(f"[yellow]Waiting for server... ({i}/{max_retries})[/yellow]")
            
            console.print("[red]✗ Failed to start Ollama server[/red]")
            return False
            
        except Exception as e:
            console.print(f"[red]✗ Error starting server: {e}[/red]")
            return False
    
    async def stop_server(self):
        """Stop the Ollama server if we started it."""
        if self.server_process:
            console.print("[yellow]Stopping Ollama server...[/yellow]")
            try:
                if platform.system() == "Windows":
                    self.server_process.terminate()
                else:
                    import signal
                    os.killpg(os.getpgid(self.server_process.pid), signal.SIGTERM)
                
                self.server_process.wait(timeout=5)
                console.print("[green]✓ Ollama server stopped[/green]")
            except:
                try:
                    self.server_process.kill()
                except:
                    pass
            finally:
                self.server_process = None
    
    async def list_models(self) -> List[Dict[str, any]]:
        """List all available models."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return data.get("models", [])
        except:
            pass
        return []
    
    async def list_available_models(self) -> List[str]:
        """List popular models available for download."""
        # Common models that work well for this use case
        return [
            "llama3.2:3b",
            "llama3.2:1b",
            "llama3.1:8b",
            "mistral:7b",
            "gemma2:2b",
            "gemma2:9b",
            "phi3:mini",
            "qwen2.5:3b",
            "qwen2.5:7b",
            "deepseek-coder-v2:16b",
        ]
    
    async def model_exists(self, model_name: str) -> bool:
        """Check if a specific model is installed."""
        models = await self.list_models()
        return any(m.get("name") == model_name for m in models)
    
    async def pull_model(self, model_name: str) -> bool:
        """Download a model with progress tracking."""
        if await self.model_exists(model_name):
            console.print(f"[green]✓ Model {model_name} is already installed[/green]")
            return True
        
        console.print(f"\n[cyan]Downloading model: {model_name}[/cyan]")
        console.print("[yellow]This may take several minutes depending on model size and connection speed...[/yellow]\n")
        
        try:
            # Start the pull request
            response = await self.client.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name, "stream": True},
                timeout=None
            )
            
            if response.status_code != 200:
                console.print(f"[red]✗ Failed to download model: HTTP {response.status_code}[/red]")
                return False
            
            # Process streaming response
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                DownloadColumn(),
                console=console
            ) as progress:
                
                download_task = None
                current_digest = None
                
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    
                    try:
                        data = json.loads(line)
                        
                        # Handle different status messages
                        status = data.get("status", "")
                        
                        if "pulling" in status:
                            digest = data.get("digest", "")
                            if digest and digest != current_digest:
                                if download_task is not None:
                                    progress.stop_task(download_task)
                                
                                current_digest = digest
                                total = data.get("total", 0)
                                download_task = progress.add_task(
                                    f"Pulling {digest[:12]}...",
                                    total=total
                                )
                            
                            if download_task is not None and "completed" in data:
                                completed = data.get("completed", 0)
                                progress.update(download_task, completed=completed)
                        
                        elif "verifying" in status:
                            if download_task is not None:
                                progress.stop_task(download_task)
                                download_task = None
                            console.print(f"[yellow]⚡ {status}[/yellow]")
                        
                        elif status:
                            console.print(f"[cyan]→ {status}[/cyan]")
                        
                        # Check for errors
                        if "error" in data:
                            console.print(f"[red]✗ Error: {data['error']}[/red]")
                            return False
                            
                    except json.JSONDecodeError:
                        continue
            
            # Verify model was downloaded
            if await self.model_exists(model_name):
                console.print(f"\n[green]✓ Successfully downloaded {model_name}[/green]")
                return True
            else:
                console.print(f"[red]✗ Model download may have failed[/red]")
                return False
                
        except Exception as e:
            console.print(f"[red]✗ Error downloading model: {e}[/red]")
            return False
    
    async def delete_model(self, model_name: str) -> bool:
        """Delete a model."""
        try:
            response = await self.client.delete(
                f"{self.base_url}/api/delete",
                json={"name": model_name}
            )
            
            if response.status_code == 200:
                console.print(f"[green]✓ Deleted model {model_name}[/green]")
                return True
            else:
                console.print(f"[red]✗ Failed to delete model[/red]")
                return False
        except Exception as e:
            console.print(f"[red]✗ Error deleting model: {e}[/red]")
            return False
    
    async def show_model_menu(self) -> Optional[str]:
        """Show interactive model selection menu."""
        models = await self.list_models()
        available = await self.list_available_models()
        
        # Create table
        table = Table(title="Model Management", border_style="blue")
        table.add_column("", style="cyan", width=3)
        table.add_column("Model", style="white")
        table.add_column("Status", style="green")
        table.add_column("Size", style="yellow")
        
        installed_names = [m.get("name") for m in models]
        
        # Add installed models
        for i, model in enumerate(models, 1):
            name = model.get("name", "")
            size = model.get("size", 0)
            size_gb = f"{size / (1024**3):.1f} GB" if size > 0 else "N/A"
            table.add_row(str(i), name, "✓ Installed", size_gb)
        
        # Add available models not installed
        start_idx = len(models) + 1
        for i, model_name in enumerate(available, start_idx):
            if model_name not in installed_names:
                table.add_row(str(i), model_name, "Available", "")
        
        console.print(table)
        
        console.print("\n[cyan]Options:[/cyan]")
        console.print("  • Enter a number to select/download a model")
        console.print("  • Enter 'd <number>' to delete an installed model")
        console.print("  • Enter 'q' to cancel")
        console.print("  • Enter a custom model name to download")
        
        choice = console.input("\n[cyan]Your choice:[/cyan] ").strip()
        
        if choice.lower() == 'q':
            return None
        
        # Handle delete command
        if choice.lower().startswith('d '):
            try:
                idx = int(choice[2:]) - 1
                if 0 <= idx < len(models):
                    model_to_delete = models[idx].get("name")
                    confirm = console.input(f"[yellow]Delete {model_to_delete}? (y/N):[/yellow] ").lower()
                    if confirm == 'y':
                        await self.delete_model(model_to_delete)
                    return await self.show_model_menu()  # Show menu again
            except:
                pass
        
        # Handle numeric selection
        try:
            idx = int(choice) - 1
            all_models = installed_names + [m for m in available if m not in installed_names]
            if 0 <= idx < len(all_models):
                return all_models[idx]
        except:
            # Treat as custom model name
            if choice and ' ' not in choice:
                return choice
        
        console.print("[red]Invalid choice[/red]")
        return None
    
    async def ensure_model(self, model_name: str) -> bool:
        """Ensure a model is available, downloading if necessary."""
        if await self.model_exists(model_name):
            return True
        
        console.print(f"[yellow]Model {model_name} is not installed.[/yellow]")
        download = console.input(f"[cyan]Download {model_name}? (Y/n):[/cyan] ").lower()
        
        if download != 'n':
            return await self.pull_model(model_name)
        
        return False
    
    async def cleanup(self):
        """Clean up resources."""
        await self.client.aclose()
        await self.stop_server()