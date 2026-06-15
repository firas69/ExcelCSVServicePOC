"""Streamlit UI for the supplier price comparison proof of concept."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from src.config import CURRENT_REQUIRED_COLUMNS, SUPPLIER_REQUIRED_COLUMNS, Thresholds
from src.loader import load_table
from src.report_generator import generate_price_comparison_report


st.set_page_config(
    page_title="Excel Supplier Price Comparison & Margin Report",
    layout="wide",
)


def _format_summary(summary: dict[str, int]) -> pd.DataFrame:
    return pd.DataFrame({"Metric": list(summary.keys()), "Value": list(summary.values())})


def main() -> None:
    st.title("Excel Supplier Price Comparison & Margin Report")
    st.caption(
        "Upload a current product catalog and a new supplier price list to generate a clean Excel comparison report."
    )

    with st.sidebar:
        st.header("Inputs")
        current_file = st.file_uploader("Upload Current Product Catalog", type=["xlsx", "csv"])
        supplier_file = st.file_uploader("Upload New Supplier Price List", type=["xlsx", "csv"])

        st.header("Thresholds")
        low_margin = st.slider("Low margin threshold", 0, 60, 20, 1, format="%d%%") / 100
        large_cost_increase = st.slider("Large cost increase threshold", 0, 80, 15, 1, format="%d%%") / 100
        long_lead_time = st.number_input("Long lead time threshold (days)", min_value=1, max_value=90, value=14, step=1)

        generate = st.button("Generate Report", type="primary", use_container_width=True)

    if not current_file or not supplier_file:
        st.info("Upload both files to generate the comparison report.")
        return

    if not generate:
        st.write("Files are ready. Adjust thresholds if needed, then generate the report.")
        return

    try:
        current_df = load_table(current_file, CURRENT_REQUIRED_COLUMNS, current_file.name)
        supplier_df = load_table(supplier_file, SUPPLIER_REQUIRED_COLUMNS, supplier_file.name)

        output = BytesIO()
        result = generate_price_comparison_report(
            current_catalog=current_df,
            supplier_update=supplier_df,
            output_path=output,
            thresholds=Thresholds(
                low_margin=low_margin,
                large_cost_increase=large_cost_increase,
                long_lead_time=int(long_lead_time),
            ),
        )
        output.seek(0)
    except Exception as exc:
        st.error(f"Report generation failed: {exc}")
        return

    st.success("Report generated successfully.")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Matched", result.summary["Matched products"])
    metric_cols[1].metric("Review Required", result.summary["Review required"])
    metric_cols[2].metric("Low Margin", result.summary["Low margin products"])
    metric_cols[3].metric("Invalid Rows", result.summary["Invalid rows"])

    st.subheader("Summary Metrics")
    st.dataframe(_format_summary(result.summary), use_container_width=True, hide_index=True)

    st.subheader("Matched Products Preview")
    st.dataframe(result.matched_products.head(15), use_container_width=True, hide_index=True)

    st.subheader("Review Required Preview")
    st.dataframe(result.review_required.head(15), use_container_width=True, hide_index=True)

    warning_count = int(result.review_required["Warnings"].fillna("").ne("").sum()) if not result.review_required.empty else 0
    st.write(f"Warning rows: **{warning_count}**")

    st.download_button(
        "Download Excel Report",
        data=output.getvalue(),
        file_name="price_comparison_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
