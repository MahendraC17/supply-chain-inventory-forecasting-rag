
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# env
project_root = Path(__file__).resolve().parents[1]
load_dotenv(project_root / ".env")

def create_database_engine():
    """ Craeatng engine"""
    database_url = (
        f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
        f"{os.getenv('POSTGRES_PASSWORD')}@"
        f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
        f"{os.getenv('POSTGRES_PORT', '5433')}/"
        f"{os.getenv('POSTGRES_DB')}")

    return create_engine(database_url)


# Testing connection
def test_connection(engine):
    """ Testing connection"""
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user"))

        database, user = result.fetchone()

        print(f"Connected database: {database}")
        print(f"Authenticated user: {user}")


def main():
    engine = create_database_engine()

    try:
        test_connection(engine)
    except Exception as error:
        print(f"Database connection failed: {error}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
