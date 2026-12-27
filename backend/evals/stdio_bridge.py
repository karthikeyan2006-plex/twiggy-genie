"""Optional stdio transport bridge for desktop clients without HTTP headers support.
No catalog or commerce logic lives here. Requires TWIGGY_TOKEN environment variable.
"""
import asyncio,os
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

async def main():
    token=os.environ["TWIGGY_TOKEN"]
    url=os.getenv("TWIGGY_MCP_URL","http://localhost:8000/mcp")
    server=Server("twiggy-genie-bridge")
    async with httpx.AsyncClient(headers={"Authorization":"Bearer "+token},trust_env=os.getenv("MCP_TRUST_ENV","false").lower()=="true",timeout=30) as client:
        async with streamable_http_client(url,http_client=client) as (read,write,_):
            async with ClientSession(read,write) as remote:
                await remote.initialize()
                @server.list_tools()
                async def list_tools():return (await remote.list_tools()).tools
                @server.call_tool()
                async def call_tool(name,arguments):return await remote.call_tool(name,arguments)
                async with stdio_server() as (stdin,stdout):
                    await server.run(stdin,stdout,server.create_initialization_options())
if __name__=="__main__":asyncio.run(main())
