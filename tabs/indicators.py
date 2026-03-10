from __future__ import annotations

from collections.abc import Callable

import streamlit as st

from indicator_engine import IndicatorResult


def render_indicators_tab(
    indicator_preset: list[tuple[str, str]],
    indicator_results: dict[str, IndicatorResult],
    selected_project: str,
    selected_partner: str,
    theme_mode: str,
    render_indicator_banner: Callable[[str, int, str], None],
) -> None:
    st.subheader("Indicators")
    st.caption(f"Preset by context: {selected_project} / {selected_partner}")
    indicator_ids = [indicator_id for indicator_id, _ in indicator_preset]
    for indicator_id, indicator_label in indicator_preset:
        result = indicator_results.get(indicator_id)
        render_indicator_banner(
            indicator_label,
            int(result.total if result is not None else 0),
            theme_mode,
        )
    if not indicator_ids:
        st.info("No indicators are configured for the selected project context.")

