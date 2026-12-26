
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    Index
)
from sqlalchemy.types import JSON
from sqlalchemy.orm import relationship

from database import Base


# --------------------------------
# 1. USERS
# --------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=True)

    name = Column(String(100), nullable=True)
    address = Column(String(500), nullable=True)

    diet = Column(String(30), default="veg", nullable=False)
    allergens = Column(JSON, default=list, nullable=False)

    city = Column(String(100), nullable=False)
    budget = Column(Integer, default=500, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    carts = relationship("Cart", back_populates="user")
    orders = relationship("Order", back_populates="user")


# --------------------------------
# 2. RESTAURANTS
# --------------------------------

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(20), primary_key=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False)
    cuisine = Column(String(100), nullable=False)

    description = Column(String(2000))
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    rating = Column(Float, nullable=False)
    open_hours = Column(String(50))
    is_open = Column(Boolean, default=True)

    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )


# --------------------------------
# 3. DISHES
# --------------------------------

class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(20), primary_key=True)
    restaurant_id = Column(
        String(20),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String(200), nullable=False)
    veg_type = Column(String(20), nullable=False)

    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer, default=1)

    allergens = Column(JSON, default=list, nullable=False)

    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

    __table_args__ = (
        Index("ix_dishes_restaurant_id", "restaurant_id"),
    )


# --------------------------------
# 4. CARTS
# --------------------------------

class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    status = Column(String(30), default="active")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="carts")

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


# --------------------------------
# 5. CART ITEMS
# --------------------------------

class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False
    )

    dish_id = Column(
        String(20),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False, default=1)

    cart = relationship("Cart", back_populates="items")
    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint("cart_id", "dish_id"),
    )


# --------------------------------
# 6. ORDERS
# --------------------------------

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    status = Column(String(30), default="PLACED")
    total_amount = Column(Integer, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User", back_populates="orders")

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


# --------------------------------
# 7. ORDER ITEMS
# --------------------------------

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    dish_id = Column(
        String(20),
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name = Column(String(200), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")


# --------------------------------
# 8. ORDER CONFIRMATIONS
# --------------------------------

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key=True, index=True)

    confirmation_id = Column(
        String(100),
        unique=True,
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False
    )

    total_amount = Column(Integer, nullable=False)

    expires_at = Column(DateTime(timezone=True), nullable=False)
    consumed_at = Column(DateTime(timezone=True), nullable=True)
