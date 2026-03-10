import pandas as pd

from core import (
    attendance_mhpss_threshold_indicator_core,
    attendance_program_threshold_visits_core,
    attendance_two_visits_any_program_core,
    attendance_unique_participants_core,
    activities_participation_core,
    activities_participation_monthly_core,
    disability_gender_core,
    geography_analysis_core,
    p01_cp_services_from_attendance_core,
    structured_core,
)
from utils import parse_mixed_date


def test_parse_mixed_date_handles_excel_serial():
    s = pd.Series([45234, "45235", "09042025", "9/5/2025", None])
    dt = parse_mixed_date(s)
    assert pd.notna(dt.iloc[0])
    assert pd.notna(dt.iloc[1])
    assert str(dt.iloc[2].date()) == "2025-09-04"
    assert str(dt.iloc[3].date()) == "2025-09-05"


def test_structured_core_counts():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "TEAM_UP Completed": ["yes", "no", "yes"],
            "HEART Completed": ["no", "no", "yes"],
        }
    )
    programs = [("TEAM_UP", "TEAM_UP Completed"), ("HEART", "HEART Completed")]
    result = structured_core(df, use_id=True, id_col="id", programs=programs, export_filter="All rows")
    assert result["n_total"] == 3
    assert result["n_any"] == 2
    assert int(result["dist"][0]) == 1


def test_geography_analysis_core_use_id_deduplicates_and_normalizes():
    df = pd.DataFrame(
        {
            "id": [1, 1, 2, 3],
            "Oblast_col": ["Kyiv", "", "Lviv", None],
            "Raion_col": ["Shevchenkivskyi", None, "Stryiskyi", ""],
            "Hromada_col": ["A", "A", "B", ""],
            "Settlement_col": ["X", "", "Y", None],
        }
    )

    result = geography_analysis_core(
        df,
        use_id=True,
        id_col="id",
        oblast_col="Oblast_col",
        raion_col="Raion_col",
        hromada_col="Hromada_col",
        settlement_col="Settlement_col",
    )

    assert result["n_total"] == 3
    assert int(result["by_oblast"].set_index("Oblast").loc["Kyiv", "Children"]) == 1
    assert int(result["by_oblast"].set_index("Oblast").loc["Lviv", "Children"]) == 1
    assert int(result["by_oblast"].set_index("Oblast").loc["Unknown", "Children"]) == 1


def test_disability_gender_core_totals_and_gender_split():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "disability": ["yes", "no", "", None],
            "gender": ["boy", "girl", "boy", ""],
        }
    )

    result = disability_gender_core(
        df,
        use_id=True,
        id_col="id",
        disability_col="disability",
        gender_col="gender",
    )

    totals = result["total_by_disability"].set_index("Disability status")["Children"]
    assert int(totals["Unknown"]) == 2
    assert int(totals["yes"]) == 1
    assert int(totals["no"]) == 1

    split = result["by_disability_gender"].set_index("Disability status")
    assert int(split.loc["yes", "boy"]) == 1
    assert int(split.loc["no", "girl"]) == 1
    assert int(split.loc["Unknown", "unknown"]) == 1


def test_activities_participation_core_counts_by_unique_child_id():
    df = pd.DataFrame(
        {
            "child_id": ["1", "1", "2", "3", "4", "5", "", None],
            "site_type": ["CFS", "Mobile", "CFS", "Mobile", "CFS", "CFS", "CFS", "CFS"],
            "program": [
                "recreational_activity",
                "recreational_activity",
                "recreational_activity",
                "EORE",
                "EORE",
                "recreational_activity",
                "recreational_activity",
                "recreational_activity",
            ],
            "gender": ["girl", "girl", "boy", "girl", "male", "female", "girl", "boy"],
        }
    )

    result = activities_participation_core(
        df,
        id_col="child_id",
        site_type_col="site_type",
        program_col="program",
        gender_col="gender",
    ).set_index("Activity")

    assert int(result.loc["Recreational activities (static)", "girl"]) == 1
    assert int(result.loc["Recreational activities (static)", "boy"]) == 1
    assert int(result.loc["Recreational activities (static)", "female"]) == 1
    assert int(result.loc["Recreational activities (static)", "Total"]) == 3

    assert int(result.loc["Recreational activities (mobile)", "girl"]) == 1
    assert int(result.loc["Recreational activities (mobile)", "Total"]) == 1

    assert int(result.loc["Provision of Explosive Ordnance Risk Education (EORE)", "girl"]) == 1
    assert int(result.loc["Provision of Explosive Ordnance Risk Education (EORE)", "male"]) == 1
    assert int(result.loc["Provision of Explosive Ordnance Risk Education (EORE)", "Total"]) == 2


