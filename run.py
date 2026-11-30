"""
NorthStar project entry point.

Run from the project root with:
    uv run python run.py

To initialise the database and load raw + cleaned CSV data as well:
    uv run python run.py --setup-data

The script starts the existing Docker Compose services. It never runs
"docker compose down -v" and never deletes the PostgreSQL volume.
"""

import argparse
import importlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import text


PROJECT_ROOT = Path(__file__).resolve().parent
ENV_FILE = PROJECT_ROOT / ".env"
COMPOSE_FILE = PROJECT_ROOT / "docker-compose.yml"
APP_FILE = PROJECT_ROOT / "app.py"


def print_stage(message):
    print("\n" + "=" * 72)
    print(message)
    print("=" * 72, flush=True)


def run_command(command, description):
    print_stage(description)
    print(">", " ".join(str(part) for part in command), flush=True)
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def validate_project_files():
    required_files = [
        PROJECT_ROOT / "pyproject.toml",
        PROJECT_ROOT / "uv.lock",
        ENV_FILE,
        COMPOSE_FILE,
    ]

    missing_files = [file for file in required_files if not file.exists()]
    if missing_files:
        missing_text = "\n".join(f"  - {file}" for file in missing_files)
        raise FileNotFoundError(
            "Required project files are missing:\n" + missing_text
        )

    if not shutil.which("docker"):
        raise RuntimeError(
            "Docker CLI was not found. Start Docker Desktop and ensure "
            "'docker' is available in PowerShell."
        )


def load_environment():
    load_dotenv(ENV_FILE, override=False)


