import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from openai import OpenAI

# Floo's remote MCP server: Streamable HTTP, Bearer auth with a Floo API key.
# Docs: https://getfloo.com/docs/guides/mcp
FLOO_MCP_URL = os.environ.get("FLOO_MCP_URL", "https://api.getfloo.com/mcp")


def call_llm(prompt):
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", "your-api-key"))
    r = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
    return r.choices[0].message.content


def _headers():
    key = os.environ.get("FLOO_KEY")
    if not key:
        raise RuntimeError(
            "Set FLOO_KEY to your Floo API key: export FLOO_KEY='your-floo-api-key'"
        )
    return {"Authorization": f"Bearer {key}"}


def get_tools(url=None):
    """List the tools exposed by the Floo MCP server."""

    async def _get_tools():
        async with streamablehttp_client(url or FLOO_MCP_URL, headers=_headers()) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_response = await session.list_tools()
                return tools_response.tools

    return asyncio.run(_get_tools())


def call_tool(tool_name=None, arguments=None, url=None):
    """Call one tool on the Floo MCP server."""

    async def _call_tool():
        async with streamablehttp_client(url or FLOO_MCP_URL, headers=_headers()) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments or {})
                return result.content[0].text

    return asyncio.run(_call_tool())