def test_activities_participation_monthly_core_counts_by_child_id_and_month():
    df = pd.DataFrame(
        {
            "child_id": ["1", "1", "2", "3", "3", "4"],
            "site_type": ["CFS", "CFS", "Mobile", "CFS", "CFS", "CFS"],
            "program": [
                "recreational_activity",
                "recreational_activity",
                "recreational_activity",
                "EORE",
                "EORE",
                "EORE",
            ],
            "gender": ["girl", "girl", "boy", "male", "male", "female"],
            "date_att": ["2025-01-10", "2025-01-20", "2025-01-11", "2025-02-01", "2025-02-15", "2025-02-18"],
        }
    )

    out = activities_participation_monthly_core(
        df,
        id_col="child_id",
        site_type_col="site_type",
        program_col="program",
        gender_col="gender",
        date_col="date_att",
    )

    static_girl = out[
        (out["Activity"] == "Recreational activities (static)")
        & (out["Gender"] == "girl")
    ].iloc[0]
    assert int(static_girl["2025-01"]) == 1
    assert int(static_girl["Total"]) == 1

    mobile_boy = out[
        (out["Activity"] == "Recreational activities (mobile)")
        & (out["Gender"] == "boy")
    ].iloc[0]
    assert int(mobile_boy["2025-01"]) == 1
    assert int(mobile_boy["Total"]) == 1

    eore_male = out[
        (out["Activity"] == "Provision of Explosive Ordnance Risk Education (EORE)")
        & (out["Gender"] == "male")
    ].iloc[0]
    eore_female = out[
        (out["Activity"] == "Provision of Explosive Ordnance Risk Education (EORE)")
        & (out["Gender"] == "female")
    ].iloc[0]
    assert int(eore_male["2025-02"]) == 1
    assert int(eore_female["2025-02"]) == 1
    assert int(eore_male["Total"]) == 1
    assert int(eore_female["Total"]) == 1

    eore_total = out[
        (out["Activity"] == "Provision of Explosive Ordnance Risk Education (EORE)")
        & (out["Gender"] == "Total")
    ].iloc[0]
    assert int(eore_total["2025-02"]) == 2
    assert int(eore_total["Total"]) == 2


def test_attendance_unique_participants_core_filters_by_site():
    df = pd.DataFrame(
        {
            "child_id": ["1", "1", "2", "3", "4", "", None],
            "site_type": ["CFS", "Mobile", "School", "Mobile", "DLC", "CFS", "Mobile"],
            "program": ["a", "b", "c", "d", "e", "f", "g"],
        }
    )

    total = attendance_unique_participants_core(
        df,
        id_col="child_id",
        site_type_col="site_type",
        allowed_sites={"cfs", "mobile"},
    )
    assert total == 2  # ids: 1, 3


def test_attendance_unique_participants_core_filters_by_site_and_program():
    df = pd.DataFrame(
        {
            "child_id": ["1", "2", "2", "3", "4", "5"],
            "site_type": ["DLC", "Mobile", "Mobile", "CFS", "School", "DLC"],
            "program": ["informal_education_activity", "ece", "team_up", "ECE", "ece", "other"],
        }
    )

    total = attendance_unique_participants_core(
        df,
        id_col="child_id",
        site_type_col="site_type",
        program_col="program",
        allowed_sites={"dlc", "mobile"},
        allowed_programs={"informal_education_activity", "ece"},
    )
    assert total == 2  # ids: 1,2


def test_attendance_two_visits_any_program_core_uses_attendance_id_not_date():
    df = pd.DataFrame(
        {
            "child_id": ["1", "1", "2", "2", "3", "3"],
            "program": ["EORE", "HEART", "EORE", "EORE", "TEAM_UP", ""],
            "date_att": ["2025-01-10", "2025-01-10", "2025-01-11", "2025-01-11", "2025-01-12", "2025-01-12"],
            "attendance_id": ["A1", "A2", "B1", "B1", "C1", "C2"],
        }
    )

    total = attendance_two_visits_any_program_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        attendance_id_col="attendance_id",
    )
    # id=1 qualifies (2 distinct Attendance ID on same date)
    # id=2 does not qualify (duplicate Attendance ID B1)
    # id=3 does not qualify (second row has empty program and is excluded)
    assert total == 1


