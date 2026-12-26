
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database import get_db, Base, engine
from models import User
from schemas import UserProfile, RestaurantSearch, AddToCartRequest

from commerce import (
    search_restaurants,
    get_menu,
    add_to_cart,
    view_cart
)

from order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order
)

from mcp_server import mcp, mcp_asgi_app


load_dotenv()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
)

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


# ---------------- MCP LIFESPAN ----------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


# ---------------- APPLICATION ----------------

app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="AI-powered food ordering backend with MCP integration",
    version="1.0.0",
    lifespan=lifespan
)

Base.metadata.create_all(bind=engine)

security = HTTPBearer()


# ---------------- REQUEST MODELS ----------------

class OrderPlacementRequest(BaseModel):
    confirmation_id: str
    high_value_approved: bool = False


# ---------------- AUTHENTICATION ----------------

def create_access_token(user_id: int):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )

    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


# ---------------- HOME ----------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running",
        "mcp_endpoint": "/mcp"
    }


# ---------------- EVALUATION TOKEN ----------------

@app.post("/api/eval/token")
def create_eval_token(
    profile: UserProfile,
    db: Session = Depends(get_db)
):
    allowed_diets = [
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ]

    diet = profile.diet.strip().lower()

    if diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet"
        )

    if not profile.city.strip():
        raise HTTPException(
            status_code=400,
            detail="City is required"
        )

    user = User(
        diet=diet,
        allergens=profile.allergens,
        city=profile.city.strip(),
        budget=profile.budget
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token(user.id)

        return {"token": token}

    except Exception:
        db.rollback()
        raise


# ---------------- RESTAURANT SEARCH ----------------

@app.post("/restaurants/search")
def restaurants_search(
    request: RestaurantSearch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    city = request.city.strip() if request.city else user.city

    return search_restaurants(
        db=db,
        city=city,
        diet=user.diet,
        allergens=user.allergens,
        cuisine=request.cuisine,
        max_price=request.max_price,
        min_rating=request.min_rating,
        max_eta=request.max_eta
    )


# ---------------- RESTAURANT MENU ----------------

@app.get("/restaurants/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    menu = get_menu(db, restaurant_id)

    if not menu:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return menu


# ---------------- CART OPERATIONS ----------------

@app.post("/cart/add")
def cart_add(
    request: AddToCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        result = add_to_cart(
            db,
            user,
            request.dish_id,
            request.quantity
        )

        db.commit()
        return result

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/cart")
def cart_view(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return view_cart(db, user.id)


# ---------------- ORDER PREVIEW ----------------

@app.post("/orders/preview")
def order_preview(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        result = preview_order(db, user)
        db.commit()
        return result

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ---------------- PLACE ORDER ----------------

@app.post("/orders/place")
def order_place(
    request: OrderPlacementRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        result = place_order(
            db=db,
            user=user,
            confirmation_id=request.confirmation_id,
            high_value_approved=request.high_value_approved
        )

        db.commit()
        return result

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ---------------- TRACK ORDER ----------------

@app.get("/orders/{order_id}")
def order_track(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        return track_order(db, user, order_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# ---------------- CANCEL ORDER ----------------

@app.post("/orders/{order_id}/cancel")
def order_cancel(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        result = cancel_order(db, user, order_id)
        db.commit()
        return result

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ---------------- HEALTH CHECK ----------------

@app.get("/health")
def health():
    return {"status": "healthy"}


# ---------------- MCP SERVER ----------------
# Mounted after the REST API routes.

app.mount("/mcp", mcp_asgi_app)
