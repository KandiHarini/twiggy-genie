
import json
from pathlib import Path

from database import engine, SessionLocal, Base
from models import Restaurant, Dish

# Locate the dataset folder
DATASET_DIR = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "twiggy_genie_v1"
)


def read_json(filename):
    file_path = DATASET_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_dataset():
    # Create all database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        restaurants = read_json("restaurants.json")
        dishes = read_json("dishes.json")

        print("Loading restaurants...")

        for data in restaurants:
            restaurant = db.get(Restaurant, data["id"])

            if restaurant is None:
                restaurant = Restaurant(**data)
                db.add(restaurant)
            else:
                for key, value in data.items():
                    setattr(restaurant, key, value)

        db.flush()

        print("Loading dishes...")

        for data in dishes:
            dish = db.get(Dish, data["id"])

            if dish is None:
                dish = Dish(**data)
                db.add(dish)
            else:
                for key, value in data.items():
                    setattr(dish, key, value)

        db.commit()

        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        print("\n========== DATASET RESULT ==========")
        print("Restaurants loaded:", restaurant_count)
        print("Dishes loaded:", dish_count)

        print("\nFirst restaurant:")
        first_restaurant = db.get(Restaurant, "R001")
        print(first_restaurant.name)

        print("\nFirst dish:")
        first_dish = db.get(Dish, "D0001")
        print(first_dish.name)
        print("Price:", first_dish.price)

        print("\nDataset import successful!")

    except Exception as error:
        db.rollback()
        print("Dataset import failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load_dataset()
