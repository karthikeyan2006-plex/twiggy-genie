"""Real HTTP MCP SDK client smoke test; requires running backend."""
import os,asyncio,httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
BASE=os.getenv("BASE_URL","http://127.0.0.1:8000")
async def main():
    async with httpx.AsyncClient(trust_env=False) as c:
        token=(await c.post(BASE+"/api/eval/token",json={"city":"Bengaluru","diet":"veg","allergens":["peanut"]})).json()["token"]
        unauthorized=await c.post(BASE+"/mcp",json={"jsonrpc":"2.0","method":"tools/list","id":1},headers={"Accept":"application/json, text/event-stream"})
        assert unauthorized.status_code==401,unauthorized.text
    async with httpx.AsyncClient(headers={"Authorization":"Bearer "+token},trust_env=False,timeout=30) as c:
      async with streamable_http_client(BASE+"/mcp",http_client=c) as (r,w,_):
        async with ClientSession(r,w) as session:
          await session.initialize()
          tools=await session.list_tools()
          names={t.name for t in tools.tools}
          assert names=={"search_restaurants","get_menu","add_to_cart","view_cart","preview_order","place_order","track_order","cancel_order"}
          assert all(t.outputSchema for t in tools.tools)
          async def call(name,args=None):
            result=await session.call_tool(name,args or {})
            assert not result.isError,result
            return result.structuredContent
          s=await call("search_restaurants",{"max_total":300,"max_eta":30,"min_spice":4})
          d=s["dishes"][0]
          await call("get_menu",{"restaurant_id":d["restaurant_id"]})
          await call("add_to_cart",{"dish_id":d["id"],"max_total":300,"max_eta":30})
          assert (await call("view_cart"))["total"]<=300
          p=await call("preview_order")
          rejected=await session.call_tool("place_order",{"confirmation_id":p["confirmation_id"],"confirmed":False})
          assert rejected.isError
          o=await call("place_order",{"confirmation_id":p["confirmation_id"],"confirmed":True})
          oid=o["order"]["id"]
          assert (await call("track_order",{"order_id":oid}))["status"]=="PLACED"
          assert (await call("cancel_order",{"order_id":oid}))["status"]=="CANCELLED"
          assert (await session.call_tool("place_order",{"confirmation_id":p["confirmation_id"],"confirmed":True})).isError
          print("PASS: unauthorized HTTP blocked; real MCP handshake; eight structured tool schemas; search, menu, cart, preview, explicit confirmation, track, cancel, replay rejection.")
if __name__=="__main__":asyncio.run(main())
