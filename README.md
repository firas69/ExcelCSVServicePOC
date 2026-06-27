# SupplierIQ

Purchasing teams receive supplier price lists whose codes, names and pack sizes can differ from their own catalog. SupplierIQ compares one CSV or Excel catalog with one supplier update, suggests products to review, and exports the cost and gross-margin impact of approved matches to Excel.

Independent demo built from scratch with synthetic data. Contains no employer code or data.

![SupplierIQ blocks a 2 TB Samsung 990 PRO offered under the catalog’s 1 TB product code. The review panel explains that the capacities differ.](docs/media/02-blocked-match.png)

**Why the block matters.** The catalog lists a 1 TB drive under `SSD-1TB`. The supplier reuses that code for a 2 TB drive priced at $139. The capacity rule blocks the pair. A second quote, `DS-1000`, offers the same model in 1000 GB for $90. Once the reviewer approves that quote, unit cost rises from $78 to $90. At a $120 selling price, gross margin falls from 35% to 25%.

## How it works

1. Upload two files and confirm their column mappings, currency, tax basis and price unit. Unique equal codes in a declared shared namespace can match automatically if the rules permit it.
2. For unresolved rows, wording similarity and an optional local multilingual model independently retrieve candidates. The rules check known conflicts such as capacity or pack quantity. The app displays up to three eligible suggestions.
3. A reviewer inspects the source descriptions and gives a reason to accept or reject a suggestion. Only approved pairs with comparable prices receive financial metrics. The workbook also lists unresolved rows and decision history.

## What the evaluation established

On a controlled synthetic held-out set, the correct supplier appeared among the first three suggestions for **29 of 35** eligible cross-code pairs with hybrid matching and **21 of 35** with wording alone. Hybrid gained eight hits and lost zero. Both methods displayed 108 suggestions. Eight labeled negatives appeared among the hybrid suggestions. The splits share synthetic generation patterns and only some candidate pairs have labels. **Real-world accuracy and overall precision are unmeasured.** [Results and limitations](docs/M06_EVALUATION_AND_RELEASE.md) · [Saved results](docs/evidence/M06/held-out.json)

The benchmark reproduces at Git tag **eval-baseline** (`222ef62`). Its fingerprint includes the app and configuration source. Use a separate checkout of that tag for scoring with the saved freeze. [Reproduction commands](docs/M06_EVALUATION_AND_RELEASE.md#reproduce-at-eval-baseline)

## Quickstart

From the repository root, use CPython 3.13.7. The core demo runs without model weights or credentials. The core test suite passed on Windows and Ubuntu 24.04. The Selenium upload-to-download walkthrough was verified on Windows.

**Windows PowerShell**

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

**Linux**

~~~bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
~~~

Open the local URL. Upload [catalog.csv](examples/demo/catalog.csv) and [supplier.csv](examples/demo/supplier.csv). Check both mappings, declare shared product codes, and confirm USD, each, tax-exclusive. Run reconciliation, inspect the blocked row, then accept the 1000 GB quote with a reason. Under **Results and export**, generate and download the workbook. [Upload](docs/media/01-upload.png) · [Suggested match](docs/media/03-cross-code-match.png) · [Acceptance](docs/media/04-acceptance.png) · [Export](docs/media/05-exported-result.png)

To enable hybrid suggestions, use the virtual environment’s Python for the following commands, then restart Streamlit. The first model fetch needs network access. Subsequent inference runs locally.

~~~sh
python -m pip install -r requirements-ai.txt
python -m scripts.model_trial fetch .venv/model-e8f8c21
~~~

Run the core suite with the environment’s `python -m pytest -q`. To recreate the five PNGs, install Chrome and run `python -m pip install selenium`, then `python -m scripts.demo_screenshots`. Selenium starts a local app, performs the review, downloads the workbook and verifies the accepted row. Selenium Manager may need network access to obtain a compatible driver.

## Limits

Sessions are temporary and handle one supplier at a time. Import is limited to 2,000 rows per file and candidate retrieval to 500 eligible rows per side. Attribute extraction can miss conflicts in translated descriptions. A similarity score ranks suggestions. It does not estimate the probability of a match. Pricing assumes the declared currency, tax basis and unit are comparable.

## Code map

| Start here | Purpose |
| --- | --- |
| [app.py](app.py) | Upload, review, undo and export |
| [loader](src/loader.py) and [column mapper](src/column_mapper.py) | Read bounded inputs and preserve source values |
| [Candidate retrieval](src/candidate_retrieval.py) and [attribute rules](src/attributes.py) | Rank suggestions and identify conflicts |
| [Reconciliation](src/reconciliation.py) | Enforce review decisions and bind the approved rows to pricing settings |
| [Calculations](src/calculations.py) and [workbook writer](src/report_generator.py) | Calculate gross margins and write the four-sheet report |

[Architecture](docs/ARCHITECTURE.md) · [Data contracts](docs/DATA_CONTRACTS.md) · [AI design and score](docs/AI_SYSTEM.md) · [Interactive letter-tray example](docs/DEMONSTRATION.md) · [Testing](docs/TESTING_AND_EVALUATION.md) · [MIT License](LICENSE)
