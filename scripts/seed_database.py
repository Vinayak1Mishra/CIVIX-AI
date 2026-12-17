"""
Fill an empty CIVIX AI database with sample data.
Run: python scripts/seed_database.py

The server also does this by itself on first start when SEED_DEMO_DATA=true.
To start over locally, stop the server, delete backend/civix_dev.db and run this again.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]

from app.database.connection import Base, engine  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    if seed_if_empty():
        print("Sample data created. Demo logins:")
        print("  Admin:    admin@civix.demo     / Admin@123")
        print("  Citizens: citizen1-3@civix.demo / Citizen@123")
        print("  Workers:  worker1-4@civix.demo  / Worker@123")
    else:
        print("The database already has users (or seeding failed, see above). Nothing was changed.")
