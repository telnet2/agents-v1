# HTTP Tool Usage Guide

The Agentic TUI now includes a powerful HTTP tool that allows the LLM to make API calls with templated request bodies. This enables natural language interaction with web APIs, webhooks, and other HTTP services.

## Features

- 🌐 **All HTTP Methods**: GET, POST, PUT, DELETE, PATCH
- 📝 **Template Support**: Use `{{placeholders}}` that the LLM fills automatically
- 🎨 **Predefined Templates**: json_api, graphql, webhook, form
- 🔒 **Security**: URL validation and localhost warnings
- 📊 **Rich Output**: Beautiful formatted request/response display
- ⚡ **Async Operations**: Non-blocking HTTP requests

## Basic Usage

Once the TUI is running, you can make natural language requests:

### Simple API Calls

```
User > Get the current weather from wttr.in for San Francisco
User > Call the GitHub API to get my user info
User > Check if example.com is online
```

### Webhook Notifications

```
User > Send a webhook to https://webhook.site/xxx with event type "user_signup" and user data john@example.com
User > Post a notification to my slack webhook saying the deployment is complete
```

### GraphQL Queries

```
User > Query the GitHub GraphQL API for my repositories
User > Send a GraphQL mutation to update the user profile
```

## Template System

The HTTP tool supports templating for dynamic request construction:

### Template Placeholders

Use `{{variable}}` in URLs, headers, or body:

```json
{
  "url": "https://api.example.com/users/{{user_id}}",
  "body": {
    "message": "Hello {{name}}",
    "timestamp": "{{timestamp}}"
  }
}
```

The LLM will automatically fill these based on the user's request.

### Predefined Templates

#### Webhook Template
```json
{
  "event": "{{event_type}}",
  "data": "{{event_data}}"
}
```

#### GraphQL Template
```json
{
  "query": "{{query}}",
  "variables": "{{variables}}"
}
```

## Examples

### Example 1: Weather API

**User Input:**
```
Get weather for London from wttr.in API
```

**LLM Response:**
```json
{
  "intent": "Get weather information for London",
  "confidence": 0.9,
  "action": {
    "tool": "http",
    "command": "get",
    "parameters": {
      "url": "https://wttr.in/London?format=j1",
      "headers": {
        "User-Agent": "Agentic-TUI"
      }
    }
  },
  "explanation": "Fetch weather data for London",
  "requires_confirmation": false
}
```

### Example 2: Send Webhook

**User Input:**
```
Send a webhook to https://webhook.site/unique-id saying user john@example.com just signed up
```

**LLM Response:**
```json
{
  "intent": "Send signup webhook notification",
  "confidence": 0.95,
  "action": {
    "tool": "http",
    "command": "post",
    "parameters": {
      "url": "https://webhook.site/unique-id",
      "body": {
        "event": "user_signup",
        "user": "john@example.com",
        "timestamp": "2024-01-01T12:00:00Z"
      },
      "headers": {
        "Content-Type": "application/json"
      }
    }
  },
  "explanation": "Send user signup notification to webhook",
  "requires_confirmation": false
}
```

### Example 3: GraphQL Query

**User Input:**
```
Query GitHub GraphQL API for my starred repositories
```

**LLM Response:**
```json
{
  "intent": "Query GitHub GraphQL for starred repos",
  "confidence": 0.9,
  "action": {
    "tool": "http",
    "command": "post",
    "parameters": {
      "url": "https://api.github.com/graphql",
      "template": "graphql",
      "template_values": {
        "query": "query { viewer { starredRepositories(first: 10) { nodes { name description } } } }",
        "variables": {}
      },
      "headers": {
        "Authorization": "Bearer YOUR_TOKEN"
      }
    }
  },
  "explanation": "Fetch starred repositories from GitHub",
  "requires_confirmation": true
}
```

## Security Considerations

1. **URL Validation**: Only http/https URLs are allowed
2. **Localhost Warning**: Requests to localhost trigger a warning
3. **Confirmation**: Sensitive operations can require confirmation
4. **No Credentials Storage**: API keys should be in environment variables
5. **Request Limits**: Timeout and redirect limits prevent abuse

## Adding Custom Templates

Create new templates in `tools/http_api.yaml`:

```yaml
name: http_api
commands:
  my_custom_api:
    description: Custom API integration
    parameters:
      endpoint:
        type: string
        required: true
      data:
        type: object
        required: true
    template:
      url: "https://api.myservice.com/{{endpoint}}"
      headers:
        X-API-Key: "{{api_key}}"
      body:
        action: "{{action}}"
        payload: "{{data}}"
```

## Troubleshooting

### Common Issues

1. **Timeout Errors**: Increase timeout in HTTPTool initialization
2. **SSL Errors**: Some APIs require specific SSL configurations
3. **CORS Issues**: This is a server-side tool, CORS doesn't apply
4. **Rate Limiting**: Implement delays between requests if needed

### Debug Mode

To see raw request/response data, modify the tool initialization:

```python
tool = HTTPTool(timeout=60.0)  # Longer timeout
result = await tool.request(
    method="GET",
    url="https://api.example.com",
    show_request=True,   # Show formatted request
    show_response=True   # Show formatted response
)
```

## Integration with LLM

The system prompt has been updated to understand HTTP operations:

- Recognizes API, webhook, and HTTP request language
- Knows about available templates
- Can fill template variables from context
- Suggests appropriate HTTP methods
- Handles authentication headers

## Future Enhancements

Potential improvements for the HTTP tool:

1. **Authentication Manager**: OAuth, API key management
2. **Request History**: Save and replay previous requests
3. **Response Caching**: Cache responses for repeated queries
4. **Batch Requests**: Execute multiple requests in parallel
5. **WebSocket Support**: Real-time communication
6. **File Uploads**: Multipart form data support
7. **Retry Logic**: Automatic retry with exponential backoff
8. **Response Transformers**: JQ-like response filtering