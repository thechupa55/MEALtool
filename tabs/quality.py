from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st


def render_data_quality_tab(
    df: pd.DataFrame,
    sheet: str,
    resolve_with_aliases: Callable[[list[str], list[str], str | None], str | None],
    pick_col_with_default: Callable[[pd.DataFrame, str, str, str | None], str],
    is_unmapped: Callable[[str | None], bool],
    parent_name_phone_conflicts_core: Callable[[pd.DataFrame, str, str], dict],
    child_name_duplicates_core: Callable[[pd.DataFrame, str, str, str, str, str], dict],
    parent_phone_name_conflicts_core: Callable[[pd.DataFrame, str, str], dict],
) -> None:
    st.subheader("Data Quality Dashboard")
    st.caption("Check: identify Full Parent Name values linked to more than one distinct Parents phone.")

    dq_parent_col = resolve_with_aliases(
        df.columns.tolist(),
        ["Full Parent Name"],
        "K",
    )
    dq_phone_col = resolve_with_aliases(
        df.columns.tolist(),
        ["Parents phone", "Parent phone", "Phone"],
        "L",
    )

    if dq_parent_col is None:
        dq_parent_col = pick_col_with_default(df, "Full Parent Name column", "Full Parent Name", f"dq_parent_name__{sheet}")
    if dq_phone_col is None:
        dq_phone_col = pick_col_with_default(df, "Parents phone column", "Parents phone", f"dq_parent_phone__{sheet}")
    if is_unmapped(dq_parent_col) or is_unmapped(dq_phone_col):
        st.warning("To run parent-phone conflict check, map both: Full Parent Name and Parents phone.")
    else:
        dq_parent_phone = parent_name_phone_conflicts_core(df, dq_parent_col, dq_phone_col)
        st.dataframe(dq_parent_phone["summary_df"], use_container_width=True)
        st.dataframe(dq_parent_phone["conflicts_df"], use_container_width=True)
        st.download_button(
            "Download parent-phone conflicts (CSV)",
            data=dq_parent_phone["conflicts_df"].to_csv(index=False).encode("utf-8"),
            file_name="data_quality_parent_phone_conflicts.csv",
            mime="text/csv",
            key="dl_dq_parent_phone_conflicts",
        )

    st.divider()
    st.caption("Check: duplicate Child Full Name values with Settlement, Full Parent Name, Parents phone and Date of birth.")
    dq_child_name_col = resolve_with_aliases(df.columns.tolist(), ["Child Full Name", "Сhild Full Name"], "O")
    dq_settlement_col = resolve_with_aliases(df.columns.tolist(), ["Settlement"], "G")
    dq_parent_name_for_child_col = dq_parent_col
    dq_parent_phone_for_child_col = dq_phone_col
    dq_dob_col = resolve_with_aliases(df.columns.tolist(), ["Date of birth", "Date of Birth"], "P")

    if dq_child_name_col is None:
        dq_child_name_col = pick_col_with_default(df, "Child Full Name column", "Child Full Name", f"dq_child_name__{sheet}")
    if dq_settlement_col is None:
        dq_settlement_col = pick_col_with_default(df, "Settlement column", "Settlement", f"dq_child_settlement__{sheet}")
    if dq_dob_col is None:
        dq_dob_col = pick_col_with_default(df, "Date of birth column", "Date of birth", f"dq_child_dob__{sheet}")
    if any(
        is_unmapped(c)
        for c in [
            dq_child_name_col,
            dq_settlement_col,
            dq_parent_name_for_child_col,
            dq_parent_phone_for_child_col,
            dq_dob_col,
        ]
    ):
        st.warning("To run child duplicate check, map: Child Full Name, Settlement, Full Parent Name, Parents phone, Date of birth.")
    else:
        dq_child_dups = child_name_duplicates_core(
            df,
            dq_child_name_col,
            dq_settlement_col,
            dq_parent_name_for_child_col,
            dq_parent_phone_for_child_col,
            dq_dob_col,
        )
        st.dataframe(dq_child_dups["summary_df"], use_container_width=True)
        st.dataframe(dq_child_dups["duplicates_df"], use_container_width=True)
        st.download_button(
            "Download child name duplicates (CSV)",
            data=dq_child_dups["duplicates_df"].to_csv(index=False).encode("utf-8"),
            file_name="data_quality_child_name_duplicates.csv",
            mime="text/csv",
            key="dl_dq_child_name_duplicates",
        )

    st.divider()
    st.caption("Check: one Parents phone linked to different Full Parent Name values.")
    if is_unmapped(dq_parent_col) or is_unmapped(dq_phone_col):
        st.warning("To run phone-name conflict check, map both: Full Parent Name and Parents phone.")
    else:
        dq_phone_name = parent_phone_name_conflicts_core(df, dq_parent_col, dq_phone_col)
        st.dataframe(dq_phone_name["summary_df"], use_container_width=True)
        st.dataframe(dq_phone_name["conflicts_df"], use_container_width=True)
        st.download_button(
            "Download phone-name conflicts (CSV)",
            data=dq_phone_name["conflicts_df"].to_csv(index=False).encode("utf-8"),
            file_name="data_quality_phone_name_conflicts.csv",
            mime="text/csv",
            key="dl_dq_phone_name_conflicts",
        )

