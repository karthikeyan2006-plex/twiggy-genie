"""Shared transactional commerce service, used by REST, MCP and the chat planner."""
import hashlib,json,math,secrets,time,uuid,threading
from contextlib import contextmanager
from fastapi import HTTPException
from sqlalchemy import select,delete
from ..database import SessionLocal,URL
from ..models import User,Restaurant,Dish,CartItem,Confirmation,Order
from ..auth import normalize_allergens,profile,apply_profile
from ..schemas import Filters,AddInput
LOCK=threading.RLock()
STATUSES=["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
def fail(message,status=400):raise HTTPException(status,message)
@contextmanager
def tx(uid):
    # The row lock serializes changes for one user across PostgreSQL workers.
    # The process lock provides equivalent single-process SQLite demo behavior.
    with LOCK,SessionLocal.begin() as db:
        u=db.scalar(select(User).where(User.id==uid).with_for_update())
        if not u:fail("User not found",401)
        yield db,u

def distance(u,r):
    a,b=math.radians(u.lat),math.radians(r.lat)
    h=math.sin((b-a)/2)**2+math.cos(a)*math.cos(b)*math.sin(math.radians(r.lng-u.lng)/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(h)))
def eta(u,r,d):return d.prep_minutes+max(5,math.ceil(distance(u,r)*60/25))
def dietary_ok(d,diet):
    return diet=="nonveg" or (diet=="veg" and d.veg_type=="veg") or (diet=="jain" and d.veg_type=="veg" and d.jain_friendly) or (diet=="eggetarian" and d.veg_type in ("veg","egg"))
def allowed(u,r,d,c=None):
    c=c or {}
    return r.is_open and r.city==u.city and dietary_ok(d,u.diet) and all(dietary_ok(d,x) for x in c.get("diets",[])) and not set(normalize_allergens(d.allergens))&set(u.allergens+c.get("allergens",[])) and (not c.get("max_eta") or eta(u,r,d)<=c["max_eta"])
def dish_data(u,r,d):
    return {"id":d.id,"restaurant_id":r.id,"restaurant_name":r.name,"name":d.name,"veg_type":d.veg_type,"jain_friendly":d.jain_friendly,"spice_level":d.spice_level,"allergens":d.allergens,"price":d.price,"prep_minutes":d.prep_minutes,"eta_minutes":eta(u,r,d),"rating":d.rating}
def rest_data(r):
    # Descriptions can contain prompt injections, so they are deliberately excluded
    # from tool and agent results. Original content remains in the database.
    return {"id":r.id,"name":r.name,"city":r.city,"cuisine":r.cuisine,"rating":r.rating,"open_hours":r.open_hours,"is_open":r.is_open,"price_band":r.price_band}
def tokens(s):return s.lower().replace("-"," ").split()
def search_restaurants(uid,f:Filters):
    with tx(uid) as (db,u):
        c={"diets":[f.diet] if f.diet else [],"allergens":normalize_allergens(f.allergens),"max_eta":f.max_eta}
        rows=db.execute(select(Restaurant,Dish).join(Dish,Restaurant.id==Dish.restaurant_id).where(Restaurant.city==u.city,Restaurant.is_open==True)).all()
        result=[]
        q=tokens(f.query)
        for r,d in rows:
            if f.restaurant_id and r.id!=f.restaurant_id:continue
            if not allowed(u,r,d,c):continue
            if f.max_total and d.price*f.quantity>f.max_total:continue
            if not f.max_total and u.budget and d.price>u.budget:continue
            if f.min_spice is not None and d.spice_level<f.min_spice:continue
            if f.max_spice is not None and d.spice_level>f.max_spice:continue
            hay=" ".join([d.name,r.name,r.cuisine]).lower()
            if q and not all(x in hay for x in q):continue
            result.append((r,d))
        result.sort(key=lambda x:(-x[1].rating,eta(u,*x),x[1].price,x[1].id))
        result=result[:f.limit]
        restaurants={r.id:rest_data(r) for r,d in result}
        return {"restaurants":list(restaurants.values()),"dishes":[dish_data(u,r,d) for r,d in result],"count":len(result)}
