from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from config import (
    ACTIVITIES_MIN_VISITS_THRESHOLD,
    ECE_MIN_SESSIONS_THRESHOLD,
    MHPSS_PROGRAM_VISIT_THRESHOLDS,
    SAFE_FAMILIES_ADULT_MIN_SESSIONS_THRESHOLD,
    SAFE_FAMILIES_CHILD_MIN_SESSIONS_THRESHOLD,
)
from core import p01_cp_services_from_attendance_core
from mapping_service import AdultAttendanceMapping, ChildAttendanceMapping
from utils import parse_mixed_date


@dataclass(frozen=True)
class IndicatorResult:
    indicator_id: str
    total: int
    monthly_table: pd.DataFrame
    events: pd.DataFrame


@dataclass(frozen=True)
class IndicatorMappings:
    child: ChildAttendanceMapping
    adult: AdultAttendanceMapping
    p01: ChildAttendanceMapping


def _normalize_program_name(value: object) -> str:
    return str(value).strip().casefold().replace("-", "_").replace(" ", "_")


def _normalize_child_bucket(series: pd.Series) -> pd.Series:
    s = series.astype("string").str.strip().str.casefold()
    out = pd.Series("unknown", index=s.index, dtype="string")
    out = out.mask(s.isin({"girl", "female"}), "girls")
    out = out.mask(s.isin({"boy", "male"}), "boys")
    return out


def _normalize_adult_bucket(series: pd.Series) -> pd.Series:
    s = series.astype("string").str.strip().str.casefold()
    out = pd.Series("unknown", index=s.index, dtype="string")
    out = out.mask(s.eq("female"), "women")
    out = out.mask(s.eq("male"), "men")
    return out


def _monthly_table_from_events(events: pd.DataFrame) -> pd.DataFrame:
    row_order = ["girls", "boys", "women", "men"]
    if events.empty:
        return pd.DataFrame({"Gender": [*row_order, "Total"], "Total": [0, 0, 0, 0, 0]})

    work = events.copy()
    work["Month"] = work["Month"].astype("string").fillna("Unknown")
    work["Bucket"] = work["Bucket"].astype("string").fillna("unknown")
    c = (
        work.groupby(["Bucket", "Month"]).size().rename("Count").reset_index()
        .pivot(index="Bucket", columns="Month", values="Count")
        .fillna(0)
    )
    month_cols = sorted([str(col) for col in c.columns if str(col) != "nan"])
    c = c.reindex(columns=month_cols, fill_value=0)
    c["Total"] = c.sum(axis=1) if month_cols else 0
    pivot = c.reindex(index=row_order, fill_value=0).copy()
    total_row = c.sum(axis=0)

    out = pivot.reset_index().rename(columns={"Bucket": "Gender"})
    out = pd.concat([out, pd.DataFrame([{"Gender": "Total", **total_row.to_dict()}])], ignore_index=True)
    for col in [*month_cols, "Total"]:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype(int)
    return out[["Gender", *month_cols, "Total"]]


def _threshold_events(
    source_df: pd.DataFrame,
    id_col: str,
    program_col: str,
    date_col: str,
    attendance_id_col: str,
    gender_col: str,
    threshold: int,
    allowed_programs: set[str] | None,
    gender_norm: Callable[[pd.Series], pd.Series],
    require_date_for_count: bool = True,
) -> pd.DataFrame:
    program = source_df[program_col].astype("string").apply(_normalize_program_name)
    dt = parse_mixed_date(source_df[date_col])
    pid = source_df[id_col].astype("string").str.strip()
    attendance_id = source_df[attendance_id_col].astype("string").str.strip()
    g = gender_norm(source_df[gender_col])

    base = pd.DataFrame(
        {
            "_id": pid,
            "_program": program,
            "_dt": dt,
            "_attendance_id": attendance_id,
            "_gender": g,
            "_row": range(len(source_df)),
        }
    )
    base = base[base["_id"].notna() & base["_id"].ne("")].copy()
    if require_date_for_count:
        base = base[base["_dt"].notna()].copy()
    if allowed_programs is None:
        base = base[base["_program"].notna() & base["_program"].ne("")].copy()
    else:
        pset = {_normalize_program_name(p) for p in allowed_programs}
        base = base[base["_program"].isin(pset)].copy()

    base["_visit_key"] = base["_attendance_id"]
    missing_visit = base["_visit_key"].isna() | base["_visit_key"].eq("")
    base.loc[missing_visit, "_visit_key"] = base.loc[missing_visit, "_row"].astype(str).radd("row:")

    base = (
        base.sort_values(["_id", "_dt", "_row"])
        .drop_duplicates(["_id", "_visit_key"], keep="first")
        .reset_index(drop=True)
    )
    base["_visit_n"] = base.groupby("_id").cumcount() + 1
    q = base[base["_visit_n"] == threshold].copy()
    if q.empty:
        return pd.DataFrame(columns=["Month", "Bucket", "Participant ID"])
    q["Month"] = q["_dt"].dt.to_period("M").astype("string").fillna("Unknown")
    return q[["Month", "_gender", "_id"]].rename(columns={"_gender": "Bucket", "_id": "Participant ID"})


