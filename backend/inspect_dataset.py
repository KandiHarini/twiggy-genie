
import json
from pathlib import Path

DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "twiggy_genie_v1"
)

files = [
    "restaurants.json",
    "dishes.json",
    "intents.json"
]

for filename in files:
    file_path = DATASET_PATH / filename

    print("\n" + "=" * 50)
    print("FILE:", filename)

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("Root data type:", type(data).__name__)

    if isinstance(data, list):
        print("Total records:", len(data))

        if data:
            print("First record:")
            print(json.dumps(data[0], indent=4))

    elif isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

        for key, value in data.items():
            if isinstance(value, list):
                print(f"{key}: {len(value)} records")
                if value:
                    print("First record:")
                    print(json.dumps(value[0], indent=4))
            else:
                print(key, ":", type(value).__name__)