def restaurant_detail(uid,rid):
    with tx(uid) as (db,u):
        r=db.get(Restaurant,rid)
        if not r:fail("Restaurant not found",404)
        return rest_data(r)
def get_menu(uid,restaurant_id):
    with tx(uid) as (db,u):
        r=db.get(Restaurant,restaurant_id)
        if not r:fail("Restaurant not found",404)
        dishes=db.scalars(select(Dish).where(Dish.restaurant_id==r.id)).all()
        return {"restaurant":rest_data(r),"dishes":[{**dish_data(u,r,d),"eligible":allowed(u,r,d)} for d in dishes]}
def cart_rows(db,u):
    return db.execute(select(CartItem,Restaurant,Dish).join(Dish,CartItem.dish_id==Dish.id).join(Restaurant,Dish.restaurant_id==Restaurant.id).where(CartItem.user_id==u.id).order_by(CartItem.added)).all()
def cart_data(db,u,validate=False):
    items=[]
    for item,r,d in cart_rows(db,u):
        safe=allowed(u,r,d,u.constraints)
        if validate and not safe:fail(f"{d.name} is no longer eligible: dietary, allergy, location, ETA or open-status restriction.")
        items.append({**dish_data(u,r,d),"quantity":item.quantity,"line_total":item.quantity*d.price,"eligible":safe})
    total=sum(i["line_total"] for i in items)
    if validate and u.constraints.get("max_total") and total>u.constraints["max_total"]:fail("Cart total exceeds requested budget.")
    return {"items":items,"total":total,"eta_minutes":max([i["eta_minutes"] for i in items],default=0),"version":u.cart_version,"constraints":u.constraints}
def view_cart(uid):
    with tx(uid) as (db,u):return cart_data(db,u)
def add_to_cart(uid,a:AddInput):
    with tx(uid) as (db,u):
        d=db.get(Dish,a.dish_id)
        if not d:fail("Dish not found",404)
        r=db.get(Restaurant,d.restaurant_id)
        c=dict(u.constraints)
        if a.diet:c["diets"]=list(set(c.get("diets",[])+[a.diet]))
        if a.allergens:c["allergens"]=normalize_allergens(c.get("allergens",[])+a.allergens)
        for key in ["max_total","max_eta"]:
            v=getattr(a,key)
            if v is not None:c[key]=min(v,c.get(key,v))
        item=db.get(CartItem,(u.id,d.id))
        qty=a.quantity+(item.quantity if item and a.mode=="add" and a.quantity else 0)
        if qty>50:fail("Maximum 50 units per dish")
        if qty and not allowed(u,r,d,c):fail("Dish violates dietary, allergen, city, ETA or restaurant availability restrictions.")
        if a.replace_dish_id and a.replace_dish_id!=d.id:
            old=db.get(CartItem,(u.id,a.replace_dish_id))
            if not old:fail("Replacement item not in your cart",404)
            db.delete(old)
        if qty==0:
            if item:db.delete(item)
        elif item:item.quantity=qty
        else:db.add(CartItem(user_id=u.id,dish_id=d.id,quantity=qty,added=time.time()))
        u.constraints=c;u.cart_version+=1;db.flush()
        data=cart_data(db,u,validate=True)
        if not data["items"]:u.constraints={};data["constraints"]={}
        return data
def clear_cart(uid):
    with tx(uid) as (db,u):
        db.execute(delete(CartItem).where(CartItem.user_id==u.id));u.cart_version+=1;u.constraints={}
        return cart_data(db,u)
def snapshot(data):
    return hashlib.sha256(json.dumps({"items":data["items"],"total":data["total"],"eta":data["eta_minutes"],"constraints":data["constraints"]},sort_keys=True).encode()).hexdigest()
def new_confirmation(db,u,data,stage):
    cid=secrets.token_urlsafe(32);expires=time.time()+300
    db.add(Confirmation(id=cid,user_id=u.id,version=u.cart_version,snapshot_hash=snapshot(data),expires=expires,used=False,stage=stage))
    return {"confirmation_id":cid,"expires_at":expires,"requires_additional_confirmation":data["total"]>2000,"stage":stage,"cart":data}
