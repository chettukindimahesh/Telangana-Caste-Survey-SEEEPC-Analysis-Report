"""Clean the extracted tables and build analysis-ready datasets.

Input : data/processed/castes_raw.csv
Output: data/processed/telangana_caste_clean.csv   (state + district rows, canonical caste names, social group)
        data/processed/district_summary.csv        (one row per district)
        data/processed/state_castes_ranked.csv     (state-level castes ranked by population)

Run from the project root:  python src/build_dataset.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"

df = pd.read_csv(P / "castes_raw.csv")
df["bc_group"] = df["bc_group"].fillna("")
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())

# Canonical caste name = the state-table name. District rows are matched BY NAME: serial numbers are
# not aligned between the state table and every district table. Exact match first, then unique prefix.
state_names = {}
for r in df[df.level == "state"].itertuples():
    state_names.setdefault(r.category, {})[norm(r.caste)] = r.caste


def canon_name(cat, name):
    n, m = norm(name), state_names.get(cat, {})
    if n in m:
        return m[n]
    cands = [v for k, v in m.items() if k.startswith(n) or n.startswith(k)]
    return cands[0] if len(cands) == 1 else name


df["caste_name"] = [canon_name(r.category, r.caste) if r.level == "district" else r.caste for r in df.itertuples()]
df["caste_name"] = df["caste_name"].str.replace(r"\s+", " ", regex=True).str.strip()


def social_group(r):
    """Groups follow the report's own categories (SC, ST, BC, OC); BC is split into BC-E vs BC A-D."""
    if r.category in ("SC", "ST"):
        return r.category
    if r.category == "BC":
        return "BC-E" if r.bc_group == "BC-E" else "BC (A-D)"
    return "OC - Muslims (other than BC-E)" if r.caste_name.lower().startswith("muslims (other than bc-e") else "OC (other)"


df["social_group"] = df.apply(social_group, axis=1)
clean = df[["level", "district", "category", "bc_group", "social_group", "serial", "caste_name", "households", "population"]]
clean.to_csv(P / "telangana_caste_clean.csv", index=False)

dist, state = clean[clean.level == "district"], clean[clean.level == "state"].copy()
GROUPS = ["SC", "ST", "BC (A-D)", "BC-E", "OC (other)", "OC - Muslims (other than BC-E)"]
rows = []
for d, g in dist.groupby("district"):
    tot, hh = g.population.sum(), g.households.sum()
    rec = {"district": d, "households": hh, "population": tot, "avg_household_size": round(tot / hh, 2)}
    for sg in GROUPS:
        rec["pct_" + sg] = round(100 * g[g.social_group == sg].population.sum() / tot, 2)
    # concentration is measured over named castes only (excludes OC 'Others' and 'No Caste')
    named = g[~((g.category == "OC") & (g.serial.isin([0, 999])))]
    shares = named.population / named.population.sum()
    top = named.assign(share=shares).sort_values("share", ascending=False)
    hhi = float((shares ** 2).sum())
    rec.update(
        largest_caste=top.iloc[0].caste_name,
        largest_caste_pct_of_named=round(100 * top.iloc[0].share, 2),
        top3_pct_of_named=round(100 * top.share.head(3).sum(), 2),
        hhi_concentration=round(hhi, 4),
        effective_no_of_castes=round(1 / hhi, 1),
        pct_no_caste=round(100 * g[(g.category == "OC") & (g.serial == 999)].population.sum() / tot, 2),
    )
    rows.append(rec)
pd.DataFrame(rows).sort_values("population", ascending=False).to_csv(P / "district_summary.csv", index=False)

state["pct_of_state"] = (100 * state.population / state.population.sum()).round(2)
state.sort_values("population", ascending=False).to_csv(P / "state_castes_ranked.csv", index=False)
print("clean rows:", len(clean), "| districts:", dist.district.nunique(), "| state population:", int(state.population.sum()))
