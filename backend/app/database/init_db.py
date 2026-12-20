
from app.database.connection import Base, engine

# Import models so SQLAlchemy can register all tables
from app.models import entities


def initialize_database():
    Base.metadata.create_all(bind=engine)

    print("Database initialized successfully!")
    print("\nCreated tables:")

    for table_name in Base.metadata.tables:
        print(f"- {table_name}")


if __name__ == "__main__":
    initialize_database()