def test_attendance_two_visits_any_program_core_counts_missing_attendance_id_as_row_visit():
    df = pd.DataFrame(
        {
            "child_id": ["10", "10", "11"],
            "program": ["A", "B", "A"],
            "date_att": ["2025-02-01", "2025-02-01", "2025-02-02"],
            "attendance_id": ["", None, "Z1"],
        }
    )

    total = attendance_two_visits_any_program_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        attendance_id_col="attendance_id",
    )
    assert total == 1  # id=10 has two rows => two fallback visit keys


def test_attendance_mhpss_threshold_indicator_core_counts_once_on_first_completed_program():
    df = pd.DataFrame(
        {
            "child_id": (
                ["1"] * 22  # TEAM_UP 12 + HEART 10, still counted once
                + ["2"] * 10  # HEART 10
                + ["3"] * 9   # CYR 9 -> not qualified
            ),
            "program": (
                ["TEAM_UP"] * 12
                + ["HEART"] * 10
                + ["heart"] * 10
                + ["CYR"] * 9
            ),
            "date_att": (
                [f"2025-01-{d:02d}" for d in range(1, 13)]
                + [f"2025-02-{d:02d}" for d in range(1, 11)]
                + [f"2025-03-{d:02d}" for d in range(1, 11)]
                + [f"2025-04-{d:02d}" for d in range(1, 10)]
            ),
            "attendance_id": [f"A{i}" for i in range(1, 42)],
        }
    )

    out = attendance_mhpss_threshold_indicator_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        attendance_id_col="attendance_id",
    )

    assert int(out["indicator_total"]) == 2  # ids 1 and 2
    first_q = out["first_qualifications"]
    assert int((first_q["Participant ID"] == "1").sum()) == 1

    monthly = out["monthly_total"].set_index("Month")["MHPSS indicator achievements"]
    assert int(monthly["2025-01"]) == 1  # id1 TEAM_UP completed first in Jan
    assert int(monthly["2025-03"]) == 1  # id2 HEART completed in Mar


def test_attendance_mhpss_threshold_indicator_core_same_day_multiple_attendance_ids_count():
    df = pd.DataFrame(
        {
            "child_id": ["9"] * 10,
            "program": ["HEART"] * 10,
            "date_att": ["2025-05-10"] * 10,
            "attendance_id": [f"H{i}" for i in range(1, 11)],
        }
    )

    out = attendance_mhpss_threshold_indicator_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        attendance_id_col="attendance_id",
    )

    assert int(out["indicator_total"]) == 1
    monthly = out["monthly_total"].set_index("Month")["MHPSS indicator achievements"]
    assert int(monthly["2025-05"]) == 1


def test_attendance_program_threshold_visits_core_counts_by_attendance_id_threshold():
    df = pd.DataFrame(
        {
            "pid": ["1"] * 5 + ["2"] * 4 + ["3"] * 6,
            "program": (
                ["safe_families"] * 3
                + ["jswp"] * 2
                + ["safe_families"] * 4
                + ["safe_families"] * 6
            ),
            "att_id": [f"A{i}" for i in range(1, 16)],
        }
    )

    out = attendance_program_threshold_visits_core(
        df,
        id_col="pid",
        program_col="program",
        attendance_id_col="att_id",
        allowed_programs={"safe_families", "jswp"},
        threshold=5,
    )
    assert out == 2  # ids 1 and 3


def test_attendance_program_threshold_visits_core_deduplicates_attendance_id():
    df = pd.DataFrame(
        {
            "pid": ["10", "10", "10", "10", "10", "10"],
            "program": ["safe_families"] * 6,
            "att_id": ["X1", "X1", "X2", "X3", "X4", "X5"],
        }
    )

    out = attendance_program_threshold_visits_core(
        df,
        id_col="pid",
        program_col="program",
        attendance_id_col="att_id",
        allowed_programs={"safe_families"},
        threshold=5,
    )
    assert out == 1


