from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, JSON, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class User(Base):
    __tablename__="users"
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    email:Mapped[str]=mapped_column(String(254),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(100))
    password_hash:Mapped[str]=mapped_column(String(300))
    diet:Mapped[str]=mapped_column(String(20),default="veg")
    allergens:Mapped[list]=mapped_column(JSON,default=list)
    city:Mapped[str]=mapped_column(String(40))
    lat:Mapped[float]=mapped_column(Float)
    lng:Mapped[float]=mapped_column(Float)
    budget:Mapped[int|None]=mapped_column(Integer,nullable=True)
    cart_version:Mapped[int]=mapped_column(Integer,default=0)
    constraints:Mapped[dict]=mapped_column(JSON,default=dict)
    memory:Mapped[dict]=mapped_column(JSON,default=dict)
class Token(Base):
    __tablename__="tokens"
    hash:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True)
    expires:Mapped[float]=mapped_column(Float)
class Restaurant(Base):
    __tablename__="restaurants"
    id:Mapped[str]=mapped_column(String(10),primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
    city:Mapped[str]=mapped_column(String(40),index=True)
    cuisine:Mapped[str]=mapped_column(String(80))
    description:Mapped[str]=mapped_column(Text)
    lat:Mapped[float]=mapped_column(Float)
    lng:Mapped[float]=mapped_column(Float)
    rating:Mapped[float]=mapped_column(Float)
    open_hours:Mapped[str]=mapped_column(String(40))
    is_open:Mapped[bool]=mapped_column(Boolean)
    price_band:Mapped[int]=mapped_column(Integer)
class Dish(Base):
    __tablename__="dishes"
    id:Mapped[str]=mapped_column(String(10),primary_key=True)
    restaurant_id:Mapped[str]=mapped_column(ForeignKey("restaurants.id"),index=True)
    name:Mapped[str]=mapped_column(String(150))
    veg_type:Mapped[str]=mapped_column(String(20))
    jain_friendly:Mapped[bool]=mapped_column(Boolean)
    spice_level:Mapped[int]=mapped_column(Integer)
    allergens:Mapped[list]=mapped_column(JSON)
    price:Mapped[int]=mapped_column(Integer)
    prep_minutes:Mapped[int]=mapped_column(Integer)
    rating:Mapped[float]=mapped_column(Float)
class CartItem(Base):
    __tablename__="cart_items"
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),primary_key=True)
    dish_id:Mapped[str]=mapped_column(ForeignKey("dishes.id"),primary_key=True)
    quantity:Mapped[int]=mapped_column(Integer)
    added:Mapped[float]=mapped_column(Float)
class Confirmation(Base):
    __tablename__="confirmations"
    id:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True)
    version:Mapped[int]=mapped_column(Integer)
    snapshot_hash:Mapped[str]=mapped_column(String(64))
    expires:Mapped[float]=mapped_column(Float)
    used:Mapped[bool]=mapped_column(Boolean,default=False)
    stage:Mapped[int]=mapped_column(Integer,default=1)
class Order(Base):
    __tablename__="orders"
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True)
    confirmation_id:Mapped[str]=mapped_column(ForeignKey("confirmations.id"),unique=True)
    items:Mapped[list]=mapped_column(JSON)
    total:Mapped[int]=mapped_column(Integer)
    eta:Mapped[int]=mapped_column(Integer)
    status:Mapped[str]=mapped_column(String(30))
    history:Mapped[list]=mapped_column(JSON)
    created:Mapped[float]=mapped_column(Float)
    updated:Mapped[float]=mapped_column(Float)
