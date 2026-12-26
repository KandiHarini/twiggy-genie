
import os
import contextvars

import jwt
from dotenv import load_dotenv
from fastapi.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session

from database import SessionLocal
from models import User

from commerce import (
    search_restaurants as commerce_search,
    get_menu as commerce_menu,
    add_to_cart as commerce_add,
    view_cart as commerce_view
)

from order_service import (
    preview_order as service_preview,
    place_order as service_place,
    track_order as service_track,
    cancel_order as service_cancel
)


# ---------------- CONFIGURATION ----------------

load_dotenv()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


# ---------------- MCP SERVER ----------------

mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    json_response=True
)


# Stores the authenticated user ID for each request context.
current_user_id = contextvars.ContextVar(
    "current_user_id",
    default=None
)


# ---------------- USER AUTHENTICATION ----------------

def authenticated_user(db: Session):
    user_id = current_user_id.get()

    if user_id is None:
        raise ValueError("Authentication required")

    user = db.get(User, user_id)

    if user is None:
        raise ValueError("User not found")

    return user


# ---------------- JWT MIDDLEWARE ----------------

class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization",
            b""
        ).decode("utf-8")

        if not authorization.startswith("Bearer "):
            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401
            )

            await response(scope, receive, send)
            return

        token = authorization[7:].strip()

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET_KEY,
                algorithms=[JWT_ALGORITHM]
            )

            user_id = int(payload["sub"])

            with SessionLocal() as db:
                user = db.get(User, user_id)

                if user is None:
                    raise ValueError("User not found")

        except Exception:
            response = JSONResponse(
                {"detail": "Invalid or expired token"},
                status_code=401
            )

            await response(scope, receive, send)
            return

        context_token = current_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)

        finally:
            current_user_id.reset(context_token)


# ---------------- TOOL 1: SEARCH RESTAURANTS ----------------

@mcp.tool()
def search_restaurants(
    city: str = "",
    cuisine: str = "",
    max_price: int = 0,
    min_rating: float = 0,
    max_eta: int = 0
) -> list:
    """
    Search open restaurants using the authenticated user's
    city, dietary preference and allergen restrictions.
    """

    with SessionLocal() as db:

        user = authenticated_user(db)

        return commerce_search(
            db=db,
            city=city.strip() or user.city,
            diet=user.diet,
            allergens=user.allergens,
            cuisine=cuisine or None,
            max_price=max_price or None,
            min_rating=min_rating or None,
            max_eta=max_eta or None
        )


# ---------------- TOOL 2: GET MENU ----------------

@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """
    Get a restaurant's complete menu.
    """

    with SessionLocal() as db:

        authenticated_user(db)

        result = commerce_menu(
            db,
            restaurant_id
        )

        if result is None:
            raise ValueError("Restaurant not found")

        return result


# ---------------- TOOL 3: ADD TO CART ----------------

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """
    Add a dish to the authenticated user's cart.
    """

    with SessionLocal() as db:

        try:
            user = authenticated_user(db)

            result = commerce_add(
                db,
                user,
                dish_id,
                quantity
            )

            db.commit()

            return result

        except Exception:
            db.rollback()
            raise


# ---------------- TOOL 4: VIEW CART ----------------

@mcp.tool()
def view_cart() -> dict:
    """
    View the authenticated user's active cart.
    """

    with SessionLocal() as db:

        user = authenticated_user(db)

        return commerce_view(
            db,
            user.id
        )


# ---------------- TOOL 5: PREVIEW ORDER ----------------

@mcp.tool()
def preview_order() -> dict:
    """
    Preview the cart and generate an expiring
    confirmation ID before placing an order.
    """

    with SessionLocal() as db:

        try:
            user = authenticated_user(db)

            result = service_preview(
                db,
                user
            )

            db.commit()

            return result

        except Exception:
            db.rollback()
            raise


# ---------------- TOOL 6: PLACE ORDER ----------------

@mcp.tool()
def place_order(
    confirmation_id: str,
    high_value_approved: bool = False
) -> dict:
    """
    Place an order using a valid confirmation ID.
    High-value approval must only be true after
    explicit customer approval.
    """

    with SessionLocal() as db:

        try:
            user = authenticated_user(db)

            result = service_place(
                db,
                user,
                confirmation_id,
                high_value_approved
            )

            db.commit()

            return result

        except Exception:
            db.rollback()
            raise


# ---------------- TOOL 7: TRACK ORDER ----------------

@mcp.tool()
def track_order(order_id: int) -> dict:
    """
    Track an order belonging to the authenticated user.
    """

    with SessionLocal() as db:

        user = authenticated_user(db)

        return service_track(
            db,
            user,
            order_id
        )


# ---------------- TOOL 8: CANCEL ORDER ----------------

@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """
    Cancel an eligible order belonging to the authenticated user.
    """

    with SessionLocal() as db:

        try:
            user = authenticated_user(db)

            result = service_cancel(
                db,
                user,
                order_id
            )

            db.commit()

            return result

        except Exception:
            db.rollback()
            raise


# ---------------- STREAMABLE HTTP APPLICATION ----------------

mcp_http_app = mcp.streamable_http_app()

mcp_asgi_app = MCPAuthMiddleware(mcp_http_app)