def docker_engine_is_ready():
    result = subprocess.run(
        ["docker", "info"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def start_docker_desktop():
    """
    Start Docker Desktop on Windows, then wait for its Linux engine.

    Prefer the Docker Desktop CLI. If unavailable, launch Docker Desktop.exe.
    """
    if os.name != "nt":
        raise RuntimeError(
            "Docker Engine is not running. Start your Docker daemon, then "
            "rerun this script."
        )

    print_stage("STARTING DOCKER DESKTOP")

    try:
        result = subprocess.run(
            ["docker", "desktop", "start"],
            cwd=PROJECT_ROOT,
            check=False,
        )
        if result.returncode == 0:
            return

        print(
            "'docker desktop start' was unavailable or failed. "
            "Trying the Docker Desktop application directly.",
            flush=True,
        )
    except OSError:
        print(
            "Docker Desktop CLI is unavailable. "
            "Trying the Docker Desktop application directly.",
            flush=True,
        )

    candidate_paths = [
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "Docker" / "Docker" / "Docker Desktop.exe",
        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Programs" / "Docker" / "Docker" / "Docker Desktop.exe",
    ]

    desktop_exe = next(
        (candidate for candidate in candidate_paths if candidate.exists()),
        None,
    )

    if desktop_exe is None:
        raise RuntimeError(
            "Could not locate Docker Desktop.exe. Start Docker Desktop "
            "manually from the Windows Start menu and rerun this script."
        )

    subprocess.Popen(
        [str(desktop_exe)],
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def wait_for_docker_engine(max_attempts=60, delay_seconds=2):
    print_stage("WAITING FOR DOCKER ENGINE")

    for attempt in range(1, max_attempts + 1):
        if docker_engine_is_ready():
            print("Docker Engine is ready.", flush=True)
            return

        print(
            f"Waiting for Docker Engine ({attempt}/{max_attempts})...",
            flush=True,
        )
        time.sleep(delay_seconds)

    raise RuntimeError(
        "Docker Desktop was started, but its engine did not become ready "
        "within the timeout. Open Docker Desktop, wait for startup to finish, "
        "and confirm that the Linux engine is selected."
    )


def start_docker_services():
    # Start Docker Desktop if its engine is not already available.
    # This never removes containers or persistent database volumes.
    if not docker_engine_is_ready():
        start_docker_desktop()
        wait_for_docker_engine()

    run_command(
        ["docker", "compose", "up", "-d"],
        "STARTING / REUSING DOCKER COMPOSE SERVICES",
    )


def check_database_connection(max_attempts=30, delay_seconds=2):
    from src.db.database import create_database_engine

    engine = create_database_engine()
    last_error = None

    try:
        for attempt in range(1, max_attempts + 1):
            try:
                with engine.connect() as connection:
                    database_name = connection.execute(
                        text("SELECT current_database()")
                    ).scalar_one()

                print(f"PostgreSQL is ready. Database: {database_name}")
                return

            except Exception as error:
                last_error = error
                print(
                    f"Waiting for PostgreSQL "
                    f"({attempt}/{max_attempts})...",
                    flush=True,
                )
                time.sleep(delay_seconds)

        raise RuntimeError(
            "PostgreSQL did not become available. Check Docker Desktop, "
            "docker compose ps, the compose logs, and the .env connection "
            f"settings. Last error: {last_error}"
        )

    finally:
        engine.dispose()

def run_module_main(module_name, stage_name):

    print_stage(stage_name)

    module = importlib.import_module(module_name)

    entrypoint = getattr(module, "main", None)

    if not callable(entrypoint):
        raise AttributeError(
            f"{module_name} does not expose main()."
        )

    entrypoint()

def initialise_and_load_data():

    run_module_main(
        "src.db.initialise_database",
        "INITIALISING DATABASE SCHEMAS, TABLES, CONSTRAINTS, INDEXES AND VIEWS",
    )
    run_module_main(
        "data.ingest_data",
        "INGESTING RAW CSV DATA, CLEANING DATA AND LOADING CLEANED TABLES",
    )

def check_required_database_objects():
    from src.db.database import create_database_engine

    required_objects = [
        "raw.sales",
        "raw.inventory",
        "raw.products",
        "raw.customers",
        "raw.vendors",
        "raw.warehouses",
        "cleaned.sales",
        "cleaned.inventory",
        "cleaned.products",
        "cleaned.customers",
        "cleaned.vendors",
        "cleaned.warehouses",
        "cleaned.forecast_output",
        "cleaned.reorder_recommendation",
    ]

    engine = create_database_engine()

    try:
        with engine.connect() as connection:
            missing = []

            for object_name in required_objects:
                exists = connection.execute(
                    text("SELECT to_regclass(:object_name)"),
                    {"object_name": object_name},
                ).scalar_one()

                if exists is None:
                    missing.append(object_name)

        if missing:
            missing_text = "\n".join(f"  - {name}" for name in missing)
            raise RuntimeError(
                "The database is reachable, but these required tables "
                "are missing:\n"
                f"{missing_text}\n"
                "Run with --setup-data after confirming the ingestion and "
                "initialisation scripts are safe to rerun."
            )

        print("Required raw and cleaned database tables are present.")

    finally:
        engine.dispose()


def run_forecasting():
    run_module_main(
        "src.forecasting.09_generate_final_forecasts",
        "GENERATING FINAL EIGHT-WEEK SKU FORECASTS",
    )
    run_module_main(
        "src.forecasting.10_create_forecast_submission",
        "CREATING FORECAST SUBMISSION AND PERSISTING FORECAST OUTPUT",
    )


def run_inventory():
    run_module_main(
        "src.inventory.03_save_recommendations",
        "CALCULATING AND SAVING INVENTORY RECOMMENDATIONS",
    )


def launch_streamlit():
    if not APP_FILE.exists():
        raise FileNotFoundError(
            f"Streamlit application not found: {APP_FILE}"
        )

    print_stage("STARTING NORTHSTAR STREAMLIT ASSISTANT")
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(APP_FILE),
    ]
    print(">", " ".join(command), flush=True)
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Run the NorthStar data, forecasting, inventory and RAG pipeline."
    )

    parser.add_argument(
        "--setup-data",
        action="store_true",
        help=(
            "Run database initialisation and data/ingest_data.py before "
            "forecasting. Use only after confirming the scripts are safe "
            "to rerun against the existing database."
        ),
    )
    parser.add_argument(
        "--skip-forecast",
        action="store_true",
        help="Use the forecast already stored in PostgreSQL.",
    )
    parser.add_argument(
        "--skip-inventory",
        action="store_true",
        help="Do not recalculate inventory recommendations.",
    )
    parser.add_argument(
        "--no-ui",
        action="store_true",
        help="Run backend stages without launching Streamlit.",
    )

    return parser.parse_args()


def main():
    args = parse_arguments()

    os.chdir(PROJECT_ROOT)
    validate_project_files()
    load_environment()

    print_stage("NORTHSTAR — DEMAND-DRIVEN INVENTORY ADVISOR")

    start_docker_services()
    check_database_connection()

    if args.setup_data:
        initialise_and_load_data()

    check_required_database_objects()

    if not args.skip_forecast:
        run_forecasting()
    else:
        print_stage("SKIPPING FORECAST — USING EXISTING FORECAST OUTPUT")

    if not args.skip_inventory:
        run_inventory()
    else:
        print_stage("SKIPPING INVENTORY RECOMMENDATIONS")

    if not args.no_ui:
        launch_streamlit()
    else:
        print_stage("BACKEND WORKFLOW COMPLETED — STREAMLIT NOT STARTED")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nNorthStar execution interrupted.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as error:
        print(f"\nNORTHSTAR EXECUTION FAILED: {error}", file=sys.stderr)
        raise
