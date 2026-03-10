from __future__ import annotations

from typing import TypedDict

import pandas as pd


class AttendanceMhpssThresholdResult(TypedDict):
    indicator_total: int
    monthly_total: pd.DataFrame
    first_qualifications: pd.DataFrame


class P01AttendanceResult(TypedDict):
    table: pd.DataFrame
    indicator_total: int
    unknown_sex_count: int
    unknown_age_count: int


class DataQualityDashboardResult(TypedDict):
    summary_df: pd.DataFrame
    completed_missing_df: pd.DataFrame
    invalid_dates_df: pd.DataFrame
    duplicate_ids_df: pd.DataFrame
    gender_conflicts_df: pd.DataFrame


class ConflictResult(TypedDict):
    summary_df: pd.DataFrame
    conflicts_df: pd.DataFrame


class ChildDuplicatesResult(TypedDict):
    summary_df: pd.DataFrame
    duplicates_df: pd.DataFrame

