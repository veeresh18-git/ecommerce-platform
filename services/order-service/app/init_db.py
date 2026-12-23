"""Create the tables. Safe to run again. Run with: python -m app.init_db"""

from app import models  # noqa: F401  (importing registers the tables)
from app.database import Base, engine


def main() -> None:
    Base.metadata.create_all(engine)
    print("Order tables are ready")


if __name__ == "__main__":
    main()
