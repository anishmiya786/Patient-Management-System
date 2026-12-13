from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import DateTime, Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


def utc_now_naive() -> datetime:
    """Return current UTC timestamp as a naive datetime (seconds precision)."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class BloodGroup(str, Enum):
    """Allowed blood group values per REQ-BE-007."""

    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"


class PatientStatus(str, Enum):
    """Server-computed patient status values per REQ-BE-007."""

    PENDING = "Pending"
    CHECKED = "Checked"
    FAILED = "Failed"


class Patient(db.Model):
    """SQLAlchemy model for the `patients` table (REQ-BE-007)."""

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    check_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    blood_group: Mapped[BloodGroup | None] = mapped_column(
        SAEnum(
            BloodGroup,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            native_enum=False,
            name="blood_group_enum",
            length=3,
        ),
        nullable=True,
    )
    status: Mapped[PatientStatus] = mapped_column(
        SAEnum(
            PatientStatus,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            native_enum=False,
            name="patient_status_enum",
            length=16,
        ),
        nullable=False,
        default=PatientStatus.PENDING,
        server_default=PatientStatus.PENDING.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utc_now_naive,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utc_now_naive,
        onupdate=utc_now_naive,
    )

    def to_dict(self) -> dict[str, Any]:
        """Serialize Patient to the exact snake_case API contract."""
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "notes": self.notes,
            "check_datetime": self.check_datetime.isoformat(timespec="seconds"),
            "blood_group": self.blood_group.value if self.blood_group is not None else None,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(timespec="seconds"),
            "updated_at": self.updated_at.isoformat(timespec="seconds"),
        }

    def __repr__(self) -> str:
        status_val = self.status.value if self.status is not None else None
        return f"<Patient id={self.id} status={status_val!r}>"
