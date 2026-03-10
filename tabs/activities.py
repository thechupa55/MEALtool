from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st


def render_activities_tab(
    attendance_df: pd.DataFrame,
    adult_attendance_df: pd.DataFrame,
    attendance_sheet: str,
    adult_attendance_sheet: str,
    pick_col_with_default: Callable[..., str],
    is_unmapped: Callable[[str | None], bool],
    activities_summary_cached: Callable[..., pd.DataFrame],
    activities_cached: Callable[..., dict[str, pd.DataFrame]],
) -> None:
    st.subheader("Activities")
    st.caption("Source: Attendance List. Counting is strictly by unique Child ID per activity.")

    a1, a2 = st.columns(2)
    with a1:
        act_child_id_col = pick_col_with_default(
            attendance_df,
            "Child ID column (C)",
            "Child ID",
            key=f"act_child_id__{attendance_sheet}",
        )
        act_site_type_col = pick_col_with_default(
            attendance_df,
            "Mobile or CFS column (I)",
            "Mobile or CFS",
            key=f"act_site_type__{attendance_sheet}",
        )
    with a2:
        act_gender_col = pick_col_with_default(
            attendance_df,
            "Gender column (L)",
            "Gender",
            key=f"act_gender__{attendance_sheet}",
        )
        act_program_col = pick_col_with_default(
            attendance_df,
            "Program column (R)",
            "Program",
            key=f"act_program__{attendance_sheet}",
        )
        act_date_col = pick_col_with_default(
            attendance_df,
            "Date of attendance column (J)",
            "Date of attendence",
            key=f"act_date__{attendance_sheet}",
        )
        _ = pick_col_with_default(
            attendance_df,
            "Attendance ID column (B)",
            "Attendance ID",
            key=f"act_attendance_id__{attendance_sheet}",
        )
    st.caption("Note: Attendance ID is used by the indicator '# of children/adults attending CFSs and Mobile activities'.")
    st.caption("For adults in this indicator, mappings come from the selected Adult Attendance sheet.")

    with st.expander("Adult Attendance mapping (for indicators)", expanded=False):
        aa1, aa2 = st.columns(2)
        with aa1:
            pick_col_with_default(
                adult_attendance_df,
                "Adult ID column",
                "Adult ID",
                key=f"aact_adult_id__{adult_attendance_sheet}",
            )
            pick_col_with_default(
                adult_attendance_df,
                "Program name column",
                "Programme name",
                key=f"aact_program__{adult_attendance_sheet}",
            )
        with aa2:
            pick_col_with_default(
                adult_attendance_df,
                "Date of attendance column",
                "Date",
                key=f"aact_date__{adult_attendance_sheet}",
            )
            pick_col_with_default(
                adult_attendance_df,
                "Attendance ID column",
                "Attendance ID",
                key=f"aact_attendance_id__{adult_attendance_sheet}",
            )
            pick_col_with_default(
                adult_attendance_df,
                "Gender column",
                "Gender",
                key=f"aact_gender__{adult_attendance_sheet}",
            )

    required_activity_mapping = {
        "Child ID": act_child_id_col,
        "Mobile or CFS": act_site_type_col,
        "Gender": act_gender_col,
        "Program": act_program_col,
    }
    missing_activity_mapping = [
        label for label, col_name in required_activity_mapping.items() if is_unmapped(col_name)
    ]
    if missing_activity_mapping:
        missing_text = ", ".join(missing_activity_mapping)
        st.warning(f"Select required Attendance List columns first: {missing_text}.")
        st.session_state.pop("activities_cached", None)
        return

    activities_summary = activities_summary_cached(
        act_child_id_col,
        act_site_type_col,
        act_program_col,
        act_gender_col,
    )
    st.markdown("**Overall by activity (unique only on activity lvl)**")
    st.dataframe(activities_summary, use_container_width=True)
    st.download_button(
        "Download activities summary (CSV)",
        data=activities_summary.to_csv(index=False).encode("utf-8"),
        file_name="activities_summary.csv",
        mime="text/csv",
        key="dl_activities_summary",
    )

    if is_unmapped(act_date_col):
        st.warning("Select 'Date of attendance' column to generate monthly breakdown.")
        st.session_state["activities_cached"] = {"summary": activities_summary, "monthly": None}
        return

    activities_all = activities_cached(
        act_child_id_col,
        act_site_type_col,
        act_program_col,
        act_gender_col,
        act_date_col,
    )
    activities_monthly = activities_all["monthly"]

    st.markdown("**Monthly by activity (unique by Date of attendance inside month only)**")
    static_name = "Recreational activities (static)"
    mobile_name = "Recreational activities (mobile)"
    eore_name = "Provision of Explosive Ordnance Risk Education (EORE)"
    tab_labels = [static_name, mobile_name, "R_static+R_mobile", eore_name]
    mt1, mt2, mt3, mt4 = st.tabs(tab_labels)

    def _render_activity_monthly_tab(tab_obj, tab_label: str, activity_name: str):
        with tab_obj:
            sub = activities_monthly[activities_monthly["Activity"] == activity_name].copy()
            if sub.empty:
                st.info("No data for this activity.")
                return
            sub = sub.drop(columns=["Activity"])
            st.dataframe(sub, use_container_width=True)
            safe_name = tab_label.replace(" ", "_").replace("(", "").replace(")", "").replace("+", "_plus_")
            st.download_button(
                f"Download {tab_label} monthly (CSV)",
                data=sub.to_csv(index=False).encode("utf-8"),
                file_name=f"activities_monthly_{safe_name}.csv",
                mime="text/csv",
                key=f"dl_activities_monthly_{safe_name}",
            )

    _render_activity_monthly_tab(mt1, static_name, static_name)
    _render_activity_monthly_tab(mt2, mobile_name, mobile_name)

    with mt3:
        combined = activities_monthly[
            activities_monthly["Activity"].isin([static_name, mobile_name])
        ].copy()
        if combined.empty:
            st.info("No data for this activity.")
        else:
            metric_cols = [
                c for c in combined.columns if c not in ("Activity", "Gender")
            ]
            combined = (
                combined.drop(columns=["Activity"])
                .groupby("Gender", as_index=False)[metric_cols]
                .sum()
            )
            gender_order = ["girl", "boy", "female", "male", "Total"]
            combined["Gender"] = pd.Categorical(
                combined["Gender"], categories=gender_order, ordered=True
            )
            combined = combined.sort_values("Gender").reset_index(drop=True)
            st.dataframe(combined, use_container_width=True)
            st.download_button(
                "Download R_static+R_mobile monthly (CSV)",
                data=combined.to_csv(index=False).encode("utf-8"),
                file_name="activities_monthly_R_static_plus_R_mobile.csv",
                mime="text/csv",
                key="dl_activities_monthly_R_static_plus_R_mobile",
            )

    _render_activity_monthly_tab(mt4, eore_name, eore_name)
    st.download_button(
        "Download activities monthly (CSV)",
        data=activities_monthly.to_csv(index=False).encode("utf-8"),
        file_name="activities_monthly.csv",
        mime="text/csv",
        key="dl_activities_monthly",
    )
    st.session_state["activities_cached"] = {
        "summary": activities_summary,
        "monthly": activities_monthly,
    }
