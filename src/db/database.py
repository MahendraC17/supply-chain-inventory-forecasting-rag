import os
from pathlib import Path
import psycopg
from psycopg import sql
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine


# envs
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")


def get_database_config():
    """ PostgreSQL connection settings."""

    return {
        "user": os.getenv("POSTGRES_USER"),
        "password": os.getenv("POSTGRES_PASSWORD"),
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5433"),
        "database": os.getenv("POSTGRES_DB")}


def create_database_if_not_exists():
    """Connect to PostgreSQL and create the db"""

    config = get_database_config()
    database_name = config["database"]

    with psycopg.connect(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        dbname="postgres",
        autocommit=True) as connection:

        with connection.cursor() as cursor:

            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database_name,))

            if cursor.fetchone():
                print(f"Database already exists: {database_name}")
            else:
                cursor.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database_name)))

                print(f"Database created: {database_name}")


def create_database_engine() -> Engine:
    """Creating SQLAlchemy """

    config = get_database_config()

    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=config["user"],
        password=config["password"],
        host=config["host"],
        port=int(config["port"]),
        database=config["database"])

    return create_engine(database_url)


def test_connection(engine):
    """Testing connection"""

    with engine.connect() as connection:
        result = connection.exec_driver_sql(
            "SELECT current_database(), current_user")

        database, user = result.fetchone()

        print(f"Connected database: {database}")
        print(f"Authenticated user: {user}")


def main():

    create_database_if_not_exists()

    engine = create_database_engine()

    try:
        test_connection(engine)
    except Exception as error:
        print(f"Database connection failed: {error}")
        raise
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()