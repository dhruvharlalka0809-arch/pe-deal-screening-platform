# PE Deal Screening & Target Prioritization Platform

A Streamlit platform for private equity target screening, sector prioritization, leverage-capacity review, entry valuation discipline, diligence flags, and investment committee memo generation.

## Live Demo

[Open the Streamlit app](https://pe-deal-screening-platform.streamlit.app/)

## What It Does

- Scores acquisition targets on a 0-100 deal quality scale
- Ranks targets as High priority, Watchlist, or Pass
- Combines operating quality, sector attractiveness, entry valuation, leverage capacity, management quality, synergy potential, and diligence risk
- Estimates enterprise value, debt capacity, and equity check for screening purposes
- Flags diligence issues such as high entry multiple, limited leverage capacity, customer concentration, weak cash conversion, and integration risk
- Summarizes average target quality by sector
- Generates an IC-style target memo
- Supports CSV upload for custom target universes

## Why This Project Matters

This is the PE-focused capstone project. It demonstrates investment screening, commercial judgment, capital structure awareness, diligence risk framing, and executive memo writing in one workflow.

## Tech Stack

- Python
- Streamlit
- Pandas
- Standard-library tests with `unittest`

## Run Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Validate

```bash
python scripts/validate.py
```

## Portfolio Talking Points

- Built a PE target prioritization platform combining operating quality, valuation discipline, leverage capacity, sector attractiveness, and diligence risk
- Added enterprise value, debt capacity, and estimated equity check outputs for capital structure screening
- Created diligence flags and priority logic for High priority, Watchlist, and Pass decisions
- Converted target-screening outputs into an investment committee memo with top targets, pipeline summary, sector flow, and common diligence flags

## Author

Dhruv Harlalka

MBA Finance, Middlesex University Dubai
