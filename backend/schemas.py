from pydantic import BaseModel, Field
from typing import Optional


class UserProfile(BaseModel):
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = Field(default=500, gt=0)


class RestaurantSearch(BaseModel):
    city: str
    cuisine: Optional[str] = None
    veg_only: bool = False
    max_price: Optional[int] = None
    min_rating: Optional[float] = None
    max_eta: Optional[int] = None


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class OrderRequest(BaseModel):
    confirmation_id: str
