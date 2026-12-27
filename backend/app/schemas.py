from typing import Literal
from pydantic import BaseModel, Field, model_validator
Diet = Literal["veg","jain","eggetarian","nonveg"]
class ProfileInput(BaseModel):
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list,max_length=30)
    city: str = "Bengaluru"
    budget: int|None = Field(None,ge=1,le=100000)
    lat: float|None = Field(None,ge=-90,le=90)
    lng: float|None = Field(None,ge=-180,le=180)
    @model_validator(mode="after")
    def coords(self):
        if (self.lat is None)!=(self.lng is None): raise ValueError("Provide both latitude and longitude.")
        return self
class Register(ProfileInput):
    name:str=Field(min_length=1,max_length=100)
    email:str=Field(min_length=5,max_length=254,pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password:str=Field(min_length=8,max_length=128)
class Login(BaseModel):
    email:str
    password:str=Field(max_length=128)
class Filters(BaseModel):
    query:str=""
    restaurant_id:str|None=None
    diet:Diet|None=None
    allergens:list[str]=Field(default_factory=list)
    max_total:int|None=Field(None,ge=1)
    max_eta:int|None=Field(None,ge=1)
    min_spice:int|None=Field(None,ge=0,le=5)
    max_spice:int|None=Field(None,ge=0,le=5)
    quantity:int=Field(1,ge=1,le=50)
    limit:int=Field(12,ge=1,le=50)
class AddInput(BaseModel):
    dish_id:str
    quantity:int=Field(1,ge=0,le=50)
    mode:Literal["add","set"]="add"
    replace_dish_id:str|None=None
    diet:Diet|None=None
    allergens:list[str]=Field(default_factory=list)
    max_total:int|None=Field(None,ge=1)
    max_eta:int|None=Field(None,ge=1)
class PlaceInput(BaseModel):
    confirmation_id:str
    confirmed:bool=False
class ChatInput(BaseModel):
    message:str=Field(min_length=1,max_length=2000)