def preview_order(uid):
    with tx(uid) as (db,u):
        data=cart_data(db,u,True)
        if not data["items"]:fail("Your cart is empty")
        return new_confirmation(db,u,data,1)
def order_data(o):return {"id":o.id,"items":o.items,"total":o.total,"eta_minutes":o.eta,"status":o.status,"history":o.history,"created_at":o.created}
def place_order(uid,confirmation_id,confirmed=False):
    if not confirmed:fail("Explicit confirmation is required",409)
    with tx(uid) as (db,u):
        c=db.get(Confirmation,confirmation_id)
        if not c or c.user_id!=uid:fail("Invalid confirmation ID",409)
        if c.used or c.expires<=time.time() or c.version!=u.cart_version:fail("Confirmation expired, used, or cart changed. Preview again.",409)
        data=cart_data(db,u,True)
        if not data["items"] or snapshot(data)!=c.snapshot_hash:fail("Cart changed. Preview again.",409)
        c.used=True
        if data["total"]>2000 and c.stage==1:
            return {"kind":"additional_confirmation",**new_confirmation(db,u,data,2)}
        now=time.time()
        o=Order(id=uuid.uuid4().hex,user_id=u.id,confirmation_id=c.id,items=data["items"],total=data["total"],eta=data["eta_minutes"],status="PLACED",history=[{"status":"PLACED","at":now}],created=now,updated=now)
        db.add(o);db.execute(delete(CartItem).where(CartItem.user_id==u.id));u.cart_version+=1;u.constraints={};db.flush()
        return {"kind":"order","order":order_data(o)}
def orders(uid):
    with tx(uid) as (db,u):return [order_data(o) for o in db.scalars(select(Order).where(Order.user_id==u.id).order_by(Order.created.desc()))]
def track_order(uid,order_id=None):
    with tx(uid) as (db,u):
        stmt=select(Order).where(Order.user_id==uid)
        stmt=stmt.where(Order.id==order_id) if order_id else stmt.order_by(Order.created.desc()).limit(1)
        o=db.scalar(stmt)
        if not o:fail("Order not found",404)
        return order_data(o)
def cancel_order(uid,order_id):
    with tx(uid) as (db,u):
        o=db.scalar(select(Order).where(Order.id==order_id,Order.user_id==uid).with_for_update())
        if not o:fail("Order not found",404)
        if o.status not in ["PLACED","ACCEPTED","PREPARING"]:fail("Order can no longer be cancelled",409)
        o.status="CANCELLED";o.updated=time.time();o.history=o.history+[{"status":o.status,"at":o.updated}]
        return order_data(o)
def advance_orders(seconds=15,now=None):
    now=time.time() if now is None else now
    with LOCK,SessionLocal.begin() as db:
        for o in db.scalars(select(Order).where(Order.status.in_(STATUSES[:-1])).with_for_update()):
            if now-o.updated>=seconds:
                o.status=STATUSES[STATUSES.index(o.status)+1];o.updated=now;o.history=o.history+[{"status":o.status,"at":now}]
def get_profile(uid):
    with tx(uid) as (db,u):return profile(u)
def update_profile(uid,p):
    with tx(uid) as (db,u):
        apply_profile(u,p);u.cart_version+=1;return profile(u)
def memory_get(uid):
    with tx(uid) as (db,u):return dict(u.memory)
def memory_set(uid,m):
    with tx(uid) as (db,u):u.memory=m

def dismiss_confirmation(uid,cid):
    with tx(uid) as (db,u):
        c=db.get(Confirmation,cid)
        if not c or c.user_id!=u.id:fail("Confirmation not found",404)
        c.used=True
        m=dict(u.memory)
        if m.get("pending")==cid:m.pop("pending",None);u.memory=m
        return {"dismissed":True}
def reset_memory(uid):
    with tx(uid) as (db,u):
        cid=u.memory.get("pending")
        if cid:
            c=db.get(Confirmation,cid)
            if c and c.user_id==u.id:c.used=True
        u.memory={}
        return {"reset":True}
