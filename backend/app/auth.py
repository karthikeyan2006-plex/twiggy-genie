import hashlib,hmac,secrets,time,uuid
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .models import User,Token
from .database import SessionLocal
from .schemas import ProfileInput
CITIES={"Bengaluru":(12.9716,77.5946),"Mumbai":(19.0760,72.8777),"Delhi":(28.6139,77.2090),"Hyderabad":(17.385,78.4867),"Chennai":(13.0827,80.2707),"Pune":(18.5204,73.8567)}
def normalize_city(city):
    city=city.strip().title()
    if city=="Bangalore":city="Bengaluru"
    if city not in CITIES:raise HTTPException(422,"Choose a supported city: "+", ".join(CITIES))
    return city
def normalize_allergens(items):
    aliases={"peanuts":"peanut","groundnut":"peanut","groundnuts":"peanut","milk":"dairy","nuts":"tree_nut","tree_nuts":"tree_nut","tree nut":"tree_nut","tree nuts":"tree_nut","eggs":"egg","prawns":"shellfish","shrimp":"shellfish","wheat":"gluten"}
    return sorted({aliases.get(x.strip().lower(),x.strip().lower().replace(" ","_")) for x in items if x.strip()})
def password_hash(password,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+":"+hashlib.pbkdf2_hmac("sha256",password.encode(),salt.encode(),600000).hex()
def digest(value):return hashlib.sha256(value.encode()).hexdigest()
def apply_profile(user,p):
    user.diet=p.diet;user.allergens=normalize_allergens(p.allergens);user.city=normalize_city(p.city)
    user.lat,user.lng=(p.lat,p.lng) if p.lat is not None else CITIES[user.city]
    user.budget=p.budget
def profile(user):
    return {k:getattr(user,k) for k in ["id","email","name","diet","allergens","city","budget","lat","lng"]}
def issue(db,user):
    value=secrets.token_urlsafe(40)
    db.add(Token(hash=digest(value),user_id=user.id,expires=time.time()+86400))
    return value
def create_user(p,email=None,name=None,password=None):
    u=User(id=uuid.uuid4().hex,email=email or f"eval-{uuid.uuid4().hex}@local.test",name=name or "Evaluation guest",password_hash=password_hash(password or secrets.token_urlsafe(32)))
    apply_profile(u,p)
    try:
        with SessionLocal.begin() as db:
            db.add(u);db.flush();token=issue(db,u)
            out={"token":token,"user":profile(u)}
        return out
    except IntegrityError:raise HTTPException(409,"Email already registered")
def login(email,password):
    with SessionLocal.begin() as db:
        u=db.scalar(select(User).where(User.email==email.strip().lower()))
        if not u or not hmac.compare_digest(u.password_hash,password_hash(password,u.password_hash.split(":")[0])):raise HTTPException(401,"Invalid email or password")
        return {"token":issue(db,u),"user":profile(u)}
def user_id(token):
    if not token:raise HTTPException(401,"Bearer token required")
    with SessionLocal() as db:
        t=db.get(Token,digest(token))
        if not t or t.expires<=time.time():raise HTTPException(401,"Invalid or expired token")
        return t.user_id
