ACTIVITIES_MIN_VISITS_THRESHOLD = 2
SAFE_FAMILIES_CHILD_MIN_SESSIONS_THRESHOLD = 5
SAFE_FAMILIES_ADULT_MIN_SESSIONS_THRESHOLD = 5
MHPSS_PROGRAM_VISIT_THRESHOLDS = {
    "team_up": 12,
    "heart": 10,
    "cyr": 10,
    "ismf": 10,
}

STRUCTURED_DEFAULTS = {
    "programs": [
        ("TEAM_UP", "TEAM_UP Completed"),
        ("HEART", "HEART Completed"),
        ("CYR", "CYR Completed"),
        ("ISMF", "ISMF Completed"),
    ],
    "dates": {
        "TEAM_UP": "TEAM_UP Completed (12) Date",
        "HEART": "HEART Completed (10) Date",
        "CYR": "CYR Completed (10) Date",
        "ISMF": "ISMF Completed (10) Date",
    },
    "gender": "Gender",
}

CP_SERVICE_DEFAULT_LETTERS = {
    "TEAM_UP": "AL",
    "HEART": "AO",
    "CYR": "AR",
    "ISMF": "AU",
    "SAFE_FAMILIES": "AZ",
    "RECREATIONAL": "BC",
    "INFORMAL_EDU": "BD",
    "SEL": "BE",
    "SOCR": "BF",
    "EORE": "BG",
    "GBV": "BH",
    "LA": "BI",
}

CP_SERVICE_DEFAULT_NAMES = {
    "TEAM_UP": "TEAM_UP",
    "HEART": "HEART",
    "CYR": "CYR",
    "ISMF": "ISMF",
    "SAFE_FAMILIES": "SF + JSWP",
    "RECREATIONAL": "Recreational Activity",
    "INFORMAL_EDU": "Informal Education Activity",
    "SEL": "SEL",
    "SOCR": "SOCR",
    "EORE": "EORE",
    "GBV": "GBV",
    "LA": "LA",
}

SAFE_FAMILIES_DEFAULT_LETTERS = {
    "completed": "BA",
    "date": "BB",
    "gender": "U",
}

SAFE_FAMILIES_DEFAULT_NAMES = {
    "completed": "SF + JSWP Completed (5)",
    "date": "SF + JSWP Completed (5) Date",
    "gender": "Gender",
}

PROJECT_PARTNER_HIERARCHY = {
    "Nansen 2026": ["Direct", "Istok", "R2F", "LMW", "Slavic Heart (Nansen)", "Posmishka"],
    "ECHO": ["Slavic Heart (ECHO)"],
    "DoS": ["Direct", "VoR", "RC"],
}

# Indicator Monthly disaggregation mode by project.
# type_1: Gender x Month (girls/boys/women/men + Total)
# type_2: Sex x Age Group x Month (P01-style table)
PROJECT_DISAGGREGATION_TYPE = {
    "Nansen 2026": "type_1",
    "ECHO": "type_3",
    "DoS": "type_2",
}

INDICATOR_CATALOG = {
    "cp_services": "# of individuals participating in child protection services",
    "p01_dos": "P01: Number of individual beneficiaries participating in Child Protection Services",
    "structured_mhpss": "# of children who received mental health and/or psychosocial support (structured MHPSS programs)",
    "safe_families": "# of individuals who attended Safe Families positive parenting group or children’s sessions",
    "activities_cfs_mobile_children": "# of children participating in recreational CP activities and other group activities (all registered to CP/MHPSS activities)",
    "activities_cfs_mobile": "# of children/adults attending CFSs and Mobile activities",
    "mhpss_children_adults": "# of children and adults who received mental health and/or psychosocial support (MHPSS)",
    "ece_children": "# of children who received Early Childhood Education (ECE) in DLCs or mobile locations",
}

INDICATOR_LOGIC_NOTES = {
    "activities_cfs_mobile_children": (
        "Source: Attendance List (children only). "
        f"Count participant once if they have >={ACTIVITIES_MIN_VISITS_THRESHOLD} visits in any non-empty program; "
        "visits are counted by unique Attendance ID (same date can have multiple visits)."
    ),
    "activities_cfs_mobile": (
        "Source: Attendance List + Adult Attendance list. "
        f"Count participant once if they have >={ACTIVITIES_MIN_VISITS_THRESHOLD} visits in any non-empty program; "
        "visits are counted by unique Attendance ID (same date can have multiple visits)."
    ),
    "mhpss_children_adults": (
        "Source: Attendance List. Programs: TEAM_UP, HEART, CYR, ISMF. "
        f"Thresholds: TEAM_UP>={MHPSS_PROGRAM_VISIT_THRESHOLDS['team_up']}, "
        f"HEART>={MHPSS_PROGRAM_VISIT_THRESHOLDS['heart']}, "
        f"CYR>={MHPSS_PROGRAM_VISIT_THRESHOLDS['cyr']}, "
        f"ISMF>={MHPSS_PROGRAM_VISIT_THRESHOLDS['ismf']} visits "
        "(by unique Attendance ID). Each ID is counted once on first completed program."
    ),
    "safe_families": (
        "Source: Attendance List (children) + Adult Attendance list (adults). "
        "Children programs: safe_families/jswp, Adults: safe_families. "
        f"Thresholds: children>={SAFE_FAMILIES_CHILD_MIN_SESSIONS_THRESHOLD}, "
        f"adults>={SAFE_FAMILIES_ADULT_MIN_SESSIONS_THRESHOLD} "
        "sessions by unique Attendance ID per participant."
    ),
    "ece_children": (
        "Source: Attendance List. Program: ECE (name variants supported). "
        "Threshold: >=ECE_MIN_SESSIONS_THRESHOLD sessions by unique Attendance ID. "
        "This threshold is design-stage and expected to change."
    ),
    "p01_dos": (
        "Source: Attendance List. Count each Child ID once by earliest qualifying date: "
        "A) first EORE visit, or B) second visit in CP programs list."
    ),
    "cp_services": (
        "Source: Child + Adult profile sheets. "
        "Child: total sessions across CP activities >=2; "
        "Adult: Safe Families + Unstructured MHPSS + Youth Resilience >=2."
    ),
    "structured_mhpss": (
        "Source: Child profile sheet. Count child if at least one structured "
        "program (TEAM_UP/HEART/CYR/ISMF) is completed."
    ),
}

# Fallback presets when no partner-specific override exists.
PROJECT_INDICATOR_PRESETS = {
    "Nansen 2026": [
        "activities_cfs_mobile",
        "mhpss_children_adults",
        "safe_families",
        "ece_children",
    ],
    "ECHO": [
        "activities_cfs_mobile_children",
        "mhpss_children_adults",
        "safe_families",
    ],
    "DoS": ["p01_dos"],
}

# Project + partner indicator presets (overrides project defaults).
PROJECT_PARTNER_INDICATOR_PRESETS: dict[str, dict[str, list[str]]] = {
    "Nansen 2026": {},
    "ECHO": {
        "Slavic Heart (ECHO)": [
            "activities_cfs_mobile_children",
            "mhpss_children_adults",
            "safe_families",
        ],
    },
}

# Design-stage threshold for ECE indicator.
# Keep this as a standalone constant because the value is expected to change.
ECE_MIN_SESSIONS_THRESHOLD = 5
