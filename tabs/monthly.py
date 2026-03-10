from __future__ import annotations

import pandas as pd
import streamlit as st

from indicator_engine import IndicatorResult

TYPE_3_COLUMNS = [
    "Sex disaggregation",
    "Age disaggregation",
    "Status disaggregation",
    "Disability disaggregation",
]
TYPE_3_STATUSES = ["Local", "IDP", "Returnee"]
TYPE_3_DISABILITIES = ["Without disability", "With disability"]
TYPE_3_AGE_LABELS = {
    "Female": [
        "# of girls (0-59 months)",
        "# of girls (5-17 years)",
        "# of women (18-49 years)",
        "# of women (50+ years)",
    ],
    "Male": [
        "# of boys (0-59 months)",
        "# of boys (5-17 years)",
        "# of men (18-49 years)",
        "# of men (50+ years)",
    ],
}


def _append_type3_vertical_total(df: pd.DataFrame, month_cols: list[str]) -> pd.DataFrame:
    if df.empty:
        return df
    total_row = {
        "Sex disaggregation": "Total",
        "Age disaggregation": "Total",
        "Status disaggregation": "Total",
        "Disability disaggregation": "Total",
    }
    for col in month_cols:
        total_row[col] = int(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())
    total_row["Total"] = int(pd.to_numeric(df["Total"], errors="coerce").fillna(0).sum())
    return pd.concat([df, pd.DataFrame([total_row])], ignore_index=True)


def _safe_text(v: object, default: str = "") -> str:
    s = str(v).strip()
    if not s or s.casefold() in {"nan", "none"}:
        return default
    return s


def _bucket_to_sex(bucket: str) -> str | None:
    b = str(bucket).strip().casefold()
    if b in {"girls", "women"}:
        return "Female"
    if b in {"boys", "men"}:
        return "Male"
    return None


def _normalize_status(value: object) -> str | None:
    s = _safe_text(value).casefold()
    if not s:
        return None
    if "idp" in s:
        return "IDP"
    if "return" in s:
        return "Returnee"
    if "local" in s:
        return "Local"
    return None


def _normalize_disability(value: object) -> str | None:
    s = _safe_text(value).casefold()
    if not s:
        return None
    if "without" in s and "disab" in s:
        return "Without disability"
    if "with" in s and "disab" in s:
        return "With disability"
    if s in {"no", "n", "false", "0"}:
        return "Without disability"
    if s in {"yes", "y", "true", "1"}:
        return "With disability"
    return None


def _age_band_from_value(value: object) -> int | None:
    s = _safe_text(value).casefold()
    if not s:
        return None

    if "0-59" in s and "month" in s:
        return 1
    if "5-17" in s and "year" in s:
        return 2
    if "18-49" in s and "year" in s:
        return 3
    if "50+" in s:
        return 4

    digits = "".join(ch if ch.isdigit() else " " for ch in s).split()
    if not digits:
        return None

    try:
        num = int(digits[0])
    except ValueError:
        return None

    if "month" in s:
        if 0 <= num <= 59:
            return 1
        years = num / 12
    else:
        years = float(num)

    if years < 5:
        return 1
    if years <= 17:
        return 2
    if years <= 49:
        return 3
    return 4


def _age_label_for_sex(sex: str, age_value: object) -> str | None:
    band = _age_band_from_value(age_value)
    if band is None:
        return None
    labels = TYPE_3_AGE_LABELS.get(sex)
    if not labels:
        return None
    return labels[band - 1]


def _to_type_3_from_monthly_totals(monthly_table: pd.DataFrame) -> pd.DataFrame:
    month_cols = [c for c in monthly_table.columns if c not in {"Gender", "Total"}]

    def _value(gender_row: str, col: str) -> int:
        row = monthly_table[monthly_table["Gender"] == gender_row]
        if row.empty or col not in row.columns:
            return 0
        return int(pd.to_numeric(row[col], errors="coerce").fillna(0).iloc[0])

    rows = []
    for sex in ["Female", "Male"]:
        labels = TYPE_3_AGE_LABELS[sex]
        mapped = ["girls", "girls", "women", "women"] if sex == "Female" else ["boys", "boys", "men", "men"]
        for age_label, gender_bucket in zip(labels, mapped):
            for status in TYPE_3_STATUSES:
                for disability in TYPE_3_DISABILITIES:
                    rows.append(
                        {
                            "Sex disaggregation": sex,
                            "Age disaggregation": age_label,
                            "Status disaggregation": status,
                            "Disability disaggregation": disability,
                            **{col: _value(gender_bucket, col) if (status == "Local" and disability == "Without disability") else 0 for col in month_cols},
                        }
                    )

    out = pd.DataFrame(rows)
    if month_cols:
        for col in month_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype(int)
        out["Total"] = out[month_cols].sum(axis=1).astype(int)
    else:
        out["Total"] = 0
    out = out[[*TYPE_3_COLUMNS, *month_cols, "Total"]]
    return _append_type3_vertical_total(out, month_cols)


