
from pathlib import Path
from src.db.database import create_database_engine, create_database_if_not_exists


def get_project_root():

    current_path = Path(__file__).resolve()

    for parent in current_path.parents:
        if (parent / "pyproject.toml").exists():
            return parent

    raise FileNotFoundError("Could not locate project root")


def get_sql_files(sql_folder):
    """Returning numbered SQL files in their execution order."""

    sql_files = sorted(
        file_path
        for file_path in sql_folder.glob("*.sql")
        if file_path.stem[:2].isdigit()
        and file_path.stem[2:3] == "_")

    if not sql_files:
        raise FileNotFoundError(
            f"No numbered SQL files found in {sql_folder}")

    return sql_files


def execute_sql_files(connection, sql_files):
    """Executing SQL files in a single database transaction."""

    cursor = connection.cursor()

    try:
        for sql_file in sql_files:

            print(f"\nExecuting: {sql_file.name}")

            sql_content = sql_file.read_text(encoding="utf-8")

            if not sql_content.strip():
                print("Skipped: Empty SQL file.")
                continue

            cursor.execute(
                sql_content,
                prepare=False)

            print(f"Completed: {sql_file.name}")

        connection.commit()

        print("\nDatabase objects created successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()


def main():

    project_root = get_project_root()
    sql_folder = project_root / "sql"

    sql_files = get_sql_files(sql_folder)

    print("\nSTARTING DATABASE INITIALISATION")

    try:
        create_database_if_not_exists()

        engine = create_database_engine()

        try:
            connection = engine.raw_connection()

            try:
                execute_sql_files(connection, sql_files)

            finally:
                connection.close()

        finally:
            engine.dispose()

    except Exception as error:
        print(f"\nDatabase initialisation failed: {error}")
        raise


if __name__ == "__main__":
    main()