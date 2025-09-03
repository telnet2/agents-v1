"""Tool registry for managing and executing system tools."""

import glob
import importlib.util
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import yaml
from rich.console import Console

console = Console()


class ToolRegistry:
    """Registry for managing available tools."""
    
    def __init__(self, pattern: str):
        """Initialize the tool registry."""
        self.pattern = pattern
        self.tools: Dict[str, Dict[str, Any]] = {}
        self._builtin_tools = self._register_builtin_tools()
    
    def _register_builtin_tools(self) -> Dict[str, Any]:
        """Register built-in tools."""
        # Import HTTP tool handlers
        try:
            from agentic_tui.tools.http_client import http_get, http_post, http_request
            http_handlers = {
                "get": http_get,
                "post": http_post,
                "request": http_request
            }
        except ImportError:
            http_handlers = {}
            console.print("[yellow]Warning: HTTP client tool not available[/yellow]")
        
        # Import Ollama tool handlers
        try:
            from agentic_tui.tools.ollama_tool import (
                ollama_list, ollama_pull, ollama_push, ollama_show,
                ollama_run, ollama_stop, ollama_create, ollama_copy,
                ollama_remove, ollama_ps, ollama_embed, ollama_serve
            )
            ollama_handlers = {
                "list": ollama_list,
                "pull": ollama_pull,
                "push": ollama_push,
                "show": ollama_show,
                "run": ollama_run,
                "stop": ollama_stop,
                "create": ollama_create,
                "copy": ollama_copy,
                "remove": ollama_remove,
                "ps": ollama_ps,
                "embed": ollama_embed,
                "serve": ollama_serve
            }
        except ImportError as e:
            ollama_handlers = {}
            console.print(f"[yellow]Warning: Ollama tool not available: {e}[/yellow]")
        
        tools = {
            "file_ops": {
                "description": "File system operations",
                "commands": {
                    "list_files": {
                        "description": "List files in a directory",
                        "handler": self._list_files,
                        "parameters": {
                            "path": {"type": "string", "default": "."},
                            "pattern": {"type": "string", "required": False},
                            "recursive": {"type": "boolean", "default": False}
                        }
                    },
                    "read_file": {
                        "description": "Read file contents",
                        "handler": self._read_file,
                        "parameters": {
                            "path": {"type": "string", "required": True}
                        }
                    }
                }
            },
            "system_info": {
                "description": "System information and monitoring",
                "commands": {
                    "get_load": {
                        "description": "Get system load information",
                        "handler": self._get_system_load,
                        "parameters": {}
                    },
                    "current_dir": {
                        "description": "Get current working directory",
                        "handler": self._get_cwd,
                        "parameters": {}
                    }
                }
            },
            "process_mgmt": {
                "description": "Process management",
                "commands": {
                    "list_processes": {
                        "description": "List running processes",
                        "handler": self._list_processes,
                        "parameters": {
                            "filter": {"type": "string", "required": False}
                        }
                    }
                }
            }
        }
        
        # Add HTTP tool if available
        if http_handlers:
            tools["http"] = {
                "description": "HTTP client for API requests",
                "commands": {
                    "get": {
                        "description": "Make a GET request",
                        "handler": http_handlers["get"],
                        "parameters": {
                            "url": {"type": "string", "required": True, "description": "Target URL"},
                            "headers": {"type": "object", "required": False, "description": "Request headers"},
                            "template_values": {"type": "object", "required": False, "description": "Values to fill in URL templates"}
                        }
                    },
                    "post": {
                        "description": "Make a POST request",
                        "handler": http_handlers["post"],
                        "parameters": {
                            "url": {"type": "string", "required": True, "description": "Target URL"},
                            "headers": {"type": "object", "required": False, "description": "Request headers"},
                            "body": {"type": "object", "required": False, "description": "Request body (can contain {{placeholders}})"},
                            "template_values": {"type": "object", "required": False, "description": "Values to fill in templates"},
                            "template": {"type": "string", "required": False, "description": "Predefined template name (json_api, graphql, form, webhook)"}
                        }
                    },
                    "request": {
                        "description": "Make a generic HTTP request",
                        "handler": http_handlers["request"],
                        "parameters": {
                            "method": {"type": "string", "required": True, "description": "HTTP method (GET, POST, PUT, DELETE, PATCH)"},
                            "url": {"type": "string", "required": True, "description": "Target URL"},
                            "headers": {"type": "object", "required": False, "description": "Request headers"},
                            "body": {"type": "object", "required": False, "description": "Request body (can contain {{placeholders}})"},
                            "template_values": {"type": "object", "required": False, "description": "Values to fill in templates"},
                            "template": {"type": "string", "required": False, "description": "Predefined template name"}
                        }
                    }
                }
            }
        
        # Add Ollama tool if available
        if ollama_handlers:
            tools["ollama"] = {
                "description": "Ollama model management and operations",
                "commands": {
                    "list": {
                        "description": "List installed models",
                        "handler": ollama_handlers["list"],
                        "parameters": {}
                    },
                    "pull": {
                        "description": "Pull a model from the registry",
                        "handler": ollama_handlers["pull"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model name to pull"},
                            "insecure": {"type": "boolean", "required": False, "description": "Allow insecure connections"}
                        }
                    },
                    "push": {
                        "description": "Push a model to the registry",
                        "handler": ollama_handlers["push"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model name to push"},
                            "insecure": {"type": "boolean", "required": False, "description": "Allow insecure connections"}
                        }
                    },
                    "show": {
                        "description": "Show model information",
                        "handler": ollama_handlers["show"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model name to show"}
                        }
                    },
                    "run": {
                        "description": "Run a model with a prompt",
                        "handler": ollama_handlers["run"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model to run"},
                            "prompt": {"type": "string", "required": True, "description": "Prompt to send to the model"}
                        }
                    },
                    "stop": {
                        "description": "Stop a running model",
                        "handler": ollama_handlers["stop"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model to stop"}
                        }
                    },
                    "create": {
                        "description": "Create a custom model from a Modelfile",
                        "handler": ollama_handlers["create"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Name for the new model"},
                            "modelfile": {"type": "string", "required": True, "description": "Path to Modelfile"}
                        }
                    },
                    "copy": {
                        "description": "Copy a model",
                        "handler": ollama_handlers["copy"],
                        "parameters": {
                            "source": {"type": "string", "required": True, "description": "Source model name"},
                            "destination": {"type": "string", "required": True, "description": "Destination model name"}
                        }
                    },
                    "remove": {
                        "description": "Remove a model",
                        "handler": ollama_handlers["remove"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model to remove"}
                        }
                    },
                    "ps": {
                        "description": "List running models",
                        "handler": ollama_handlers["ps"],
                        "parameters": {}
                    },
                    "embed": {
                        "description": "Generate embeddings",
                        "handler": ollama_handlers["embed"],
                        "parameters": {
                            "model_name": {"type": "string", "required": True, "description": "Model to use for embeddings"},
                            "text": {"type": "string", "required": True, "description": "Text to generate embeddings for"}
                        }
                    },
                    "serve": {
                        "description": "Start the Ollama server",
                        "handler": ollama_handlers["serve"],
                        "parameters": {}
                    }
                }
            }
        
        return tools
    
    async def load_tools(self):
        """Load tool definitions from YAML files."""
        # Start with built-in tools
        self.tools = self._builtin_tools.copy()
        
        # Load additional tools from YAML files if pattern exists
        yaml_files = glob.glob(self.pattern)
        for yaml_file in yaml_files:
            try:
                with open(yaml_file, 'r') as f:
                    tool_def = yaml.safe_load(f)
                    if tool_def and "name" in tool_def:
                        # Merge with existing tool if it exists, otherwise add new
                        if tool_def["name"] in self.tools:
                            # Merge commands
                            existing_commands = self.tools[tool_def["name"]].get("commands", {})
                            new_commands = tool_def.get("commands", {})
                            existing_commands.update(new_commands)
                        else:
                            self.tools[tool_def["name"]] = tool_def
                        console.print(f"[green]Loaded tool: {tool_def['name']}[/green]")
            except Exception as e:
                console.print(f"[yellow]Warning: Failed to load {yaml_file}: {e}[/yellow]")
    
    def get_tool_descriptions(self) -> Dict[str, Any]:
        """Get descriptions of all available tools."""
        descriptions = {}
        for tool_name, tool_data in self.tools.items():
            descriptions[tool_name] = {
                "description": tool_data.get("description", ""),
                "commands": {
                    cmd_name: {
                        "description": cmd_data.get("description", ""),
                        "parameters": cmd_data.get("parameters", {})
                    }
                    for cmd_name, cmd_data in tool_data.get("commands", {}).items()
                }
            }
        return descriptions
    
    async def execute(self, tool_name: str, command_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool command."""
        if tool_name not in self.tools:
            return {"success": False, "error": f"Tool '{tool_name}' not found"}
        
        tool = self.tools[tool_name]
        if command_name not in tool.get("commands", {}):
            return {"success": False, "error": f"Command '{command_name}' not found in tool '{tool_name}'"}
        
        command = tool["commands"][command_name]
        
        # Execute handler if it exists (built-in tools)
        if "handler" in command:
            try:
                result = await command["handler"](parameters)
                return {"success": True, "output": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        # Handle YAML-defined HTTP commands
        if tool_name in ["http_api", "http"]:
            return await self._execute_http_yaml_command(command, parameters)
        
        return {"success": False, "error": "No handler defined for this command"}
    
    async def _execute_http_yaml_command(self, command: Dict[str, Any], parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a YAML-defined HTTP command."""
        try:
            from agentic_tui.tools.http_client import HTTPTool
            
            # Extract template from command definition
            template = command.get("template", {})
            
            # Determine HTTP method based on command name or presence of body
            method = parameters.get("method", "POST")
            if "query_api" in str(command) or "query" in str(command):
                method = "GET"
            elif template.get("body") or parameters.get("body"):
                method = "POST"
            
            # Build HTTP request parameters
            http_params = {
                "method": method,
                "url": parameters.get("url", parameters.get("service_url", parameters.get("base_url", ""))),
                "headers": template.get("headers", {}),
                "body": template.get("body", {}) if method != "GET" else None,
                "template_values": {}
            }
            
            # Handle URL construction for API endpoints
            if "endpoint" in parameters and "base_url" in parameters:
                http_params["url"] = f"{parameters['base_url']}/{parameters['endpoint']}"
            
            # Prepare template values from parameters
            template_values = {}
            for key, value in parameters.items():
                if key not in ["url", "method", "headers", "body"]:
                    template_values[key] = value
            
            # Add timestamp if needed
            from datetime import datetime
            template_values["timestamp"] = datetime.utcnow().isoformat() + "Z"
            
            http_params["template_values"] = template_values
            
            # Execute HTTP request
            tool = HTTPTool()
            try:
                result = await tool.request(**http_params)
                return {"success": result.get("success", False), "output": result}
            finally:
                await tool.close()
                
        except Exception as e:
            return {"success": False, "error": f"HTTP execution failed: {str(e)}"}
    
    # Built-in tool handlers
    async def _list_files(self, params: Dict[str, Any]) -> List[str]:
        """List files in a directory."""
        path = Path(params.get("path", "."))
        pattern = params.get("pattern", "*")
        recursive = params.get("recursive", False)
        
        if not path.exists():
            raise FileNotFoundError(f"Path {path} does not exist")
        
        if recursive:
            files = list(path.rglob(pattern))
        else:
            files = list(path.glob(pattern))
        
        return [str(f.relative_to(Path.cwd()) if f.is_relative_to(Path.cwd()) else f) for f in files]
    
    async def _read_file(self, params: Dict[str, Any]) -> str:
        """Read file contents."""
        path = Path(params["path"])
        if not path.exists():
            raise FileNotFoundError(f"File {path} does not exist")
        
        with open(path, 'r') as f:
            return f.read()
    
    async def _get_system_load(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get system load information."""
        try:
            import psutil
            
            return {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory": {
                    "used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
                    "total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                    "percent": psutil.virtual_memory().percent
                },
                "disk": {
                    "used_gb": round(psutil.disk_usage('/').used / (1024**3), 2),
                    "total_gb": round(psutil.disk_usage('/').total / (1024**3), 2),
                    "percent": psutil.disk_usage('/').percent
                }
            }
        except ImportError:
            # Fallback if psutil is not installed
            result = subprocess.run(['uptime'], capture_output=True, text=True)
            return {"uptime": result.stdout.strip()}
    
    async def _get_cwd(self, params: Dict[str, Any]) -> str:
        """Get current working directory."""
        return str(Path.cwd())
    
    async def _list_processes(self, params: Dict[str, Any]) -> List[str]:
        """List running processes."""
        filter_str = params.get("filter", "")
        
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        lines = result.stdout.strip().split('\n')
        
        if filter_str:
            lines = [l for l in lines if filter_str.lower() in l.lower()]
        
        return lines[:20]  # Limit output