def _to_type_3_from_events(
    events: pd.DataFrame,
    monthly_table: pd.DataFrame,
    child_profile_df: pd.DataFrame | None = None,
    child_profile_id_col: str | None = None,
    child_status_col: str | None = None,
    child_disability_col: str | None = None,
    child_age_col: str | None = None,
    adult_profile_df: pd.DataFrame | None = None,
    adult_profile_id_col: str | None = None,
    adult_status_col: str | None = None,
    adult_disability_col: str | None = None,
    adult_age_col: str | None = None,
) -> pd.DataFrame:
    if events.empty or any(col not in events.columns for col in ("Participant ID", "Bucket", "Month")):
        return _to_type_3_from_monthly_totals(monthly_table)

    child_attrs_ready = (
        child_profile_df is not None
        and child_profile_id_col is not None
        and child_status_col is not None
        and child_disability_col is not None
        and child_age_col is not None
        and all(
            c in child_profile_df.columns
            for c in [child_profile_id_col, child_status_col, child_disability_col, child_age_col]
        )
    )

    adult_attrs_ready = (
        adult_profile_df is not None
        and adult_profile_id_col is not None
        and adult_status_col is not None
        and adult_age_col is not None
        and all(
            c in adult_profile_df.columns
            for c in [adult_profile_id_col, adult_status_col, adult_age_col]
        )
    )

    if not child_attrs_ready and not adult_attrs_ready:
        return _to_type_3_from_monthly_totals(monthly_table)

    work = events.copy()
    work["Participant ID"] = work["Participant ID"].astype("string").str.strip()
    work["Month"] = work["Month"].astype("string").fillna("Unknown")

    work["Sex disaggregation"] = work["Bucket"].map(_bucket_to_sex)
    work = work[work["Sex disaggregation"].isin(["Female", "Male"])].copy()

    typed_parts: list[pd.DataFrame] = []

    if child_attrs_ready:
        child_work = work[work["Bucket"].astype("string").str.casefold().isin(["girls", "boys"])].copy()
        if not child_work.empty:
            child_profile = child_profile_df[
                [child_profile_id_col, child_status_col, child_disability_col, child_age_col]
            ].copy()
            child_profile.columns = ["Participant ID", "_status", "_disability", "_age"]
            child_profile["Participant ID"] = child_profile["Participant ID"].astype("string").str.strip()
            child_profile = child_profile.drop_duplicates(subset=["Participant ID"], keep="first")
            typed_child = child_work.merge(child_profile, on="Participant ID", how="inner")
            typed_child["Age disaggregation"] = typed_child.apply(
                lambda r: _age_label_for_sex(str(r["Sex disaggregation"]), r["_age"]),
                axis=1,
            )
            typed_child["Status disaggregation"] = typed_child["_status"].map(_normalize_status)
            typed_child["Disability disaggregation"] = typed_child["_disability"].map(_normalize_disability)
            typed_child = typed_child.dropna(subset=[*TYPE_3_COLUMNS])
            if not typed_child.empty:
                typed_parts.append(typed_child)

    if adult_attrs_ready:
        adult_work = work[work["Bucket"].astype("string").str.casefold().isin(["women", "men"])].copy()
        if not adult_work.empty:
            adult_cols = [adult_profile_id_col, adult_status_col, adult_age_col]
            has_adult_disability = (
                adult_disability_col is not None and adult_disability_col in adult_profile_df.columns
            )
            if has_adult_disability and adult_disability_col is not None:
                adult_cols.append(adult_disability_col)

            adult_profile = adult_profile_df[adult_cols].copy()
            rename_map = {
                adult_profile_id_col: "Participant ID",
                adult_status_col: "_status",
                adult_age_col: "_age",
            }
            if has_adult_disability and adult_disability_col is not None:
                rename_map[adult_disability_col] = "_disability"
            adult_profile = adult_profile.rename(columns=rename_map)
            adult_profile["Participant ID"] = adult_profile["Participant ID"].astype("string").str.strip()
            adult_profile = adult_profile.drop_duplicates(subset=["Participant ID"], keep="first")

            typed_adult = adult_work.merge(adult_profile, on="Participant ID", how="inner")
            typed_adult["Age disaggregation"] = typed_adult.apply(
                lambda r: _age_label_for_sex(str(r["Sex disaggregation"]), r["_age"]),
                axis=1,
            )
            typed_adult["Status disaggregation"] = typed_adult["_status"].map(_normalize_status)
            if "_disability" in typed_adult.columns:
                typed_adult["Disability disaggregation"] = typed_adult["_disability"].map(_normalize_disability)
            else:
                # Adult profile can legitimately miss disability field.
                typed_adult["Disability disaggregation"] = "Without disability"
            typed_adult = typed_adult.dropna(subset=[*TYPE_3_COLUMNS])
            if not typed_adult.empty:
                typed_parts.append(typed_adult)

    if not typed_parts:
        return _to_type_3_from_monthly_totals(monthly_table)
    typed = pd.concat(typed_parts, ignore_index=True)

    grouped = (
        typed.groupby([*TYPE_3_COLUMNS, "Month"], dropna=False)
        .size()
        .rename("Count")
        .reset_index()
    )
    pivot = grouped.pivot(index=TYPE_3_COLUMNS, columns="Month", values="Count").fillna(0)
    month_cols = sorted(str(c) for c in pivot.columns if str(c) != "nan")
    pivot = pivot.reindex(columns=month_cols, fill_value=0)

    ordered_rows = []
    for sex in ["Female", "Male"]:
        for age in TYPE_3_AGE_LABELS[sex]:
            for status in TYPE_3_STATUSES:
                for disability in TYPE_3_DISABILITIES:
                    ordered_rows.append(
                        {
                            "Sex disaggregation": sex,
                            "Age disaggregation": age,
                            "Status disaggregation": status,
                            "Disability disaggregation": disability,
                        }
                    )

    out = pd.DataFrame(ordered_rows)
    if not pivot.empty:
        out = out.merge(pivot.reset_index(), on=TYPE_3_COLUMNS, how="left")

    for col in month_cols:
        if col not in out.columns:
            out[col] = 0
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype(int)

    out["Total"] = out[month_cols].sum(axis=1).astype(int) if month_cols else 0
    out = out[[*TYPE_3_COLUMNS, *month_cols, "Total"]]
    return _append_type3_vertical_total(out, month_cols)


