# An agentic TUI (Terminal User Interface)

This is an agentic TUI utilizing an LLM server locally hosted by ollama.
This TUI app has a configuration file
- to choose the model for the ollama server.
- to give a system prompt
- to give a file pattern that stores the instruction for tooling

# Interaction

The user explains what he wants to do in natural language in the TUI shell.
The agent sends the prompt to the LLM server (hosted locally).
The agent parses the response from the LLM and executes the command.
The LLM must respond in a structured way so that the agent can parse the output.

# Instruction to CLAUDE
As an expert AI application engineer, design the architecture, prompt for the LLM, and the output structure.
Present a simple demo to demonstrate the capability of the TUI.
The TUI's output should be visually appealing including appropriate colors.
You have freedom to choose the language for this TUI and to bootstrap the project at your choice.
Write a design plan as plans/DESIGN-1.md, ... as we iterate..
`ollama` is already installed.
