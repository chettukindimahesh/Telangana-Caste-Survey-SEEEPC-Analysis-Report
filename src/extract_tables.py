"""Extract caste-wise household and population tables from SEEEPC Survey Volume IV.

Input : text export of the PDF  (data/raw/SEEEPC_Volume-04.txt)
Output: data/processed/castes_raw.csv  (one row per caste per area)

Run from the project root:  python src/extract_tables.py
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/raw/SEEEPC_Volume-04.txt"
OUT = ROOT / "data/processed/castes_raw.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

NUM = r"[\d,]+"
# a record ends with: [BC-A..E] households %households population %population
END = re.compile(r"^(.*?)\s*(BC-[A-E])?\s*(" + NUM + r")\s+(\d+\.\d+|\d+)\s+(" + NUM + r")\s+(\d+\.\d+|\d+)$")
TOT4 = re.compile(r"^(" + NUM + r")\s+(\d+\.\d+|\d+)\s+(" + NUM + r")\s+(\d+\.\d+|\d+)$")
START = re.compile(r"^(\d{1,3})(?:\s+(.*))?$")
HEADERISH = re.compile(
    r"^(Total\b|#|%|Category\b|SOCIAL\b|STATE\b|DISTRICT\b|Social\b|Household|(SC|ST|BC|OC)\b|Muslim Minority|Count\b|Population\b|Grand\b)"
)
DIST = re.compile(r"^(\d{1,2})\. ([A-Z][A-Za-z .]+)$")

L = [l.strip() for l in SRC.read_text(encoding="utf-8").split("\n")]


def toint(s):
    return int(s.replace(",", ""))


def next_nonblank(i):
    j = i + 1
    while j < len(L) and L[j] == "":
        j += 1
    return j


# 1) split the text into pages: a lone integer followed by header text is a page number
breaks = []
for i, l in enumerate(L):
    if re.fullmatch(r"\d{1,3}", l):
        j = next_nonblank(i)
        if j < len(L) and HEADERISH.match(L[j]) and not START.match(L[j]):
            breaks.append(i)
pages, prev = [], -1
for b in breaks:
    pages.append((prev + 1, b))
    prev = b
pages.append((prev + 1, len(L)))

# 2) walk the pages, tracking area (state / district) and social category
rows, seen = [], {}
district, level, started = "TELANGANA (State)", "state", False
for a, b in pages:
    chunk = L[a:b]  # page-number line excluded
    text = "\n".join(chunk)
    if not started:  # skip table of contents and the category-level abstract
        if "# Caste" not in text:
            continue
        started = True
    if "DISTRICT ABSTRACT" in text:
        for l in chunk:
            m = DIST.match(l)
            if m:
                district, level = m.group(2).strip(), "district"
    m = re.search(r"Total\s+(SC|ST|BC|OC)\b", text) or re.search(r"Category\s*\n\s*(SC|ST|BC|OC)\b", text)
    cat = m.group(1) if m else None
    buf = None
    for l in chunk:
        if l == "":
            continue
        if buf is None:
            if TOT4.match(l):  # category total line, not a caste row
                continue
            ms = START.match(l)
            if not ms or DIST.match(l):
                continue
            serial, rest = int(ms.group(1)), ms.group(2) or ""
            key = (level, district, cat)
            if (rest == "" or re.match(r"^[A-Za-z(]", rest)) and serial not in seen.setdefault(key, set()):
                seen[key].add(serial)
                buf = {"serial": serial, "text": rest, "n": 0}
            else:
                continue
        else:
            buf["text"] = (buf["text"] + " " + l).strip()
            buf["n"] += 1
        me = END.match(buf["text"])
        if me:
            rows.append([level, district, cat, me.group(2) or "", buf["serial"], me.group(1).strip(),
                         toint(me.group(3)), me.group(4), toint(me.group(5)), me.group(6)])
            buf = None
        elif buf["n"] > 16:  # names can wrap over many lines
            buf = None

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["level", "district", "category", "bc_group", "serial", "caste",
                "households", "pct_households", "population", "pct_population"])
    w.writerows(rows)
print(f"pages={len(pages)} rows={len(rows)} -> {OUT}")
