from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.config import BACKEND_DIR


def test_alembic_upgrade_and_downgrade_patients_table(tmp_path: Path) -> None:
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url)
    try:
        inspector = inspect(engine)
        assert "patients" in inspector.get_table_names()

        columns = {col["name"]: col for col in inspector.get_columns("patients")}
        expected_columns = {
            "id",
            "name",
            "age",
            "notes",
            "check_datetime",
            "blood_group",
            "status",
            "created_at",
            "updated_at",
        }
        assert set(columns.keys()) == expected_columns

        assert columns["id"]["nullable"] is False
        assert columns["name"]["nullable"] is False
        assert columns["age"]["nullable"] is False
        assert columns["notes"]["nullable"] is True
        assert columns["check_datetime"]["nullable"] is False
        assert columns["blood_group"]["nullable"] is True
        assert columns["status"]["nullable"] is False
        assert columns["created_at"]["nullable"] is False
        assert columns["updated_at"]["nullable"] is False
    finally:
        engine.dispose()

    command.downgrade(alembic_cfg, "base")

    engine = create_engine(db_url)
    try:
        inspector = inspect(engine)
        assert "patients" not in inspector.get_table_names()
    finally:
        engine.dispose()
