from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ChildAttendanceMapping:
    child_id_col: str
    program_col: str
    date_col: str
    attendance_id_col: str
    gender_col: str
    age_group_col: str | None = None


@dataclass(frozen=True)
class AdultAttendanceMapping:
    adult_id_col: str
    program_col: str
    date_col: str
    attendance_id_col: str
    gender_col: str


def is_mapped(col_name: str | None, empty_option: str) -> bool:
    return (col_name is not None) and (str(col_name).strip() != "") and (col_name != empty_option)

