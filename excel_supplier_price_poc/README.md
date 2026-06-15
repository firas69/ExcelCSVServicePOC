# Excel Supplier Price Comparison & Margin Report

A polished local automation proof of concept for comparing a current product catalog against a new supplier price list. The tool matches products by SKU, calculates cost and margin changes, flags risky rows, and generates a clean multi-sheet Excel report.

This is a portfolio-ready POC, not a full SaaS product. It is designed to demonstrate a realistic freelance automation workflow that can be adapted for client projects.

## Business Problem

Retail and e-commerce teams often receive supplier price updates as Excel or CSV files. Manually comparing those updates against the current catalog is slow and error-prone. This tool automates the comparison so decision-makers can quickly see price increases, margin risk, missing products, new supplier items, and rows requiring manual review.

## Features

- Streamlit GUI for uploading Excel or CSV files
- SKU normalization before matching
- Duplicate, missing, and invalid row detection
- Cost difference and cost change percentage calculations
- Old and new margin percentage calculations
- Configurable thresholds for low margin, large cost increases, and long lead times
- Multi-sheet Excel report with formatting and conditional highlights
- Realistic generated sample data for demos
- Pytest coverage for the core workflow

## Project Structure

```text
excel_supplier_price_poc/
├── README.md
├── requirements.txt
├── app.py
├── data/
│   ├── sample_inputs/
│   └── sample_outputs/
├── src/
│   ├── config.py
│   ├── sample_data_generator.py
│   ├── loader.py
│   ├── cleaner.py
│   ├── matcher.py
│   ├── calculations.py
│   ├── validator.py
│   ├── report_generator.py
│   └── utils.py
└── tests/
```

## Install

```bash
python -m pip install -r requirements.txt
```

## Generate Sample Data

```bash
python -m src.sample_data_generator
```

This creates:

- `data/sample_inputs/current_catalog.xlsx`
- `data/sample_inputs/supplier_price_update.xlsx`
- `data/sample_inputs/current_catalog.csv`
- `data/sample_inputs/supplier_price_update.csv`
- `data/sample_outputs/price_comparison_report.xlsx`

## Run the GUI

```bash
python -m streamlit run app.py
```

Upload the current catalog and supplier update files, adjust thresholds if needed, then click **Generate Report**.

## Run Tests

```bash
python -m pytest
```

## Input File Formats

Current catalog columns:

```text
SKU
Product Name
Category
Current Cost
Selling Price
Stock Quantity
Supplier
```

Supplier update columns:

```text
Supplier SKU
Product Name
New Cost
Available Quantity
Lead Time Days
Supplier Status
```

## Output Report Sheets

- **Summary**: key metrics and report timestamp
- **Matched Products**: matched catalog and supplier rows with cost and margin calculations
- **Missing From Supplier**: catalog products absent from the supplier update
- **New Supplier Products**: supplier products not found in the current catalog
- **Review Required**: focused list of rows needing business attention

## Current Limitations

- Matching is exact SKU matching after normalization; there is no fuzzy product-name matching.
- The workflow is local-only and does not store historical comparisons.
- Business rules are intentionally simple and meant to be adapted per client.
- The Streamlit app does not include authentication or multi-user collaboration.

## Possible Improvements

- Add configurable column mapping for client-specific spreadsheets
- Add fuzzy matching as an optional review aid
- Compare multiple supplier files at once
- Export a PDF summary for stakeholders
- Add historical trend tracking
- Package the tool as a desktop app

This POC can be adapted to price list comparison, inventory reconciliation, supplier updates, margin reporting, sales report automation, CSV cleanup, and product catalog validation.
