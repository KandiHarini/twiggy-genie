
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

from models import (
    Cart, Order, OrderItem, OrderConfirmation
)
from commerce import check_diet, check_allergens


def utc_now():
    return datetime.now(timezone.utc)


def normalize_datetime(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


# 1. Preview an order and generate confirmation ID
def preview_order(db, user):

    cart = db.query(Cart).filter_by(
        user_id=user.id,
        status="active"
    ).first()

    if not cart or not cart.items:
        raise ValueError("Your cart is empty")

    total = 0

    for item in cart.items:
        dish = item.dish

        if not dish or not dish.restaurant.is_open:
            raise ValueError("A restaurant in your cart is closed")

        if not check_diet(
            user.diet, dish.veg_type, dish.jain_friendly
        ):
            raise ValueError(f"{dish.name} violates your diet")

        if not check_allergens(user.allergens, dish.allergens):
            raise ValueError(f"{dish.name} contains a restricted allergen")

        total += dish.price * item.quantity

    if total > user.budget:
        raise ValueError("Cart exceeds your budget")

    confirmation_id = token_urlsafe(32)

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        total_amount=total,
        expires_at=utc_now() + timedelta(minutes=5)
    )

    # Freeze this cart while awaiting confirmation.
    cart.status = "pending_confirmation"

    db.add(confirmation)
    db.flush()

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 300,
        "total": total,
        "currency": "INR",
        "high_value_confirmation_required": total > 2000,
        "items": [
            {
                "dish_id": item.dish.id,
                "name": item.dish.name,
                "quantity": item.quantity,
                "unit_price": item.dish.price,
                "subtotal": item.dish.price * item.quantity
            }
            for item in cart.items
        ],
        "message": "Review your order. Explicit confirmation is required before placing it."
    }


# 2. Place an order after confirmation
def place_order(
    db,
    user,
    confirmation_id,
    high_value_approved=False
):

    confirmation = db.query(OrderConfirmation).filter_by(
        confirmation_id=confirmation_id,
        user_id=user.id
    ).first()

    if not confirmation:
        raise ValueError("Invalid confirmation ID")

    if confirmation.consumed_at is not None:
        raise ValueError("This confirmation has already been used")

    expiry = normalize_datetime(confirmation.expires_at)

    if expiry <= utc_now():
        raise ValueError("Confirmation has expired. Preview your cart again.")

    if confirmation.total_amount > 2000 and not high_value_approved:
        raise ValueError(
            "Order exceeds ₹2000. Additional customer approval is required."
        )

    cart = db.query(Cart).filter_by(
        id=confirmation.cart_id,
        user_id=user.id,
        status="pending_confirmation"
    ).first()

    if not cart or not cart.items:
        raise ValueError("Confirmed cart is no longer available")

    # Recalculate and validate the frozen cart.
    total = 0

    for item in cart.items:
        dish = item.dish

        if not dish or not dish.restaurant.is_open:
            raise ValueError("A restaurant in your cart is closed")

        if not check_diet(
            user.diet, dish.veg_type, dish.jain_friendly
        ):
            raise ValueError("Cart contains a dish violating your diet")

        if not check_allergens(user.allergens, dish.allergens):
            raise ValueError("Cart contains a restricted allergen")

        total += dish.price * item.quantity

    if total != confirmation.total_amount:
        raise ValueError("Cart total changed. Please preview again.")

    if total > user.budget:
        raise ValueError("Cart exceeds your budget")

    order = Order(
        user_id=user.id,
        status="PLACED",
        total_amount=total
    )

    db.add(order)
    db.flush()

    for item in cart.items:
        db.add(OrderItem(
            order_id=order.id,
            dish_id=item.dish.id,
            dish_name=item.dish.name,
            quantity=item.quantity,
            unit_price=item.dish.price
        ))

    confirmation.consumed_at = utc_now()
    cart.status = "ordered"

    db.flush()

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total_amount,
        "message": "Your order has been placed successfully"
    }


# 3. Track an order
def track_order(db, user, order_id):

    order = db.query(Order).filter_by(
        id=order_id,
        user_id=user.id
    ).first()

    if not order:
        raise ValueError("Order not found")

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total_amount,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "items": [
            {
                "name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price
            }
            for item in order.items
        ]
    }


# 4. Cancel an order
def cancel_order(db, user, order_id):

    order = db.query(Order).filter_by(
        id=order_id,
        user_id=user.id
    ).first()

    if not order:
        raise ValueError("Order not found")

    if order.status != "PLACED":
        raise ValueError(
            "Only orders with PLACED status can be cancelled"
        )

    order.status = "CANCELLED"
    db.flush()

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order cancelled successfully"
    }
