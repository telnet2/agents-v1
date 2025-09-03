"""HTTP client tool for making API requests with templated bodies."""

import json
import re
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

import httpx
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

console = Console()


class HTTPTool:
    """HTTP client tool for making API requests."""
    
    def __init__(self, timeout: float = 30.0, max_redirects: int = 5):
        """Initialize the HTTP tool."""
        self.timeout = timeout
        self.max_redirects = max_redirects
        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True
        )
        
        # Common API templates for quick access
        self.templates = {
            "json_api": {
                "headers": {"Content-Type": "application/json"},
                "body": {}
            },
            "graphql": {
                "headers": {"Content-Type": "application/json"},
                "body": {
                    "query": "{{query}}",
                    "variables": "{{variables}}"
                }
            },
            "form": {
                "headers": {"Content-Type": "application/x-www-form-urlencoded"},
                "body": {}
            },
            "webhook": {
                "headers": {"Content-Type": "application/json"},
                "body": {
                    "event": "{{event_type}}",
                    "data": "{{event_data}}"
                }
            }
        }
    
    def _validate_url(self, url: str) -> bool:
        """Validate if URL is well-formed and safe."""
        try:
            result = urlparse(url)
            # Check for basic URL components
            if not all([result.scheme, result.netloc]):
                return False
            # Only allow http/https
            if result.scheme not in ['http', 'https']:
                return False
            # Block localhost/internal IPs for security (optional)
            # You can remove this check if you want to allow local requests
            blocked_hosts = ['localhost', '127.0.0.1', '0.0.0.0', '::1']
            if result.hostname in blocked_hosts:
                console.print("[yellow]⚠️  Warning: Requesting localhost/internal address[/yellow]")
            return True
        except:
            return False
    
    def _fill_template(self, template: str, values: Dict[str, Any]) -> str:
        """Fill template placeholders with actual values."""
        # Support both {{key}} and {key} style placeholders
        result = template
        
        # Replace {{key}} style
        for key, value in values.items():
            placeholder = f"{{{{{key}}}}}"
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            result = result.replace(placeholder, str(value))
        
        # Replace {key} style
        for key, value in values.items():
            placeholder = f"{{{key}}}"
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            result = result.replace(placeholder, str(value))
        
        return result
    
    def _prepare_body(self, body_template: Union[str, Dict, List], values: Dict[str, Any]) -> Any:
        """Prepare request body by filling in template values."""
        if isinstance(body_template, str):
            # Fill string template
            filled = self._fill_template(body_template, values)
            # Try to parse as JSON
            try:
                return json.loads(filled)
            except:
                return filled
        elif isinstance(body_template, dict):
            # Recursively fill dictionary templates
            result = {}
            for key, value in body_template.items():
                if isinstance(value, str):
                    result[key] = self._fill_template(value, values)
                elif isinstance(value, (dict, list)):
                    result[key] = self._prepare_body(value, values)
                else:
                    result[key] = value
            return result
        elif isinstance(body_template, list):
            # Fill list templates
            return [self._prepare_body(item, values) for item in body_template]
        else:
            return body_template
    
    async def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[Union[str, Dict, List]] = None,
        template_values: Optional[Dict[str, Any]] = None,
        template_name: Optional[str] = None,
        show_request: bool = True,
        show_response: bool = True
    ) -> Dict[str, Any]:
        """
        Make an HTTP request with optional templating.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE, PATCH)
            url: Target URL
            headers: Request headers
            body: Request body (can contain template placeholders)
            template_values: Values to fill in template placeholders
            template_name: Name of predefined template to use
            show_request: Whether to display request details
            show_response: Whether to display response details
            
        Returns:
            Dictionary with status, headers, body, and success flag
        """
        # Validate URL
        if not self._validate_url(url):
            return {
                "success": False,
                "error": "Invalid or unsafe URL"
            }
        
        # Use template if specified
        if template_name and template_name in self.templates:
            template = self.templates[template_name]
            if not headers:
                headers = template.get("headers", {})
            if not body:
                body = template.get("body", {})
        
        # Prepare headers
        if headers is None:
            headers = {}
        
        # Fill template values in URL
        if template_values:
            url = self._fill_template(url, template_values)
            
            # Fill template values in headers
            for key, value in headers.items():
                if isinstance(value, str):
                    headers[key] = self._fill_template(value, template_values)
            
            # Fill template values in body
            if body:
                body = self._prepare_body(body, template_values)
        
        # Display request details
        if show_request:
            self._display_request(method, url, headers, body)
        
        try:
            # Prepare request parameters
            kwargs = {
                "method": method.upper(),
                "url": url,
                "headers": headers
            }
            
            # Add body based on content type
            if body:
                content_type = headers.get("Content-Type", "application/json")
                if "json" in content_type:
                    kwargs["json"] = body
                elif "form" in content_type:
                    kwargs["data"] = body
                else:
                    kwargs["content"] = json.dumps(body) if isinstance(body, (dict, list)) else str(body)
            
            # Make request
            response = await self.client.request(**kwargs)
            
            # Parse response
            result = {
                "success": True,
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "url": str(response.url)
            }
            
            # Try to parse response body
            content_type = response.headers.get("content-type", "")
            if "json" in content_type:
                try:
                    result["body"] = response.json()
                except:
                    result["body"] = response.text
            else:
                result["body"] = response.text
            
            # Display response
            if show_response:
                self._display_response(result)
            
            return result
            
        except httpx.TimeoutException:
            error_result = {
                "success": False,
                "error": f"Request timed out after {self.timeout} seconds"
            }
            if show_response:
                console.print(f"[red]❌ {error_result['error']}[/red]")
            return error_result
            
        except Exception as e:
            error_result = {
                "success": False,
                "error": f"Request failed: {str(e)}"
            }
            if show_response:
                console.print(f"[red]❌ {error_result['error']}[/red]")
            return error_result
    
    def _display_request(self, method: str, url: str, headers: Dict, body: Any):
        """Display request details in a formatted panel."""
        # Create request info table
        table = Table(show_header=False, box=None)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Method", method.upper())
        table.add_row("URL", url)
        
        # Add headers
        if headers:
            headers_str = "\n".join(f"{k}: {v}" for k, v in headers.items())
            table.add_row("Headers", headers_str)
        
        console.print(Panel(table, title="📤 HTTP Request", border_style="blue"))
        
        # Display body if present
        if body:
            if isinstance(body, (dict, list)):
                body_str = json.dumps(body, indent=2)
                syntax = Syntax(body_str, "json", theme="monokai")
                console.print(Panel(syntax, title="Request Body", border_style="blue"))
            else:
                console.print(Panel(str(body), title="Request Body", border_style="blue"))
    
    def _display_response(self, result: Dict[str, Any]):
        """Display response details in a formatted panel."""
        if not result["success"]:
            return
        
        # Create response info table
        table = Table(show_header=False, box=None)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="white")
        
        status_code = result["status_code"]
        status_color = "green" if 200 <= status_code < 300 else "yellow" if 300 <= status_code < 400 else "red"
        table.add_row("Status", f"[{status_color}]{status_code}[/{status_color}]")
        table.add_row("URL", result.get("url", ""))
        
        # Add key headers
        headers = result.get("headers", {})
        important_headers = ["content-type", "content-length", "server", "x-ratelimit-remaining"]
        header_lines = []
        for header in important_headers:
            if header in headers:
                header_lines.append(f"{header}: {headers[header]}")
        if header_lines:
            table.add_row("Headers", "\n".join(header_lines))
        
        console.print(Panel(table, title="📥 HTTP Response", border_style="green"))
        
        # Display body if present
        body = result.get("body")
        if body:
            if isinstance(body, (dict, list)):
                body_str = json.dumps(body, indent=2)
                # Truncate if too long
                if len(body_str) > 1000:
                    body_str = body_str[:1000] + "\n... (truncated)"
                syntax = Syntax(body_str, "json", theme="monokai")
                console.print(Panel(syntax, title="Response Body", border_style="green"))
            else:
                # Truncate if too long
                body_str = str(body)
                if len(body_str) > 1000:
                    body_str = body_str[:1000] + "... (truncated)"
                console.print(Panel(body_str, title="Response Body", border_style="green"))
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Convenience functions for tool registry integration
async def http_get(params: Dict[str, Any]) -> Dict[str, Any]:
    """Make a GET request."""
    tool = HTTPTool()
    try:
        result = await tool.request(
            method="GET",
            url=params["url"],
            headers=params.get("headers"),
            template_values=params.get("template_values")
        )
        return result
    finally:
        await tool.close()


async def http_post(params: Dict[str, Any]) -> Dict[str, Any]:
    """Make a POST request."""
    tool = HTTPTool()
    try:
        result = await tool.request(
            method="POST",
            url=params["url"],
            headers=params.get("headers"),
            body=params.get("body"),
            template_values=params.get("template_values"),
            template_name=params.get("template")
        )
        return result
    finally:
        await tool.close()


async def http_request(params: Dict[str, Any]) -> Dict[str, Any]:
    """Make a generic HTTP request."""
    tool = HTTPTool()
    try:
        result = await tool.request(
            method=params.get("method", "GET"),
            url=params["url"],
            headers=params.get("headers"),
            body=params.get("body"),
            template_values=params.get("template_values"),
            template_name=params.get("template")
        )
        return result
    finally:
        await tool.close()