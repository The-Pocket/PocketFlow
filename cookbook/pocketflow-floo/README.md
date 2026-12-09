# PocketFlow Floo Demo

This project shows how to build an agent that creates and deploys an app on Floo using PocketFlow and the Model Context Protocol (MCP).

Floo lets you build and run production web apps with your agent: hosting, Postgres, auth, scheduled jobs and storage, managed through MCP. Its remote MCP server exposes 40 tools, so this agent does not embed any Floo-specific functions. It lists the tools the server offers, lets the LLM pick one, and calls it.

## Features

- App and deployment tools through a simple terminal interface
- Integration with the remote Floo MCP server (Streamable HTTP)
- No local MCP server to run: the agent connects to Floo directly

## How to Run

1. Set your API keys:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   export FLOO_KEY="your-floo-api-key"
   ```
   `FLOO_KEY` is sent as `Authorization: Bearer <FLOO_KEY>` to the Floo MCP server. See the [Floo MCP docs](https://getfloo.com/docs/guides/mcp) for how to get a key and for OAuth sign-in.

2. Install and run:
   ```bash
   pip install -r requirements.txt
   python main.py
   python main.py --"List my apps on Floo"
   python main.py --"Create and deploy a small internal hello-world app on Floo"
   ```

## How It Works

```mermaid
flowchart LR
    tools[GetToolsNode] -->|decide| decide[DecideToolNode]
    decide -->|execute| execute[ExecuteToolNode]
```

The agent uses PocketFlow to create a workflow where:
1. It connects to the Floo MCP server at `https://api.getfloo.com/mcp` and lists its tools (set `FLOO_MCP_URL` to override the endpoint)
2. The LLM picks the tool and parameters that match the request
3. It calls that tool on Floo and prints the result

Unlike [`pocketflow-mcp`](../pocketflow-mcp), which spawns a local stdio server (`simple_server.py`), this example uses a remote server over Streamable HTTP with Bearer auth, the pattern hosted MCP servers use.

## Files

- [`main.py`](./main.py): Implementation of the Floo agent using PocketFlow
- [`utils.py`](./utils.py): Helper functions for API calls and the Floo MCP connection