def _mhpss_events_children(df: pd.DataFrame, mapping: ChildAttendanceMapping) -> pd.DataFrame:
    program = df[mapping.program_col].astype("string").apply(_normalize_program_name)
    dt = parse_mixed_date(df[mapping.date_col])
    pid = df[mapping.child_id_col].astype("string").str.strip()
    attendance_id = df[mapping.attendance_id_col].astype("string").str.strip()
    g = _normalize_child_bucket(df[mapping.gender_col])
    thresholds = dict(MHPSS_PROGRAM_VISIT_THRESHOLDS)

    base = pd.DataFrame(
        {
            "_id": pid,
            "_program": program,
            "_dt": dt,
            "_attendance_id": attendance_id,
            "_gender": g,
            "_row": range(len(df)),
        }
    )
    base = base[
        base["_id"].notna()
        & base["_id"].ne("")
        & base["_dt"].notna()
        & base["_program"].isin(thresholds.keys())
    ].copy()

    base["_visit_key"] = base["_attendance_id"]
    missing_visit = base["_visit_key"].isna() | base["_visit_key"].eq("")
    base.loc[missing_visit, "_visit_key"] = base.loc[missing_visit, "_row"].astype(str).radd("row:")
    base = (
        base.sort_values(["_id", "_program", "_dt", "_row"])
        .drop_duplicates(["_id", "_program", "_visit_key"], keep="first")
        .reset_index(drop=True)
    )
    base["_visit_n"] = base.groupby(["_id", "_program"]).cumcount() + 1
    base["_threshold"] = base["_program"].map(thresholds).astype(int)
    c = base[base["_visit_n"] == base["_threshold"]].copy()
    if c.empty:
        return pd.DataFrame(columns=["Month", "Bucket", "Participant ID"])

    prog_order = {"team_up": 0, "heart": 1, "cyr": 2, "ismf": 3}
    c["_ord"] = c["_program"].map(prog_order).fillna(99).astype(int)
    first = c.sort_values(["_id", "_dt", "_ord"]).drop_duplicates("_id", keep="first").reset_index(drop=True)
    first["Month"] = first["_dt"].dt.to_period("M").astype(str)
    return first[["Month", "_gender", "_id"]].rename(columns={"_gender": "Bucket", "_id": "Participant ID"})


