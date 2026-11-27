# Telangana SEEEPC Survey: Caste-wise Population Analysis

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/chettukindimahesh/telangana-caste-survey-analysis/blob/main/notebooks/analysis.ipynb)

**Contents of this repo:** (1) the **dataset** in `data/processed/`, (2) the **analysis notebook** in `notebooks/analysis.ipynb` (runs in Google Colab), and (3) the **formal report** in [`report/Telangana_Caste_Survey_Analysis_Report.pdf`](report/Telangana_Caste_Survey_Analysis_Report.pdf) (26 pages, party-neutral).

A data-extraction and descriptive-analysis project built on **Volume IV (Caste-wise Population Data Tables)** of the Government of Telangana's *Socio, Economic, Educational, Employment, Political and Caste (SEEEPC) Survey*.

The published report is a 400+ page PDF of tables. This project turns it into a clean, validated dataset and analyses how population composition varies across the state's 33 districts.

> **Scope:** descriptive analysis only. It reports what the published tables show and does not draw conclusions about voting behaviour, parties or policy.

## What this project does

1. **Extracts** caste-wise households and population from the PDF text into a tidy dataset (8,093 rows: state + 33 districts) using a custom Python parser that handles wrapped caste names, page breaks and BC sub-groups.
2. **Validates** the extraction against the report's own totals.
3. **Analyses** social-group composition, the largest caste groups, district-level variation, and how concentrated or diverse each district is.
4. **Builds party-neutral planning views**: district archetypes, audience-reach tables and district profiles that a campaign, research or governance team could use.

## Validation

| Check | Result |
|---|---|
| State total population vs the report's abstract | **35,550,759, exact match** |
| SC, ST, BC, OC category totals vs abstract | **All four match exactly** |
| State figure vs sum of 33 districts, per caste | **244 of 245 castes match exactly** |

The one exception is a state-only row (*Orphans and destitute children*, 1,828 people) that has no district-level row in the report.

## Key findings

- **State composition:** BC (A-D) 47.3%, SC 17.4%, OC (other) 14.0%, ST 10.4%, BC-E 9.1%, OC Muslims (other than BC-E) 1.8%.
- **Largest caste group:** Madiga (10.3% of population); the ten largest groups together make up 58.8%.
- **Districts vary widely:** ST share ranges from 1.3% (Karimnagar) to 40.4% (Bhadradri Kothagudem); BC-E share from 2.0% (Jayashanker Bhupalapally) to 19.1% (GHMC).
- **Concentration:** the effective number of castes (1 / HHI) ranges from 7.0 (Mahabubabad) to 25.1 (Medchal Malkajgiri), median 15.3.
- GHMC alone holds about 17.3% of the state's surveyed population.

![State composition](charts/01_state_social_groups.png)
![District composition](charts/03_district_composition.png)

More charts are in [`charts/`](charts) and the full walkthrough is in [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

## Planning views (party-neutral)

- **District archetypes:** k-means clustering on each district's social-group shares (k chosen by silhouette score) groups the 33 districts into three archetypes: **BC (A-D)-heavy** (16 districts), **BC-E-heavy** (12) and **ST-heavy** (5: Adilabad, Bhadradri Kothagudem, Kumarambheem Asifabad, Mahabubabad, Mulugu).
- **Audience reach:** the number of caste groups needed to cover 50% and 75% of each district. In Mahabubabad 3 groups cover half the district; in GHMC it takes 13.
- **District profiles:** [`data/processed/district_profiles.csv`](data/processed/district_profiles.csv) holds one row per district with archetype, composition, concentration and the five largest groups.

![District archetypes](charts/06_district_archetypes.png)
![Audience reach](charts/07_audience_reach.png)

### What this does and does not show

This is a **demographic** analysis. It shows who lives where. It contains **no voting information**, so it cannot predict or explain how anyone votes, and it should not be read as a "vote bank" map. Elections are contested at constituency level, which is finer than the district tables published here.

To connect it to electoral outcomes, it would need to be joined with official data, such as the Election Commission of India's constituency-wise results and the Chief Electoral Officer, Telangana's constituency-to-district list. Constituency-level composition would then have to be estimated, and constituency boundaries may change if delimitation is carried out before the next assembly election. Composition would remain one input among many (candidates, local issues, turnout, alliances, welfare delivery).

## Project structure

```
data/raw/SEEEPC_Volume-04.txt        text export of the source PDF
data/processed/                      castes_raw.csv, telangana_caste_clean.csv,
                                     district_summary.csv, state_castes_ranked.csv,
                                     district_profiles.csv
src/extract_tables.py                PDF text -> raw tidy table
src/build_dataset.py                 cleaning, canonical names, district metrics
src/build_report.py                  builds the PDF report from the notebook's exported results
data/processed/analysis/             tables exported by the notebook (scorecard, coverage sets, outliers, ...)
data/reference/                      erstwhile-district mapping (analyst's assumption)
report/                              formal PDF report
notebooks/analysis.ipynb             validation + analysis + charts
charts/                              exported figures
```

## How to run

**In Google Colab (no setup):** click the *Open in Colab* badge above, then *Runtime > Run all*. The first cell clones this repo to load the data.

**Locally:**

```bash
pip install -r requirements.txt
python src/extract_tables.py
python src/build_dataset.py
# run the notebook once (it writes data/processed/analysis/), then:
python src/build_report.py
jupyter notebook notebooks/analysis.ipynb
```

## Extended analysis (notebook sections 8-15)

Caste-group geography (concentration, location quotients), group co-location, combined categories, correlations, outliers, erstwhile-district regional view, diversity metrics (HHI, Simpson, Shannon, Gini), concentration classes, coverage sets, and clustering robustness (50 restarts, Ward comparison, boundary districts).

## Method notes

- **Serial numbers are not aligned** between the state table and every district table (districts list only the castes present), so district rows are matched to state castes **by name**, not by serial number.
- **Concentration metric:** effective number of castes = 1 / HHI over named castes (OC "Others" and "No Caste" excluded).
- **Social groups** follow the report's categories (SC, ST, BC, OC); BC is split into BC-E and BC (A-D).

## Limitations

- Figures are taken as published; they were not checked against household-level survey data.
- Categories are administrative (as defined in the report), not a complete picture of social identity.
- Concentration depends on how finely castes are listed in the tables.
- The analysis describes *what* the data shows, not *why* shares differ.

## Tech stack

Python, Pandas, NumPy, Matplotlib, Seaborn, scikit-learn (k-means), Jupyter
