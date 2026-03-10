import pandas as pd

from indicator_engine import IndicatorMappings, compute_indicator_results
from mapping_service import AdultAttendanceMapping, ChildAttendanceMapping


def _total_from_monthly(table: pd.DataFrame) -> int:
    if "Gender" in table.columns:
        total_row = table[table["Gender"] == "Total"]
        if total_row.empty:
            return 0
        return int(pd.to_numeric(total_row["Total"], errors="coerce").fillna(0).iloc[0])
    if "Sex" in table.columns:
        total_row = table[table["Sex"] == "Total"]
        if total_row.empty:
            return 0
        return int(pd.to_numeric(total_row["Total"], errors="coerce").fillna(0).iloc[0])
    return 0


def test_indicator_engine_totals_match_monthly_for_nansen_indicators():
    attendance_df = pd.DataFrame(
        {
            "Child ID": ["c1"] * 12 + ["c2"] * 10 + ["c3"] * 5 + ["c4"] * 5,
            "Program": (
                ["TEAM_UP"] * 12
                + ["HEART"] * 10
                + ["safe_families"] * 5
                + ["jswp"] * 5
            ),
            "Date of attendence": (
                [f"2025-01-{d:02d}" for d in range(1, 13)]
                + [f"2025-02-{d:02d}" for d in range(1, 11)]
                + [f"2025-03-{d:02d}" for d in range(1, 6)]
                + [f"2025-04-{d:02d}" for d in range(1, 6)]
            ),
            "Attendance ID": [f"A{i}" for i in range(1, 33)],
            "Gender": ["girl"] * 12 + ["boy"] * 10 + ["girl"] * 5 + ["boy"] * 5,
            "Age Group RegDate": ["10-14 years"] * 32,
        }
    )
    adult_attendance_df = pd.DataFrame(
        {
            "Adult ID": ["a1"] * 5 + ["a2"] * 2,
            "Programme name": ["safe_families"] * 5 + ["unstructured_mhpss_activities"] * 2,
            "Date attendance": [f"2025-05-{d:02d}" for d in range(1, 8)],
            "Attendance ID": [f"AD{i}" for i in range(1, 8)],
            "Gender": ["female"] * 5 + ["male"] * 2,
        }
    )

    mappings = IndicatorMappings(
        child=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
        adult=AdultAttendanceMapping(
            adult_id_col="Adult ID",
            program_col="Programme name",
            date_col="Date attendance",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
        ),
        p01=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
    )

    preset = [
        ("activities_cfs_mobile", "Activities"),
        ("mhpss_children_adults", "MHPSS"),
        ("safe_families", "Safe Families"),
        ("ece_children", "ECE"),
    ]
    results = compute_indicator_results(preset, attendance_df, adult_attendance_df, mappings)

    for indicator_id, _label in preset:
        result = results[indicator_id]
        assert result.total == _total_from_monthly(result.monthly_table)


def test_indicator_engine_totals_match_monthly_for_p01():
    attendance_df = pd.DataFrame(
        {
            "Child ID": ["1", "2", "2", "3", "4", "4", "5"],
            "Program": ["EORE", "TEAM_UP", "HEART", "TEAM_UP", "JSWP", "safe families", "EORE"],
            "Date of attendence": [
                "2025-01-05",
                "2025-01-03",
                "2025-02-10",
                "2025-03-01",
                "2025-01-10",
                "2025-01-20",
                "2025-02-15",
            ],
            "Gender": ["girl", "boy", "boy", "male", "female", "female", "female"],
            "Age Group RegDate": ["10-14 years", "15-17 years", "15-17 years", "30-59 years", "18-29 years", "18-29 years", "60 years and older"],
            "Attendance ID": [f"P{i}" for i in range(1, 8)],
        }
    )
    adult_attendance_df = pd.DataFrame(
        {
            "Adult ID": [],
            "Programme name": [],
            "Date attendance": [],
            "Attendance ID": [],
            "Gender": [],
        }
    )

    mappings = IndicatorMappings(
        child=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
        adult=AdultAttendanceMapping(
            adult_id_col="Adult ID",
            program_col="Programme name",
            date_col="Date attendance",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
        ),
        p01=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
    )

    preset = [("p01_dos", "P01 DoS")]
    results = compute_indicator_results(preset, attendance_df, adult_attendance_df, mappings)
    result = results["p01_dos"]
    assert result.total == _total_from_monthly(result.monthly_table)


def test_activities_children_indicator_excludes_adults():
    attendance_df = pd.DataFrame(
        {
            "Child ID": ["c1", "c1", "c2", "c2", "c3"],
            "Program": ["any_program", "any_program", "p2", "p2", "single"],
            "Date of attendence": ["2025-01-01", "2025-01-02", "2025-02-01", "2025-02-03", "2025-03-01"],
            "Attendance ID": ["A1", "A2", "A3", "A4", "A5"],
            "Gender": ["girl", "girl", "boy", "boy", "girl"],
            "Age Group RegDate": ["10-14 years"] * 5,
        }
    )
    adult_attendance_df = pd.DataFrame(
        {
            "Adult ID": ["a1", "a1"],
            "Programme name": ["safe_families", "safe_families"],
            "Date attendance": ["2025-01-01", "2025-01-02"],
            "Attendance ID": ["AD1", "AD2"],
            "Gender": ["female", "female"],
        }
    )

    mappings = IndicatorMappings(
        child=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
        adult=AdultAttendanceMapping(
            adult_id_col="Adult ID",
            program_col="Programme name",
            date_col="Date attendance",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
        ),
        p01=ChildAttendanceMapping(
            child_id_col="Child ID",
            program_col="Program",
            date_col="Date of attendence",
            attendance_id_col="Attendance ID",
            gender_col="Gender",
            age_group_col="Age Group RegDate",
        ),
    )

    results = compute_indicator_results(
        [("activities_cfs_mobile_children", "Children activities")],
        attendance_df,
        adult_attendance_df,
        mappings,
    )
    result = results["activities_cfs_mobile_children"]
    assert result.total == 2
    assert set(result.events["Participant ID"].tolist()) == {"c1", "c2"}
    assert set(result.events["Bucket"].tolist()) == {"girls", "boys"}
