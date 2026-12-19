import json
import sys
from pathlib import Path

from pymongo import MongoClient


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def create_database():
    base_dir = Path(__file__).resolve().parent
    repo_root = base_dir.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from core.config import Config

    users_path = base_dir / "users.json"
    items_path = base_dir / "items.json"
    entity_declarations_path = base_dir / "entity_declarations.json"

    db_uri = Config.DB_URI

    if not db_uri:
        raise SystemExit("DB_URI is not set. Set DB_URI or DB_* env vars.")

    client = MongoClient(db_uri)
    db = client["shopping_network"]

    users = load_json(users_path)
    items = load_json(items_path)
    entity_declarations = load_json(entity_declarations_path)

    if users:
        db.users.delete_many({})
        db.users.insert_many(users)

    if items:
        db.items.delete_many({})
        db.items.insert_many(items)

    if entity_declarations:
        db.entity_declarations.delete_many({})
        db.entity_declarations.insert_many(entity_declarations)

    print(
        "Seed complete: users ->",
        len(users),
        ", items ->",
        len(items),
        ", entity_declarations ->",
        len(entity_declarations),
    )

if __name__ == "__main__":
    create_database()
