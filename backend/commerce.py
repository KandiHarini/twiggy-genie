
from math import radians, sin, cos, sqrt, atan2

from models import Restaurant, Dish, Cart, CartItem


# Calculate distance between two geographical coordinates
def calculate_distance(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


# Calculate delivery time
def calculate_eta(prep_minutes, distance):
    travel_minutes = (distance / 25) * 60
    return round(prep_minutes + travel_minutes + 5)


# Check diet compatibility
def check_diet(diet, veg_type, jain_friendly):
    diet = (diet or "").strip().lower()
    veg_type = (veg_type or "").strip().lower()

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return veg_type == "veg" and bool(jain_friendly)

    if diet == "eggetarian":
        return veg_type in ["veg", "egg"]

    if diet == "nonveg":
        return True

    return False


# Check allergen compatibility
def check_allergens(user_allergens, dish_allergens):
    user_allergens = {
        str(a).strip().lower()
        for a in (user_allergens or [])
        if a
    }

    dish_allergens = {
        str(a).strip().lower()
        for a in (dish_allergens or [])
        if a
    }

    return user_allergens.isdisjoint(dish_allergens)


# Search restaurants and eligible dishes
def search_restaurants(
    db,
    city,
    diet="veg",
    allergens=None,
    cuisine=None,
    max_price=None,
    min_rating=None,
    max_eta=None,
    user_lat=None,
    user_lng=None
):
    allergens = allergens or []

    restaurants = db.query(Restaurant).filter(
        Restaurant.city.ilike(city),
        Restaurant.is_open == True
    ).all()

    results = []

    for restaurant in restaurants:

        if cuisine and cuisine.lower() not in restaurant.cuisine.lower():
            continue

        if min_rating is not None and restaurant.rating < min_rating:
            continue

        eligible_dishes = []

        for dish in restaurant.dishes:

            if not check_diet(
                diet,
                dish.veg_type,
                dish.jain_friendly
            ):
                continue

            if not check_allergens(allergens, dish.allergens):
                continue

            if max_price is not None and dish.price > max_price:
                continue

            distance = 0

            if user_lat is not None and user_lng is not None:
                distance = calculate_distance(
                    user_lat,
                    user_lng,
                    restaurant.lat,
                    restaurant.lng
                )

            eta = calculate_eta(dish.prep_minutes, distance)

            if max_eta is not None and eta > max_eta:
                continue

            eligible_dishes.append({
                "dish_id": dish.id,
                "name": dish.name,
                "price": dish.price,
                "spice_level": dish.spice_level,
                "rating": dish.rating,
                "prep_minutes": dish.prep_minutes,
                "eta": eta
            })

        if eligible_dishes:
            results.append({
                "restaurant_id": restaurant.id,
                "name": restaurant.name,
                "cuisine": restaurant.cuisine,
                "rating": restaurant.rating,
                "dishes": eligible_dishes
            })

    return results


# Get restaurant menu
def get_menu(db, restaurant_id):
    restaurant = db.get(Restaurant, restaurant_id)

    if not restaurant:
        return None

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "is_open": restaurant.is_open,
        "description": restaurant.description,
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating
            }
            for dish in restaurant.dishes
        ]
    }


# Get or create active cart
def get_active_cart(db, user_id):
    cart = db.query(Cart).filter_by(
        user_id=user_id,
        status="active"
    ).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.flush()

    return cart


# Add dish to cart with all safety checks
def add_to_cart(db, user, dish_id, quantity=1):

    if quantity < 1 or quantity > 20:
        raise ValueError("Quantity must be between 1 and 20")

    dish = db.get(Dish, dish_id)

    if not dish:
        raise ValueError("Dish not found")

    restaurant = dish.restaurant

    if not restaurant or not restaurant.is_open:
        raise ValueError("Restaurant is closed")

    # Check dietary restrictions
    if not check_diet(
        user.diet,
        dish.veg_type,
        dish.jain_friendly
    ):
        raise ValueError("Dish violates your dietary preference")

    # Check allergen restrictions
    if not check_allergens(
        user.allergens,
        dish.allergens
    ):
        raise ValueError("Dish contains a restricted allergen")

    # Find existing active cart without changing it
    cart = db.query(Cart).filter_by(
        user_id=user.id,
        status="active"
    ).first()

    current_total = 0
    existing_item = None

    if cart:
        for item in cart.items:
            current_total += item.dish.price * item.quantity

            if item.dish_id == dish.id:
                existing_item = item

            # Prevent mixing restaurants
            if item.dish.restaurant_id != restaurant.id:
                raise ValueError(
                    "Your cart contains items from another restaurant"
                )

    # Calculate proposed total BEFORE modifying the cart
    proposed_total = current_total + (dish.price * quantity)

    if proposed_total > user.budget:
        raise ValueError(
            f"Cart total ₹{proposed_total} exceeds your budget of ₹{user.budget}"
        )

    # Only modify the cart after every check passes
    if not cart:
        cart = get_active_cart(db, user.id)

    if existing_item:
        existing_item.quantity += quantity
    else:
        new_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity
        )
        db.add(new_item)

    db.flush()

    return {
        "cart_id": cart.id,
        "message": "Item added successfully",
        "total": proposed_total
    }


# View cart
def view_cart(db, user_id):

    cart = db.query(Cart).filter_by(
        user_id=user_id,
        status="active"
    ).first()

    if not cart:
        return {"items": [], "total": 0}

    items = []
    total = 0

    for item in cart.items:
        subtotal = item.dish.price * item.quantity
        total += subtotal

        items.append({
            "dish_id": item.dish.id,
            "name": item.dish.name,
            "quantity": item.quantity,
            "price": item.dish.price,
            "subtotal": subtotal
        })

    return {
        "cart_id": cart.id,
        "items": items,
        "total": total
    }