def test_attendance_program_threshold_visits_core_supports_site_filter_for_ece():
    df = pd.DataFrame(
        {
            "pid": ["1"] * 5 + ["2"] * 5 + ["3"] * 5,
            "program": ["ece"] * 15,
            "att_id": [f"E{i}" for i in range(1, 16)],
            "site": ["DLC"] * 5 + ["School"] * 5 + ["Mobile"] * 5,
        }
    )

    out = attendance_program_threshold_visits_core(
        df,
        id_col="pid",
        program_col="program",
        attendance_id_col="att_id",
        allowed_programs={"ece"},
        threshold=5,
        site_type_col="site",
        allowed_sites={"dlc", "mobile"},
    )
    assert out == 2  # ids 1 and 3


def test_attendance_program_threshold_visits_core_date_filter_when_provided():
    df = pd.DataFrame(
        {
            "pid": ["1", "1", "1", "1", "1", "2", "2", "2", "2", "2"],
            "program": ["safe_families"] * 10,
            "att_id": [f"D{i}" for i in range(1, 11)],
            "dt": ["2025-01-01", "2025-01-02", None, "bad", "2025-01-05", "2025-02-01", "2025-02-02", "2025-02-03", "2025-02-04", "2025-02-05"],
        }
    )

    # id=1 has only 3 valid-date sessions; id=2 has 5 valid-date sessions.
    out = attendance_program_threshold_visits_core(
        df,
        id_col="pid",
        program_col="program",
        attendance_id_col="att_id",
        allowed_programs={"safe_families"},
        threshold=5,
        date_col="dt",
    )
    assert out == 1


def test_p01_cp_services_from_attendance_core_conditions_and_totals():
    df = pd.DataFrame(
        {
            "child_id": ["1", "2", "2", "3", "4", "4", "5"],
            "program": ["EORE", "TEAM_UP", "HEART", "TEAM_UP", "JSWP", "safe families", "EORE"],
            "date_att": [
                "2025-01-05",
                "2025-01-03",
                "2025-02-10",
                "2025-03-01",
                "2025-01-10",
                "2025-01-20",
                "2025-02-15",
            ],
            "gender": ["girl", "boy", "boy", "male", "female", "female", "female"],
            "age_group": ["10-14 years", "15-17 years", "15-17 years", "30-59 years", "18-29 years", "18-29 years", "60 years and older"],
        }
    )

    result = p01_cp_services_from_attendance_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        gender_col="gender",
        age_group_col="age_group",
    )
    table = result["table"]
    assert int(result["indicator_total"]) == 4  # ids: 1(A),2(B),4(B),5(A)

    female_10_14 = table[(table["Sex"] == "Female") & (table["Age Group"] == "10-14 years")].iloc[0]
    assert int(female_10_14["2025-01"]) == 1
    assert int(female_10_14["Total"]) == 1

    male_15_17 = table[(table["Sex"] == "Male") & (table["Age Group"] == "15-17 years")].iloc[0]
    assert int(male_15_17["2025-02"]) == 1
    assert int(male_15_17["Total"]) == 1

    total_row = table[table["Sex"] == "Total"].iloc[0]
    assert int(total_row["2025-01"]) == 2
    assert int(total_row["2025-02"]) == 2
    assert int(total_row["Total"]) == 4


def test_p01_prefers_earliest_qualifying_date_between_b_and_eore():
    df = pd.DataFrame(
        {
            "child_id": ["10", "10", "10"],
            "program": ["TEAM_UP", "HEART", "EORE"],
            "date_att": ["2025-01-01", "2025-01-05", "2025-02-10"],
            "gender": ["boy", "boy", "boy"],
            "age_group": ["15-17 years", "15-17 years", "15-17 years"],
        }
    )

    result = p01_cp_services_from_attendance_core(
        df,
        id_col="child_id",
        program_col="program",
        date_col="date_att",
        gender_col="gender",
        age_group_col="age_group",
    )
    table = result["table"]

    assert int(result["indicator_total"]) == 1
    # This ID qualifies by B on 2025-01-05 and by A on 2025-02-10.
    # Entry month must be the earliest qualifying month (2025-01).
    male_15_17 = table[(table["Sex"] == "Male") & (table["Age Group"] == "15-17 years")].iloc[0]
    assert int(male_15_17.get("2025-01", 0)) == 1
    assert int(male_15_17.get("2025-02", 0)) == 0
