"""Create the tables and add sample products. Safe to run again.

This is a separate command, not part of startup. When several copies of the
service start together, they must not all try to create the tables.

Run with: python -m app.init_db
"""

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Product

SAMPLE_PRODUCTS = [
    ("Mechanical keyboard", "Quiet switches, compact layout", 7900, 25),
    ("Wireless mouse", "Rechargeable, six buttons", 3450, 40),
    ("USB-C hub", "HDMI, Ethernet and three USB ports", 4900, 15),
    ("Laptop stand", "Folding aluminium stand", 2999, 30),
    ("Noise-cancelling headphones", "30 hours of battery life", 14900, 10),
    ("Webcam", "1080p with a privacy cover", 5900, 5),
]


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.scalar(select(Product.id).limit(1)) is None:
            session.add_all(
                Product(name=name, description=text, price_cents=price, stock=stock)
                for name, text, price, stock in SAMPLE_PRODUCTS
            )
            session.commit()
            print(f"Added {len(SAMPLE_PRODUCTS)} products")
        else:
            print("Products already exist, nothing added")


if __name__ == "__main__":
    main()
