from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st
from core_types import P01AttendanceResult


def render_p01_dos_tab(
    attendance_df: pd.DataFrame,
    attendance_sheet: str,
    pick_col_with_default: Callable[..., str],
    is_unmapped: Callable[[str | None], bool],
    p01_attendance_cached: Callable[[str, str, str, str, str], P01AttendanceResult],
) -> None:
    st.subheader("P01: Number of individual beneficiaries participating in Child Protection Services")
    st.caption("Source: Attendance List")
    st.info(
        "P01 logic (simple): count each Child ID once by the earliest qualifying date. "
        "A child qualifies either by first EORE visit, or by second visit in CP programs "
        "(team_up, heart, cyr, ismf, safe families, jswp, recreational_activity, "
        "informal_education_activity, sel, socr, gbv, la). "
        "If both conditions are met, the earlier date is used."
    )

    p01_c1, p01_c2 = st.columns(2)
    with p01_c1:
        p01_child_id_col = pick_col_with_default(
            attendance_df,
            "Child ID column (C)",
            "Child ID",
            key=f"p01_child_id__{attendance_sheet}",
        )
        p01_program_col = pick_col_with_default(
            attendance_df,
            "Program column (R)",
            "Program",
            key=f"p01_program__{attendance_sheet}",
        )
        p01_date_col = pick_col_with_default(
            attendance_df,
            "Date of attendance column (J)",
            "Date of attendence",
            key=f"p01_date__{attendance_sheet}",
        )
    with p01_c2:
        p01_gender_col = pick_col_with_default(
            attendance_df,
            "Gender column (L)",
            "Gender",
            key=f"p01_gender__{attendance_sheet}",
        )
        p01_age_group_col = pick_col_with_default(
            attendance_df,
            "Age Group RegDate column (M)",
            "Age Group RegDate",
            key=f"p01_age_group__{attendance_sheet}",
        )

    p01_required_mapping = {
        "Child ID": p01_child_id_col,
        "Program": p01_program_col,
        "Date of attendance": p01_date_col,
        "Gender": p01_gender_col,
        "Age Group RegDate": p01_age_group_col,
    }
    p01_missing = [label for label, col_name in p01_required_mapping.items() if is_unmapped(col_name)]
    if p01_missing:
        st.warning(f"Select required columns for P01 first: {', '.join(p01_missing)}.")
        return

    p01 = p01_attendance_cached(
        p01_child_id_col,
        p01_program_col,
        p01_date_col,
        p01_gender_col,
        p01_age_group_col,
    )
    p01_table = p01["table"]

    p01_m1, p01_m2, p01_m3 = st.columns(3)
    p01_m1.metric("P01 total beneficiaries", f"{int(p01['indicator_total']):,}")
    p01_m2.metric("Unknown sex excluded", f"{int(p01['unknown_sex_count']):,}")
    p01_m3.metric("Unknown age excluded", f"{int(p01['unknown_age_count']):,}")

    sex_tabs = st.tabs(["Female", "Male"])
    for sex_label, sex_tab in zip(["Female", "Male"], sex_tabs):
        with sex_tab:
            sex_table = p01_table[p01_table["Sex"] == sex_label].copy()
            value_cols = [c for c in sex_table.columns if c not in ("Sex", "Age Group")]
            total_row: dict[str, object] = {"Age Group": "Total"}
            for col_name in value_cols:
                total_row[col_name] = int(pd.to_numeric(sex_table[col_name], errors="coerce").fillna(0).sum())
            sex_table = pd.concat([sex_table, pd.DataFrame([{"Sex": sex_label, **total_row}])], ignore_index=True)
            sex_table = sex_table.drop(columns=["Sex"])

            st.dataframe(sex_table, use_container_width=True)
            st.download_button(
                f"Download P01 {sex_label} table (CSV)",
                data=sex_table.to_csv(index=False).encode("utf-8"),
                file_name=f"p01_cp_services_{sex_label.lower()}_monthly_table.csv",
                mime="text/csv",
                key=f"dl_p01_{sex_label.lower()}_table",
            )

    st.download_button(
        "Download P01 full table (CSV)",
        data=p01_table.to_csv(index=False).encode("utf-8"),
        file_name="p01_cp_services_monthly_table.csv",
        mime="text/csv",
        key="dl_p01_monthly_table",
    )
