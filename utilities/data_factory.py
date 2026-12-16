"""Deterministic, collision-free test data builders."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from faker import Faker

_faker = Faker()


@dataclass(frozen=True)
class Employee:
    first_name: str
    last_name: str
    middle_name: str = ""
    employee_id: str = ""

    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(part for part in parts if part)


def unique_suffix() -> str:
    """Short suffix that keeps generated records distinguishable across runs/workers."""
    return uuid4().hex[:8]


def build_employee(prefix: str = "Auto") -> Employee:
    suffix = unique_suffix()
    return Employee(
        first_name=f"{prefix}{_faker.first_name()}{suffix[:4]}",
        last_name=f"Test{_faker.last_name()}{suffix[4:]}",
        # Explicit, collision-free Employee Id: the shared demo's auto-generated ids collide.
        employee_id=uuid4().hex[:10],
    )


def build_invalid_credentials() -> tuple[str, str]:
    suffix = unique_suffix()
    return f"no_user_{suffix}", f"bad_pass_{suffix}"