def render_indicator_monthly_tab(
    indicator_preset: list[tuple[str, str]],
    indicator_results: dict[str, IndicatorResult],
    disaggregation_type: str = "type_1",
    child_profile_df: pd.DataFrame | None = None,
    child_profile_id_col: str | None = None,
    child_status_col: str | None = None,
    child_disability_col: str | None = None,
    child_age_col: str | None = None,
    adult_profile_df: pd.DataFrame | None = None,
    adult_profile_id_col: str | None = None,
    adult_status_col: str | None = None,
    adult_disability_col: str | None = None,
    adult_age_col: str | None = None,
) -> None:
    st.subheader("Indicator Monthly")
    if disaggregation_type == "type_2":
        st.caption("Disaggregation: type_2 (Sex + Age Group + Month).")
    elif disaggregation_type == "type_3":
        st.caption("Disaggregation: type_3 (Sex + Age + Status + Disability + Month).")
    else:
        st.caption("Disaggregation: type_1 (girls/boys/women/men + Total by months).")
    if not indicator_preset:
        st.info("No monthly indicators configured for selected context.")
        return

    for i, (indicator_id, label) in enumerate(indicator_preset, start=1):
        table = indicator_results.get(indicator_id)
        st.markdown(f"**{i}) {label}**")
        if table is None:
            st.dataframe(
                {"Gender": ["girls", "boys", "women", "men", "Total"], "Total": [0, 0, 0, 0, 0]},
                use_container_width=True,
            )
            continue

        if disaggregation_type == "type_2" and indicator_id == "p01_dos":
            p01_table = table.monthly_table.copy()
            sex_tabs = st.tabs(["Female", "Male"])
            for sex_label, sex_tab in zip(["Female", "Male"], sex_tabs):
                with sex_tab:
                    sex_table = p01_table[p01_table["Sex"] == sex_label].copy()
                    value_cols = [c for c in sex_table.columns if c not in ("Sex", "Age Group")]
                    total_row: dict[str, object] = {"Age Group": "Total"}
                    for col_name in value_cols:
                        total_row[col_name] = int(pd.to_numeric(sex_table[col_name], errors="coerce").fillna(0).sum())
                    sex_table = pd.concat(
                        [sex_table, pd.DataFrame([{"Sex": sex_label, **total_row}])],
                        ignore_index=True,
                    )
                    sex_table = sex_table.drop(columns=["Sex"])
                    st.dataframe(sex_table, use_container_width=True)
            st.dataframe(p01_table[p01_table["Sex"] == "Total"], use_container_width=True)
            continue

        if disaggregation_type == "type_3":
            type_3_table = _to_type_3_from_events(
                table.events,
                table.monthly_table,
                child_profile_df=child_profile_df,
                child_profile_id_col=child_profile_id_col,
                child_status_col=child_status_col,
                child_disability_col=child_disability_col,
                child_age_col=child_age_col,
                adult_profile_df=adult_profile_df,
                adult_profile_id_col=adult_profile_id_col,
                adult_status_col=adult_status_col,
                adult_disability_col=adult_disability_col,
                adult_age_col=adult_age_col,
            )
            st.dataframe(type_3_table, use_container_width=True)
            continue

        st.dataframe(table.monthly_table, use_container_width=True)