def compute_indicator_results(
    indicator_preset: list[tuple[str, str]],
    attendance_df: pd.DataFrame,
    adult_attendance_df: pd.DataFrame,
    mappings: IndicatorMappings,
) -> dict[str, IndicatorResult]:
    results: dict[str, IndicatorResult] = {}

    for indicator_id, _indicator_label in indicator_preset:
        if indicator_id == "activities_cfs_mobile_children":
            child_required = [
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
            ]
            if any(col not in attendance_df.columns for col in child_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            child_events = _threshold_events(
                attendance_df,
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
                ACTIVITIES_MIN_VISITS_THRESHOLD,
                None,
                _normalize_child_bucket,
                require_date_for_count=False,
            )
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(child_events["Participant ID"].nunique() if not child_events.empty else 0),
                monthly_table=_monthly_table_from_events(child_events),
                events=child_events,
            )
            continue

        if indicator_id == "activities_cfs_mobile":
            child_required = [
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
            ]
            adult_required = [
                mappings.adult.adult_id_col,
                mappings.adult.program_col,
                mappings.adult.date_col,
                mappings.adult.attendance_id_col,
                mappings.adult.gender_col,
            ]
            if any(col not in attendance_df.columns for col in child_required) or any(col not in adult_attendance_df.columns for col in adult_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            child_events = _threshold_events(
                attendance_df,
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
                ACTIVITIES_MIN_VISITS_THRESHOLD,
                None,
                _normalize_child_bucket,
                require_date_for_count=False,
            )
            adult_events = _threshold_events(
                adult_attendance_df,
                mappings.adult.adult_id_col,
                mappings.adult.program_col,
                mappings.adult.date_col,
                mappings.adult.attendance_id_col,
                mappings.adult.gender_col,
                ACTIVITIES_MIN_VISITS_THRESHOLD,
                None,
                _normalize_adult_bucket,
                require_date_for_count=False,
            )
            events = pd.concat([child_events, adult_events], ignore_index=True)
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(events["Participant ID"].nunique() if not events.empty else 0),
                monthly_table=_monthly_table_from_events(events),
                events=events,
            )
            continue

        if indicator_id == "mhpss_children_adults":
            child_required = [
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
            ]
            if any(col not in attendance_df.columns for col in child_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            events = _mhpss_events_children(attendance_df, mappings.child)
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(events["Participant ID"].nunique() if not events.empty else 0),
                monthly_table=_monthly_table_from_events(events),
                events=events,
            )
            continue

        if indicator_id == "safe_families":
            child_required = [
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
            ]
            adult_required = [
                mappings.adult.adult_id_col,
                mappings.adult.program_col,
                mappings.adult.date_col,
                mappings.adult.attendance_id_col,
                mappings.adult.gender_col,
            ]
            if any(col not in attendance_df.columns for col in child_required) or any(col not in adult_attendance_df.columns for col in adult_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            child_events = _threshold_events(
                attendance_df,
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
                SAFE_FAMILIES_CHILD_MIN_SESSIONS_THRESHOLD,
                {"safe_families", "safe families", "jswp"},
                _normalize_child_bucket,
                require_date_for_count=False,
            )
            adult_events = _threshold_events(
                adult_attendance_df,
                mappings.adult.adult_id_col,
                mappings.adult.program_col,
                mappings.adult.date_col,
                mappings.adult.attendance_id_col,
                mappings.adult.gender_col,
                SAFE_FAMILIES_ADULT_MIN_SESSIONS_THRESHOLD,
                {"safe_families", "safe families"},
                _normalize_adult_bucket,
                require_date_for_count=False,
            )
            events = pd.concat([child_events, adult_events], ignore_index=True)
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(events["Participant ID"].nunique() if not events.empty else 0),
                monthly_table=_monthly_table_from_events(events),
                events=events,
            )
            continue

        if indicator_id == "ece_children":
            child_required = [
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
            ]
            if any(col not in attendance_df.columns for col in child_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            events = _threshold_events(
                attendance_df,
                mappings.child.child_id_col,
                mappings.child.program_col,
                mappings.child.date_col,
                mappings.child.attendance_id_col,
                mappings.child.gender_col,
                ECE_MIN_SESSIONS_THRESHOLD,
                {"ece", "early childhood education", "early_childhood_education"},
                _normalize_child_bucket,
            )
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(events["Participant ID"].nunique() if not events.empty else 0),
                monthly_table=_monthly_table_from_events(events),
                events=events,
            )
            continue

        if indicator_id == "p01_dos":
            p01_required = [
                mappings.p01.child_id_col,
                mappings.p01.program_col,
                mappings.p01.date_col,
                mappings.p01.gender_col,
                mappings.p01.age_group_col or "",
            ]
            if any(col not in attendance_df.columns for col in p01_required):
                results[indicator_id] = IndicatorResult(
                    indicator_id=indicator_id,
                    total=0,
                    monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
                    events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
                )
                continue
            p01_result = p01_cp_services_from_attendance_core(
                attendance_df,
                id_col=mappings.p01.child_id_col,
                program_col=mappings.p01.program_col,
                date_col=mappings.p01.date_col,
                gender_col=mappings.p01.gender_col,
                age_group_col=mappings.p01.age_group_col or "",
            )
            results[indicator_id] = IndicatorResult(
                indicator_id=indicator_id,
                total=int(p01_result["indicator_total"]),
                monthly_table=p01_result["table"].copy(),
                events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
            )
            continue

        results[indicator_id] = IndicatorResult(
            indicator_id=indicator_id,
            total=0,
            monthly_table=pd.DataFrame({"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]}),
            events=pd.DataFrame(columns=["Month", "Bucket", "Participant ID"]),
        )

    return results
