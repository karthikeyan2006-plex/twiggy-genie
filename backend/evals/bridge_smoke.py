"""Smoke test the stdio bridge using the official client SDK."""
import os,sys,asyncio,httpx
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
base=os.getenv("BASE_URL","http://127.0.0.1:8000")
async def main():
    async with httpx.AsyncClient(trust_env=False) as c:
        token=(await c.post(base+"/api/eval/token",json={"diet":"veg","city":"Bengaluru"})).raise_for_status().json()["token"]
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).with_name("stdio_bridge.py"))],env={"TWIGGY_TOKEN":token,"TWIGGY_MCP_URL":base+"/mcp"})
    async with stdio_client(params) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            assert len((await s.list_tools()).tools)==8
            result=await s.call_tool("search_restaurants",{"max_total":300})
            assert not result.isError and result.structuredContent["dishes"]
    print("PASS: stdio client lists all eight remote MCP tools and returns structured catalog results.")
if __name__=="__main__":asyncio.run(main())
