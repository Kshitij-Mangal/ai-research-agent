
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables from .env
load_dotenv()

# Database configuration
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME", "neondb"),
    query={"sslmode": "require"}
)

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10
)

# Create session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

# Base class for database models
Base = declarative_base()


# Database connection test
def test_connection():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT current_database(), version()")
            )

            database, version = result.fetchone()

            print("\nDatabase connected successfully!")
            print("Database:", database)
            print("PostgreSQL version:", version)

    except Exception as error:
        print("\nDatabase connection failed!")
        print("Error:", error)


# Run connection test
if __name__ == "__main__":
    test_connection()
