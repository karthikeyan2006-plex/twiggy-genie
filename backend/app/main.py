import asyncio,json,os
from contextlib import asynccontextmanager,suppress
from fastapi import FastAPI,Depends,HTTPException,Request,Query
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from .schemas import ProfileInput,Register,Login,Filters,AddInput,PlaceInput,ChatInput
from .auth import create_user,login,user_id
from .seed import initialize
from .commerce import service as svc
from .mcp.server import mcp,invoke
from .agent.planner import respond

async def simulator():
    while True:
        await asyncio.sleep(2)
        try:await asyncio.to_thread(svc.advance_orders,int(os.getenv("ORDER_STEP_SECONDS","15")))
        except Exception:
            import logging
            logging.exception("Order simulator tick failed")
@asynccontextmanager
async def lifespan(app):
    await asyncio.to_thread(initialize)
    async with mcp.session_manager.run():
        task=asyncio.create_task(simulator())
        try:yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):await task
app=FastAPI(title="Twiggy Genie Commerce",version="1.0.0",lifespan=lifespan,description="User-scoped food commerce and guarded AI tools. All orders are simulated.")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173").split(","),allow_credentials=False,allow_methods=["*"],allow_headers=["*"])
bearer=HTTPBearer(auto_error=False)
def auth(credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
    return user_id(credentials.credentials if credentials else None)
@app.get("/health")
def health():return {"status":"ok","service":"twiggy-genie"}
@app.post("/api/auth/register",status_code=201)
def register(p:Register):return create_user(p,p.email.strip().lower(),p.name,p.password)
@app.post("/api/auth/login")
def signin(p:Login):return login(p.email,p.password)
@app.post("/api/eval/token")
def eval_token(p:ProfileInput):
    if os.getenv("ENABLE_EVAL_TOKEN","true").lower()!="true":raise HTTPException(404,"Evaluation endpoint disabled")
    return {"token":create_user(p)["token"]}
@app.get("/api/profile")
def get_profile(uid=Depends(auth)):return svc.get_profile(uid)
@app.put("/api/profile")
def edit_profile(p:ProfileInput,uid=Depends(auth)):return svc.update_profile(uid,p)
@app.post("/api/restaurants/search")
def search(f:Filters,uid=Depends(auth)):return invoke(uid,"search_restaurants",f.model_dump())
@app.get("/api/restaurants")
def restaurants(query:str="",limit:int=Query(12,ge=1,le=50),uid=Depends(auth)):
    return invoke(uid,"search_restaurants",{"query":query,"limit":limit})
@app.get("/api/restaurants/{restaurant_id}")
def restaurant(restaurant_id:str,uid=Depends(auth)):return svc.restaurant_detail(uid,restaurant_id)
@app.get("/api/restaurants/{restaurant_id}/menu")
def menu(restaurant_id:str,uid=Depends(auth)):return invoke(uid,"get_menu",{"restaurant_id":restaurant_id})
@app.get("/api/cart")
def cart(uid=Depends(auth)):return invoke(uid,"view_cart",{})
@app.post("/api/cart/items")
def add(p:AddInput,uid=Depends(auth)):return invoke(uid,"add_to_cart",p.model_dump())
@app.delete("/api/cart/items/{dish_id}")
def remove(dish_id:str,uid=Depends(auth)):return invoke(uid,"add_to_cart",{"dish_id":dish_id,"quantity":0,"mode":"set"})
@app.delete("/api/cart")
def clear(uid=Depends(auth)):return svc.clear_cart(uid)
@app.post("/api/orders/preview")
def preview(uid=Depends(auth)):return invoke(uid,"preview_order",{})
@app.post("/api/orders/place")
def place(p:PlaceInput,uid=Depends(auth)):return invoke(uid,"place_order",p.model_dump())
@app.get("/api/orders")
def history(uid=Depends(auth)):return svc.orders(uid)
@app.get("/api/orders/{order_id}")
def track(order_id:str,uid=Depends(auth)):return invoke(uid,"track_order",{"order_id":order_id})
@app.post("/api/orders/{order_id}/cancel")
def cancel(order_id:str,uid=Depends(auth)):return invoke(uid,"cancel_order",{"order_id":order_id})
def event(kind,data):return f"event: {kind}\ndata: {json.dumps(data,ensure_ascii=False)}\n\n"
@app.get("/api/orders/{order_id}/events")
async def order_events(order_id:str,request:Request,credentials:HTTPAuthorizationCredentials|None=Depends(bearer),uid=Depends(auth)):
    svc.track_order(uid,order_id)
    async def stream():
        last=None
        while not await request.is_disconnected():
            try:user_id(credentials.credentials)
            except HTTPException:break
            data=await asyncio.to_thread(svc.track_order,uid,order_id)
            if data["status"]!=last:
                yield event("status",data);last=data["status"]
            else:yield ": heartbeat\n\n"
            if last in ("DELIVERED","CANCELLED"):break
            await asyncio.sleep(2)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
@app.delete("/api/orders/preview/{confirmation_id}")
def dismiss(confirmation_id:str,uid=Depends(auth)):return svc.dismiss_confirmation(uid,confirmation_id)
@app.delete("/api/chat/memory")
def reset(uid=Depends(auth)):return svc.reset_memory(uid)
@app.post("/api/chat")
def chat(p:ChatInput,uid=Depends(auth)):return respond(uid,p.message)
@app.post("/api/chat/stream")
async def chat_stream(p:ChatInput,uid=Depends(auth)):
    async def stream():
        yield event("status",{"message":"Checking your request…"})
        data=await asyncio.to_thread(respond,uid,p.message)
        for trace in data["traces"]:yield event("tool",trace)
        # Stream displayable text from the completed, validated tool plan.
        for word in data["message"].split(" "):
            yield event("delta",{"text":word+" "})
            await asyncio.sleep(.016)
        yield event("done",data)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
app.mount("/",mcp.streamable_http_app())
