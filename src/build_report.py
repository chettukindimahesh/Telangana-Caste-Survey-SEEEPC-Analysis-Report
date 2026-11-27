"""Build the formal PDF report from the notebook's exported results.

Every number in the report is read from data/processed/ (written by notebooks/analysis.ipynb),
so the report always matches the analysis.

Run from the project root:  python src/build_report.py
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
A_DIR, CH = ROOT / "data/processed/analysis", ROOT / "charts"
OUT = ROOT / "report/Telangana_Caste_Survey_Analysis_Report.pdf"
OUT.parent.mkdir(exist_ok=True)

AUTHOR = "Chettukindi Mahesh"
TITLE = "Social Composition of Telangana"
SUBTITLE = "A District-Level Analysis of the SEEEPC Survey, Volume IV (Caste-wise Population Tables)"
DATE = "November 2026"

# ------------------------------------------------------------------ data
K = json.load(open(A_DIR / "key_stats.json"))
clean = pd.read_csv(ROOT / "data/processed/telangana_caste_clean.csv")
dsum = pd.read_csv(ROOT / "data/processed/district_summary.csv").set_index("district")
score = pd.read_csv(A_DIR / "district_scorecard.csv").set_index("district")
geo = pd.read_csv(A_DIR / "caste_geography.csv")
reg = pd.read_csv(A_DIR / "region_composition.csv")
arch = pd.read_csv(A_DIR / "archetype_top_castes.csv")
outl = pd.read_csv(A_DIR / "district_outliers.csv")
rob = pd.read_csv(A_DIR / "clustering_robustness.csv")
cov = pd.read_csv(A_DIR / "district_coverage_sets.csv").set_index("district")
div = pd.read_csv(A_DIR / "district_diversity_metrics.csv").set_index("district")
state = clean[clean.level == "state"]
named = state[~((state.category == "OC") & (state.serial.isin([0, 999])))]
top_named = named.sort_values("population", ascending=False)
TOT = K["state_population"]
G = K["group_shares_pct"]
GROUPS = ["SC", "ST", "BC (A-D)", "BC-E", "OC (other)", "OC - Muslims (other than BC-E)"]
short = lambda s: __import__("re").split(r"[,(\[/]", s)[0].strip()
fmt = lambda x: f"{int(round(x)):,}"
pc = lambda x, d=1: f"{x:.{d}f}%"
sc_ = dsum.reset_index()
st_rng = lambda col: (dsum[col].idxmin(), dsum[col].min(), dsum[col].idxmax(), dsum[col].max())

# ------------------------------------------------------------------ styles
NAVY, GREY, LIGHT = colors.HexColor("#1F3A5F"), colors.HexColor("#5A5A5A"), colors.HexColor("#F2F5F9")
S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=26, leading=31, textColor=NAVY, alignment=TA_LEFT),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=13, leading=18, textColor=GREY, alignment=TA_LEFT),
    "H1": ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=NAVY, spaceBefore=14, spaceAfter=6),
    "H2": ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=9, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.6, leading=13.6, alignment=TA_JUSTIFY, spaceAfter=5),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=9.6, leading=13.4, leftIndent=14, bulletIndent=2, spaceAfter=3, alignment=TA_LEFT),
    "cap": ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8.2, leading=10.5, textColor=GREY, alignment=TA_CENTER, spaceAfter=8),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=7.8, leading=9.6),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=7.8, leading=9.6, textColor=colors.white),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8, leading=10.5, textColor=GREY),
    "box": ParagraphStyle("box", fontName="Helvetica", fontSize=9.4, leading=13, alignment=TA_LEFT),
    "toc1": ParagraphStyle("toc1", fontName="Helvetica-Bold", fontSize=10, leading=15, leftIndent=0),
    "toc2": ParagraphStyle("toc2", fontName="Helvetica", fontSize=9, leading=13, leftIndent=14),
}
P_ = lambda t, s="body": Paragraph(t, S[s])
H1 = lambda t: Paragraph(esc_t := escape(t), S["H1"])
H2 = lambda t: Paragraph(escape(t), S["H2"])
B = lambda t: Paragraph(t, S["bullet"], bulletText="•")


def table(rows, widths, header=True, align_right_from=None, zebra=True):
    data = []
    for i, r in enumerate(rows):
        data.append([Paragraph(escape(str(c)) if not str(c).startswith("<") else str(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C9D1DC")),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(st))
    return t


FIG = [0]


def fig(name, caption, width=16.2 * cm):
    FIG[0] += 1
    w, h = PILImage.open(CH / name).size
    img = Image(str(CH / name), width=width, height=width * h / w)
    return KeepTogether([img, Paragraph(f"Figure {FIG[0]}. {escape(caption)}", S["cap"])])


def callout(text):
    t = Table([[Paragraph(text, S["box"])]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), 0.6, NAVY),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


# ------------------------------------------------------------------ doc
def cover_page(c, d):
    c.saveState(); c.setFillColor(NAVY); c.rect(0, A4[1] - 1.4 * cm, A4[0], 1.4 * cm, stroke=0, fill=1); c.restoreState()


def body_page(c, d):
    c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(GREY)
    c.drawString(2 * cm, A4[1] - 1.3 * cm, f"{TITLE}: SEEEPC Survey, Volume IV")
    c.drawRightString(A4[0] - 2 * cm, A4[1] - 1.3 * cm, "Non-partisan descriptive analysis")
    c.setStrokeColor(colors.HexColor("#C9D1DC")); c.line(2 * cm, A4[1] - 1.45 * cm, A4[0] - 2 * cm, A4[1] - 1.45 * cm)
    c.line(2 * cm, 1.5 * cm, A4[0] - 2 * cm, 1.5 * cm)
    c.drawString(2 * cm, 1.0 * cm, f"{AUTHOR}  |  {DATE}"); c.drawRightString(A4[0] - 2 * cm, 1.0 * cm, f"Page {d.page}")
    c.restoreState()


class Doc(BaseDocTemplate):
    def __init__(self, fn, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.2 * cm, bottomMargin=2 * cm,
                         title=f"{TITLE}: {SUBTITLE}", author=AUTHOR, **kw)
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=cover_page), PageTemplate(id="body", frames=[fr], onPage=body_page)])

    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name in ("H1", "H2"):
            self.notify("TOCEntry", (0 if fl.style.name == "H1" else 1, fl.getPlainText(), self.page))


# ------------------------------------------------------------------ numbers used in the text
bc_all = G["BC (A-D)"] + G["BC-E"]
sc_st = G["SC"] + G["ST"]
oc_all = G["OC (other)"] + G["OC - Muslims (other than BC-E)"]
t3 = top_named.head(3)
sd, sv, xd, xv = st_rng("pct_ST")
cr_sc = K["combined_range_SC+ST"]; cr_bc = K["combined_range_BC (A-D and E)"]
effmin, effmax = div.effective_castes.idxmin(), div.effective_castes.idxmax()
med_cov = cov.groups_for_50pct.median()
arch_d = {r.archetype: r for r in arch.itertuples()}
cls = K["concentration_classes"]
cov_c = cov.join(div.concentration_class)
cmed = cov_c.groupby("concentration_class").groups_for_50pct.median()
nc_top, nc_bot = K["no_caste_district_top"], K["no_caste_district_bottom"]
hh_r = K["hh_district_range"]
rob3 = rob[rob.k == 3].iloc[0]
bd = K["boundary_districts"]
neg, pos = K["corr_most_negative"], K["corr_most_positive"]
cneg, cpos = K["coloc_most_negative"][0], K["coloc_most_positive"][-1]
conc, disp = K["geo_most_concentrated"], K["geo_most_dispersed"]
maxlq = K["geo_max_lq"]

story = []
# ------------------------------------------------------------------ cover
story += [Spacer(1, 3.2 * cm), P_("NON-PARTISAN ANALYTICAL REPORT", "small"), Spacer(1, 6), Paragraph(TITLE, S["title"]), Spacer(1, 8),
          Paragraph(escape(SUBTITLE), S["subtitle"]), Spacer(1, 1.2 * cm)]
facts = [[Paragraph(f"<b>{fmt(TOT / 1e6 * 1e6 / 1e6)}M</b><br/>people covered", S["box"]), Paragraph(f"<b>{K['n_districts']}</b><br/>districts + state", S["box"]),
          Paragraph(f"<b>{K['castes_total']}</b><br/>caste groups", S["box"]), Paragraph(f"<b>{fmt(K['n_records'])}</b><br/>records extracted", S["box"])]]
facts[0][0] = Paragraph(f"<b>{TOT / 1e6:.2f}M</b><br/>people covered", S["box"])
ft = Table(facts, colWidths=[4.25 * cm] * 4)
ft.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), 0.6, NAVY), ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.white),
                        ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
story += [ft, Spacer(1, 1.2 * cm),
          P_("This report analyses the caste-wise population tables published in Volume IV of the Government of Telangana's <i>Socio, Economic, Educational, "
             "Employment, Political and Caste (SEEEPC) Survey</i>. It is descriptive and <b>non-partisan</b>: it is written to be shared on identical terms "
             "with any political party, research organisation, civil-society group or government body."),
          Spacer(1, 1.6 * cm), P_(f"<b>Prepared by:</b> {AUTHOR}"), P_(f"<b>Date:</b> {DATE}"), P_("<b>Version:</b> 1.0"),
          P_("<b>Code, data and notebook:</b> github.com/chettukindimahesh/telangana-caste-survey-analysis"),
          NextPageTemplate("body"), PageBreak()]

# ------------------------------------------------------------------ contents
toc = TableOfContents(); toc.levelStyles = [S["toc1"], S["toc2"]]
story += [Paragraph("Contents", S["H1"]), toc, PageBreak()]

# ------------------------------------------------------------------ 1 executive summary
story += [H1("1. Executive summary"),
          P_(f"The survey tables give the population of every recorded caste group for the state and for each of its {K['n_districts']} districts. "
             "This report turns those tables into a validated dataset and examines them from several angles: state composition, the geography of each group, "
             "district-by-district composition, how concentrated or diverse each district is, and how districts group into a small number of types."),
          H2("Key findings")]
bul = [
    f"<b>Coverage and data quality.</b> {TOT:,} people in about {K['state_households'] / 1e6:.1f} million households across {K['n_districts']} districts and "
    f"{K['castes_total']} caste groups. The extraction reproduces the report's category totals exactly, and {K['castes_exact_match']} of {K['castes_total']} caste groups reconcile exactly between the state table and the sum of the districts.",
    f"<b>State composition.</b> BC (A-D and E) together are {pc(bc_all)} of the population, SC and ST together {pc(sc_st)}, and OC (including 'no caste' and 'others') {pc(oc_all)}.",
    f"<b>A few large groups, a long tail.</b> The largest group is {short(t3.iloc[0].caste_name)} ({pc(100 * t3.iloc[0].population / TOT)}), followed by {short(t3.iloc[1].caste_name)} and {short(t3.iloc[2].caste_name)}. "
    f"Just {K['castes_for_50pct_state']} groups make up half the state, while {K['castes_lt_0_1pct']} of {K['n_named_castes']} named groups are each below 0.1% (Gini {K['gini_state_caste_sizes']}).",
    f"<b>Districts differ sharply.</b> ST share ranges from {pc(sv)} ({sd}) to {pc(xv)} ({xd}). SC+ST ranges from {pc(cr_sc[1])} ({cr_sc[0]}) to {pc(cr_sc[3])} ({cr_sc[2]}); "
    f"BC from {pc(cr_bc[1])} ({cr_bc[0]}) to {pc(cr_bc[3])} ({cr_bc[2]}).",
    f"<b>Some groups are highly localised, others spread out.</b> More than half of the {conc[0][0]} population lives in a single district, whereas {disp[-1][0]} and {disp[-2][0]} need {disp[-1][1]} and {disp[-2][1]} districts respectively to account for half of their population.",
    f"<b>Diversity varies widely and is not simply a function of size.</b> The effective number of castes ranges from {div.effective_castes.min():.1f} ({effmin}) to {div.effective_castes.max():.1f} ({effmax}); the rank correlation with district population is only {K['pop_vs_effective_castes_spearman']}. "
    f"In {cov.groups_for_50pct.idxmin()}, {cov.groups_for_50pct.min()} groups cover half the district; in {cov.groups_for_50pct.idxmax()} it takes {cov.groups_for_50pct.max()} (median across districts: {med_cov:.0f}).",
    f"<b>Three stable district types.</b> Districts group into BC (A-D)-heavy ({arch_d['BC (A-D)-heavy'].districts} districts), BC-E-heavy ({arch_d['BC-E-heavy'].districts}) and ST-heavy ({arch_d['ST-heavy'].districts}) archetypes. "
    f"The k-means and hierarchical (Ward) methods give identical three-way groupings (adjusted Rand index {rob3.ARI_vs_ward:.1f}); {len(bd)} districts sit near a boundary and are better read individually.",
    f"<b>Group shares move together in patterned ways.</b> The ST and BC (A-D) shares are strongly negatively related across districts (correlation {neg[2]}), while BC-E and OC-Muslims shares tend to be high in the same districts (correlation {pos[2]}).",
    f"<b>'No caste' recorded.</b> {K['no_caste_state_pct']}% of the state, but {nc_top[0][1]:.1f}% in {nc_top[0][0]}, against under 1% in most districts.",
]
story += [B(t) for t in bul]
story += [Spacer(1, 6), callout("<b>What this report is, and is not.</b> It shows <i>who lives where</i> according to the published survey tables. "
                                "It contains <b>no voting information</b> and cannot predict or explain how anyone votes. Population composition is one input among many "
                                "for planning, research or service delivery. Section 9 sets out the limitations and responsible-use guidance."), PageBreak()]

# ------------------------------------------------------------------ 2 scope and data
story += [H1("2. Purpose, scope and data"), H2("2.1 Source and coverage"),
          P_("<b>Source.</b> Government of Telangana, <i>Socio, Economic, Educational, Employment, Political and Caste (SEEEPC) Survey (Comprehensive Door to Door Household Survey)</i>, "
             "Volume IV: Caste-wise Population Data Tables. The volume contains a state abstract followed by one table set per district, each listing households and population for every caste group within the categories SC, ST, BC (sub-groups A to E) and OC."),
          P_(f"<b>Coverage.</b> The dataset built for this report has {K['n_records']:,} records: {K['castes_total']} caste-group rows at state level and {K['n_records'] - K['castes_total']:,} district-level rows across {K['n_districts']} districts. "
             "Each record carries households, population and the report's own percentages.")]
story += [H2("2.2 Data preparation and validation"),
          P_("The tables were published as a PDF. A parser written in Python extracted every row, handling caste names that wrap over several lines, page breaks, BC sub-group labels and a few rows whose "
             "serial numbers differ between the state table and the district tables. District rows are therefore matched to state-level castes <b>by name</b>, not by serial number."),
          P_("Two independent checks confirm the extraction is complete:")]
vt = [["Check", "Result"],
      ["Grand total population vs the report's State Abstract", f"{TOT:,} - exact match"],
      ["SC, ST, BC and OC category totals vs the State Abstract", "All four match exactly"],
      ["Each caste group: state figure vs sum of its 33 district figures", f"{K['castes_exact_match']} of {K['castes_total']} match exactly"],
      ["Only exception", f"One state-level row ('Orphans and destitute children', {K['unreconciled_state_only_population']:,} people) has no district-level row"]]
story += [table(vt, [9.2 * cm, 7.8 * cm]), Spacer(1, 6)]
story += [H2("2.3 Definitions used in this report")]
dt = [["Term", "Meaning"],
      ["Social groups", "SC, ST, BC (A-D), BC-E, OC (other) and OC - Muslims (other than BC-E), following the report's own categories. 'OC (other)' also contains the 'Others' and 'No Caste' rows."],
      ["Named castes", "All caste rows except 'Others' and 'No Caste'. Used for concentration and diversity measures."],
      ["Effective number of castes", "1 divided by the sum of squared population shares (HHI). A low value means a few groups dominate; a high value means population is spread across many."],
      ["Coverage set", "The smallest set of caste groups that together make up at least half of a district, taken from largest to smallest."],
      ["Location quotient (LQ)", "A group's share of a district divided by its share of the state. 1 = average presence; 1.5 or more = clearly above average."],
      ["Archetype", "A cluster of districts with similar social-group composition (k-means on the six group shares)."],
      ["Erstwhile districts", "The ten pre-2016 districts. Each current district is assigned to its predominant erstwhile district (an analyst's grouping; see Annexure C)."]]
story += [table(dt, [4.0 * cm, 13.0 * cm]), PageBreak()]

# ------------------------------------------------------------------ 3 state profile
gp = clean[clean.level == "state"].groupby("social_group")[["population", "households"]].sum().reindex(GROUPS)
story += [H1("3. State profile"), H2("3.1 Composition by social group"),
          P_(f"BC (A-D) is the largest category at {pc(G['BC (A-D)'])}, followed by SC ({pc(G['SC'])}), OC (other) ({pc(G['OC (other)'])}), ST ({pc(G['ST'])}), BC-E ({pc(G['BC-E'])}) and OC - Muslims (other than BC-E) ({pc(G['OC - Muslims (other than BC-E)'])}). "
             f"Combining the report's broad categories gives BC (A-D and E) {pc(bc_all)}, SC+ST {pc(sc_st)} and all OC {pc(oc_all)}.")]
gt = [["Social group", "Population", "% of state", "Avg household size"]] + [[g, f"{int(gp.loc[g, 'population']):,}", pc(G[g], 2), f"{gp.loc[g, 'population'] / gp.loc[g, 'households']:.2f}"] for g in GROUPS]
story += [table(gt, [6.2 * cm, 3.6 * cm, 3.2 * cm, 4.0 * cm]), Spacer(1, 6), fig("01_state_social_groups.png", "Population by social group, share of state.", 13.5 * cm)]

story += [H2("3.2 The largest caste groups")]
t10 = top_named.head(10)
tt = [["Rank", "Caste group", "Social group", "Population", "% of state"]] + [[i + 1, r.caste_name[:58], r.social_group, f"{r.population:,}", pc(100 * r.population / TOT, 2)] for i, r in enumerate(t10.itertuples())]
story += [P_(f"The ten largest groups together account for {pc(K['top10_share_pct'])} of the state and the twenty largest for {pc(K['top20_share_pct'])}."),
          table(tt, [1.2 * cm, 7.4 * cm, 3.4 * cm, 2.7 * cm, 2.3 * cm]), Spacer(1, 6), fig("02_top10_castes.png", "The ten largest caste groups by population share.", 13.5 * cm)]

story += [H2("3.3 How unequal are group sizes?"),
          P_(f"Group sizes are highly unequal. The Gini coefficient across the {K['n_named_castes']} named groups is {K['gini_state_caste_sizes']}. The largest single group is {pc(K['top1_share_pct'])} of the state, the top five {pc(K['top5_share_pct'])}, "
             f"the top ten {pc(K['top10_share_pct'])} and the top fifty {pc(K['top50_share_pct'])}. Only {K['castes_ge_1pct']} groups are at least 1% of the population, while {K['castes_lt_0_1pct']} are each below 0.1%. "
             f"Statewide, half of the population belongs to just {K['castes_for_50pct_state']} groups: " + ", ".join(f"{a} ({pc(b)})" for a, b in K["state_coverage_set"]) + "."),
          fig("08_caste_size_distribution.png", "Lorenz curve and cumulative population share of caste groups.")]

story += [H2("3.4 Household size"),
          P_(f"The state average is {K['avg_hh_state']} persons per household. Among social groups it ranges from {min(K['avg_hh_by_group'].values()):.2f} to {max(K['avg_hh_by_group'].values()):.2f}. "
             f"Across districts it ranges from {hh_r[1]:.2f} ({hh_r[0]}) to {hh_r[3]:.2f} ({hh_r[2]}). Household size matters for any planning done at household level, because the same number of households represents different numbers of people."),
          fig("09_household_size.png", "Average household size by social group, and smallest and largest among castes with 100,000 or more people."), PageBreak()]

# ------------------------------------------------------------------ 4 geography
story += [H1("4. Geography of caste groups"), H2("4.1 How concentrated is each group?"),
          P_("For the 20 largest groups, the table shows how many districts are needed to account for half of the group's population (fewer districts means more geographic concentration), the district with the largest share, and the highest location quotient. "
             f"Groups differ markedly: more than half of {conc[0][0]} is in a single district, while {disp[-1][0]} needs {disp[-1][1]} districts and {disp[-2][0]} needs {disp[-2][1]}.")]
gtb = [["Caste group", "Social group", "State pop.", "Districts for half", "Largest district (% of group)", "Max LQ (district)"]] + \
      [[r.caste, r.social_group, f"{r.state_population:,}", r.districts_holding_half, f"{r.largest_district} ({r.largest_district_share_of_caste_pct:.1f}%)", f"{r.max_lq:.1f} ({r.max_lq_district})"] for r in geo.itertuples()]
story += [table(gtb, [3.0 * cm, 2.5 * cm, 2.1 * cm, 1.8 * cm, 4.2 * cm, 3.4 * cm]), Spacer(1, 6),
          fig("10_caste_geographic_concentration.png", "Number of districts holding half of each large group's population.", 13.5 * cm)]
story += [H2("4.2 Where is each group over- or under-represented?"),
          P_(f"The location-quotient heatmap compares each district with the state average for the 15 largest groups. The strongest local concentrations are " +
             "; ".join(f"{a} in {c} (LQ {b:.1f})" for a, b, c in maxlq[:4]) + ". "
             "Values near 1 indicate that a group's presence in a district is close to its statewide share."),
          fig("11_location_quotient_heatmap.png", "Location quotient of the 15 largest caste groups, by district (red above average, blue below).", 16.4 * cm)]
story += [H2("4.3 Which groups are found in the same districts?"),
          P_(f"Correlating district shares of the 12 largest groups shows which tend to be strong in the same districts. The strongest positive pair is {cpos[0]} and {cpos[1]} (correlation {cpos[2]}); "
             f"the strongest negative pair is {cneg[0]} and {cneg[1]} ({cneg[2]}), meaning districts where one is more prominent tend to have a smaller share of the other. "
             "These are patterns of where groups live, not statements about relationships between communities."),
          fig("16_caste_colocation.png", "Co-location of the 12 largest caste groups: correlation of district shares.", 13.5 * cm), PageBreak()]

# ------------------------------------------------------------------ 5 districts
story += [H1("5. District analysis"), H2("5.1 Composition by district"),
          P_(f"Districts differ widely in how the six social groups are balanced. {xd} has the highest ST share ({pc(xv)}); {sd} the lowest ({pc(sv)}). "
             f"{st_rng('pct_BC-E')[2]} has the highest BC-E share ({pc(st_rng('pct_BC-E')[3])}) and {st_rng('pct_BC-E')[0]} the lowest ({pc(st_rng('pct_BC-E')[1])})."),
          fig("03_district_composition.png", "Social-group composition of each district (largest district at top).", 14.2 * cm)]
story += [H2("5.2 Combined categories"),
          P_(f"Combining groups shows a clear trade-off between the broad categories. SC+ST ranges from {pc(cr_sc[1])} ({cr_sc[0]}) to {pc(cr_sc[3])} ({cr_sc[2]}) of a district, BC (A-D and E) from {pc(cr_bc[1])} ({cr_bc[0]}) to {pc(cr_bc[3])} ({cr_bc[2]}), "
             f"and OC from {pc(K['combined_range_OC (all, incl. no-caste/other)'][1])} to {pc(K['combined_range_OC (all, incl. no-caste/other)'][3])}."),
          fig("12_combined_categories.png", "SC+ST share against BC share; bubble size is district population and colour is OC share.", 14.2 * cm)]
story += [H2("5.3 Which group shares move together?"),
          P_(f"Across the {K['n_districts']} districts, the ST and BC (A-D) shares are strongly negatively correlated ({neg[2]}): districts with more ST population have a smaller BC (A-D) share. "
             f"The BC-E and OC-Muslims shares are strongly positively correlated ({pos[2]}), that is, they tend to be higher in the same districts. "
             "Correlations describe district-level patterns only."),
          fig("13_group_correlations.png", "Correlation between social-group shares across districts.", 12.5 * cm)]
ot = [["District", "Group", "Share of district", "z-score"]] + [[r.district, r.group, pc(r.value_pct), f"{r.z:+.2f}"] for r in outl.head(10).itertuples()]
story += [H2("5.4 Statistical outliers"),
          P_("A district is flagged when a group's share is at least two standard deviations from the average district. The ten largest deviations are below; the full list is in the data files."),
          table(ot, [5.2 * cm, 6.3 * cm, 3.2 * cm, 2.3 * cm]), Spacer(1, 6)]
story += [H2("5.5 Regional view: erstwhile districts"),
          P_("Rolling the 33 districts up to the ten erstwhile districts gives a coarser regional picture (assignment of districts to regions is described in Annexure C)."),
          fig("14_region_composition.png", "Social-group composition of the ten erstwhile districts.", 14.5 * cm)]
rt = [["Region", "Dists", "Pop. (M)", "SC", "ST", "BC (A-D)", "BC-E", "OC (oth.)", "OC-Musl.", "Three largest groups"]]
for _, r in reg.iterrows():
    tops = "; ".join(f"{a} {b:.1f}%" for a, b in K["region_top_castes"][r["region"]])
    rt.append([r["region"], int(r["districts"]), f"{r['population'] / 1e6:.2f}", f"{r['SC']:.1f}", f"{r['ST']:.1f}", f"{r['BC (A-D)']:.1f}",
               f"{r['BC-E']:.1f}", f"{r['OC (other)']:.1f}", f"{r['OC - Muslims (other than BC-E)']:.1f}", tops])
story += [table(rt, [2.2 * cm, 0.9 * cm, 1.3 * cm, 1.0 * cm, 1.0 * cm, 1.4 * cm, 1.1 * cm, 1.4 * cm, 1.4 * cm, 5.3 * cm]), Spacer(1, 8)]
story += [H2("5.6 'No caste' recorded"),
          P_(f"'No Caste' was recorded for {K['no_caste_state_pct']}% of the state. It is heavily concentrated in the capital region: " + ", ".join(f"{a} {b:.1f}%" for a, b in nc_top) +
             "; the lowest shares are " + ", ".join(f"{a} {b:.2f}%" for a, b in nc_bot) + ". Because 'No Caste' is a response category rather than a caste, it is excluded from concentration and diversity measures."), PageBreak()]

# ------------------------------------------------------------------ 6 concentration & diversity
story += [H1("6. Concentration and diversity"), H2("6.1 Several measures, one picture"),
          P_("A single index can mislead, so concentration is measured several ways: the effective number of castes, Simpson diversity, Shannon evenness, the Gini coefficient within a district, and the share of the top 1, 3 and 5 groups. "
             f"They broadly agree on which districts are concentrated: the weakest pairwise rank correlation between the measures is {K['diversity_rank_corr_min']}. "
             f"The effective number of castes ranges from {div.effective_castes.min():.1f} ({effmin}) to {div.effective_castes.max():.1f} ({effmax}). "
             f"District size is only weakly related to diversity (Spearman correlation {K['pop_vs_effective_castes_spearman']}), so large districts are not necessarily more diverse."),
          fig("15_diversity_metrics.png", "Agreement between diversity measures, and population size against diversity.", 16.4 * cm)]
c1, c2 = K["top1_class_cutoffs"]
story += [H2("6.2 Concentration classes"),
          P_(f"Districts are split into three equal-sized classes by the share of the largest group within the district: Diffuse (below {c1}%), Moderate ({c1}% to {c2}%) and Concentrated (above {c2}%).")]
ct = [["Class", "Median groups to cover half", "Districts"],
      ["Concentrated", f"{cmed['Concentrated']:.0f}", ", ".join(cls["Concentrated"])],
      ["Moderate", f"{cmed['Moderate']:.0f}", ", ".join(cls["Moderate"])],
      ["Diffuse", f"{cmed['Diffuse']:.0f}", ", ".join(cls["Diffuse"])]]
story += [table(ct, [2.6 * cm, 3.6 * cm, 10.8 * cm]), Spacer(1, 6)]
story += [H2("6.3 Coverage sets"),
          P_(f"The number of caste groups needed to cover half of a district ranges from {cov.groups_for_50pct.min()} ({cov.groups_for_50pct.idxmin()}) to {cov.groups_for_50pct.max()} ({cov.groups_for_50pct.idxmax()}); the median is {med_cov:.0f}. "
             "Annexure B lists the exact groups for every district."),
          fig("07_audience_reach.png", "Caste groups needed to cover 50% and 75% of each district.", 13.0 * cm), PageBreak()]

# ------------------------------------------------------------------ 7 archetypes
sm = score.groupby("archetype")[["pct_SC", "pct_ST", "pct_BC (A-D)", "pct_BC-E", "pct_OC (other)", "pct_OC - Muslims (other than BC-E)"]].mean()
story += [H1("7. District archetypes"), P_("Clustering the districts on their six social-group shares (k-means, number of clusters chosen by silhouette score) gives three archetypes. Mean shares and the largest groups for each are shown below.")]
at = [["Archetype", "Districts", "% of state pop.", "SC", "ST", "BC (A-D)", "BC-E", "OC (all)"]]
for r in arch.itertuples():
    m = sm.loc[r.archetype]
    at.append([r.archetype, r.districts, pc(r.pct_of_state), f"{m.pct_SC:.1f}", f"{m.pct_ST:.1f}", f"{m['pct_BC (A-D)']:.1f}", f"{m['pct_BC-E']:.1f}", f"{m['pct_OC (other)'] + m['pct_OC - Muslims (other than BC-E)']:.1f}"])
story += [table(at, [3.6 * cm, 1.7 * cm, 2.6 * cm, 1.5 * cm, 1.5 * cm, 2.0 * cm, 1.7 * cm, 2.4 * cm]), Spacer(1, 4)]
for r in arch.itertuples():
    mem = ", ".join(sorted(score[score.archetype == r.archetype].index))
    story.append(B(f"<b>{escape(r.archetype)}</b> ({r.districts} districts): {escape(mem)}. Largest groups: {escape(r.top5_groups)}."))
story += [Spacer(1, 4), fig("06_district_archetypes.png", "Districts plotted by ST share and BC-E share, coloured by archetype.", 13.5 * cm)]
story += [H2("7.1 Robustness of the archetypes"),
          P_("A grouping is only useful if it is stable, so it was tested in three ways: (1) repeating k-means from 50 random starts and measuring agreement with the reference solution (adjusted Rand index, 1 means identical); "
             "(2) comparing with a different method (hierarchical Ward clustering); and (3) checking which districts lie near a cluster boundary (lowest silhouette).")]
rt2 = [["Clusters (k)", "Silhouette", "Mean ARI, 50 restarts", "Min ARI, 50 restarts", "ARI vs Ward"]] + [[r.k, f"{r.silhouette:.3f}", f"{r.mean_ARI_50_restarts:.2f}", f"{r.min_ARI_50_restarts:.2f}", f"{r.ARI_vs_ward:.2f}"] for r in rob.itertuples()]
story += [table(rt2, [2.6 * cm, 2.8 * cm, 4.0 * cm, 4.0 * cm, 3.6 * cm]), Spacer(1, 5),
          P_(f"Three clusters have the best silhouette score ({rob3.silhouette:.3f}), and the k-means and Ward solutions are identical at k = 3 (ARI {rob3.ARI_vs_ward:.2f}). Single random restarts agree with the reference grouping on average (mean ARI {rob3.mean_ARI_50_restarts:.2f}), "
             "which is why the reference solution uses 20 restarts. Districts nearest a boundary are " + ", ".join(f"{a} ({b:+.2f})" for a, b in bd) +
             ": these sit between the BC (A-D)-heavy and BC-E-heavy types and are best read through their individual profiles in Annexure A."),
          fig("17_district_dendrogram.png", "Hierarchical (Ward) clustering of districts by social-group composition.", 12.5 * cm), PageBreak()]

# ------------------------------------------------------------------ 8 planning considerations
story += [H1("8. Planning considerations (party-neutral)"),
          P_("The observations below follow directly from the numbers in this report. They apply equally to any organisation that needs to plan outreach, research, communication or service delivery across Telangana's districts, "
             "and they are not recommendations for or against any party, candidate or community.")]
pt = [["If a district is...", "The data shows...", "Planning implication (descriptive)"],
      ["Concentrated (largest group above " + f"{c2}% of named castes)", f"Half of the district is covered by about {cmed['Concentrated']:.0f} caste groups.", "A small number of communities make up much of the population, so community-specific engagement reaches a large share with few groups."],
      ["Diffuse (largest group below " + f"{c1}%)", f"About {cmed['Diffuse']:.0f} groups are needed to cover half.", "No group dominates; issue- or programme-based communication across many communities is more practical than group-by-group approaches."],
      ["ST-heavy archetype", f"ST is about {sm.loc['ST-heavy', 'pct_ST']:.0f}% on average and SC+ST over {sm.loc['ST-heavy', 'pct_ST'] + sm.loc['ST-heavy', 'pct_SC']:.0f}%.", "Reserved-category populations form a majority or near-majority; Annexure A gives each district's mix."],
      ["BC-E-heavy archetype", "Includes the capital region and several peri-urban and southern districts with higher OC and 'no caste' shares.", "More mixed composition; the local profile matters more than the archetype label."],
      ["BC (A-D)-heavy archetype", f"BC (A-D) averages about {sm.loc['BC (A-D)-heavy', 'pct_BC (A-D)']:.0f}% of the district.", "Large BC (A-D) base, with SC the second-largest category; check the largest individual groups per district in Annexure B."],
      ["Near an archetype boundary", ", ".join(a for a, _ in bd) + ".", "Use the district's own profile rather than its archetype."]]
story += [table(pt, [4.2 * cm, 5.6 * cm, 7.2 * cm]), Spacer(1, 8),
          H2("Cross-cutting points"),
          B("<b>District versus constituency.</b> Elections and many programmes operate at constituency or local-body level, which is finer than the district tables published here. Constituency-level composition would have to be estimated."),
          B("<b>Composition is not behaviour.</b> The survey has no information on preferences, turnout or voting. Any use of these figures for electoral planning should be combined with other evidence (candidates, local issues, turnout history, alliances, welfare delivery) and should not be read as predicting outcomes."),
          B("<b>Boundaries may change.</b> Press reports indicate that constituency boundaries may be redrawn by delimitation before the next assembly election; the current position should be checked before building constituency-level work on these figures."),
          Spacer(1, 4), H2("Extending the analysis"),
          P_("To connect the survey to electoral outcomes, it can be joined with official data: the Election Commission of India's constituency-wise results and statistical reports, and the Chief Electoral Officer, Telangana's constituency-to-district list and electoral-roll summaries. "
             "Further volumes of the SEEEPC survey (education, employment, economic indicators) would allow the same district-by-group analysis on those dimensions."), PageBreak()]

# ------------------------------------------------------------------ 9 limitations
story += [H1("9. Limitations and responsible use"), H2("9.1 Limitations")]
for t in [
    "<b>Published tables, not microdata.</b> Figures are taken as printed in Volume IV; they were not checked against household-level survey data. The extraction itself was validated against the report's own totals (Section 2.2).",
    "<b>Administrative categories.</b> SC, ST, BC (A-E) and OC are the report's categories, defined by state policy. They are not a complete picture of social identity, and some communities are grouped under one heading.",
    "<b>District level only.</b> Constituency, mandal and village-level patterns can differ from the district average.",
    "<b>Concentration measures depend on how finely castes are listed.</b> Some entries combine several names; others are single names. The measures describe the tables as published.",
    "<b>Regional grouping is an analyst's assumption.</b> Each district was assigned to its predominant erstwhile district; the mapping is provided so that it can be reviewed and changed.",
    "<b>Descriptive only.</b> Nothing here explains why shares differ between districts or predicts any outcome.",
]:
    story.append(B(t))
story += [H2("9.2 Responsible use"),
          P_("Caste data is sensitive. These figures are aggregate and public, and should be used accordingly:")]
for t in ["Use them for planning, research and service delivery at the group and area level, never to identify, profile or target individual people or households.",
          "Do not present population share as voting intention. State clearly that the survey contains no voting information.",
          "Present the data and its limitations together, and cite the original government source.",
          "Where the findings are shared with several parties or institutions, share the same material on the same terms."]:
    story.append(B(t))
story.append(PageBreak())

# ------------------------------------------------------------------ annexures
story += [H1("Annexure A: District scorecard"),
          P_("One row per district, sorted by population. Shares are percentages of the district population. 'OC' combines OC (other) and OC - Muslims (other than BC-E). 'Eff.' is the effective number of castes; 'Groups' is the number of caste groups needed to cover half the district.", "small"), Spacer(1, 4)]
ah = ["District", "Region", "Pop. (000)", "Archetype", "SC", "ST", "BC(A-D)", "BC-E", "OC", "Eff.", "Groups"]
ar = [ah]
for d, r in score.sort_values("population", ascending=False).iterrows():
    ar.append([d, r.erstwhile_district, f"{r.population / 1000:,.0f}", r.archetype, f"{r.pct_SC:.1f}", f"{r.pct_ST:.1f}", f"{r['pct_BC (A-D)']:.1f}", f"{r['pct_BC-E']:.1f}",
               f"{r['pct_OC (other)'] + r['pct_OC - Muslims (other than BC-E)']:.1f}", f"{r.effective_castes:.1f}", int(r.groups_for_50pct)])
story += [table(ar, [2.9 * cm, 2.1 * cm, 1.4 * cm, 2.3 * cm, 1.0 * cm, 1.0 * cm, 1.3 * cm, 1.0 * cm, 1.0 * cm, 1.0 * cm, 1.2 * cm]), PageBreak()]

story += [H1("Annexure B: Coverage sets by district"), P_("The smallest set of named caste groups making up at least half of each district, with each group's share of the district population.", "small"), Spacer(1, 4)]
br = [["District", "Groups", "Coverage", "Caste groups in the set (share of district)"]]
for d, r in cov.sort_values("groups_for_50pct").iterrows():
    br.append([d, int(r.groups_for_50pct), pc(r.coverage_pct), r.groups])
story += [table(br, [3.2 * cm, 1.3 * cm, 1.6 * cm, 10.9 * cm]), PageBreak()]

story += [H1("Annexure C: Methods notes and data dictionary"), H2("Regional grouping (erstwhile districts)")]
mp = pd.read_csv(ROOT / "data/reference/erstwhile_district_mapping.csv")
mr = [["Erstwhile district", "Current districts assigned"]] + [[k, ", ".join(v.district)] for k, v in mp.groupby("erstwhile_district")]
story += [table(mr, [3.6 * cm, 13.4 * cm]), Spacer(1, 4),
          P_("The assignment follows the predominant parent district for districts formed from more than one erstwhile district and is indicative. GHMC is shown as Hyderabad.", "small"),
          H2("Main dataset: telangana_caste_clean.csv")]
dd = [["Column", "Description"], ["level", "'state' or 'district'"], ["district", "District name, or 'TELANGANA (State)'"], ["category", "SC, ST, BC or OC, as in the report"],
      ["bc_group", "BC sub-group A to E (BC rows only)"], ["social_group", "SC, ST, BC (A-D), BC-E, OC (other) or OC - Muslims (other than BC-E)"],
      ["serial", "Serial number in the source table (not aligned between state and district tables)"], ["caste_name", "Caste group name (state-table spelling)"],
      ["households, population", "Counts as published"]]
story += [table(dd, [4.0 * cm, 13.0 * cm]), Spacer(1, 6), H2("Methods")]
for t in ["<b>Extraction.</b> A Python parser reads the PDF text, splits it into pages, tracks the district and category on each page, and rebuilds each row, including names that wrap over several lines.",
          "<b>Validation.</b> State category totals are compared with the State Abstract, and every caste's state figure with the sum of its districts.",
          "<b>Clustering.</b> k-means on the six social-group shares for k = 3 to 6 with 20 restarts; k chosen by silhouette score; stability tested with 50 single restarts and a Ward hierarchical comparison.",
          "<b>Location quotient and coverage sets.</b> As defined in Section 2.3; coverage sets are exact minima because groups are taken in descending order of size."]:
    story.append(B(t))
story += [Spacer(1, 6), H2("Reproducibility"),
          P_("All code, the cleaned dataset, the analysis notebook and this report's build script are in the project repository: github.com/chettukindimahesh/telangana-caste-survey-analysis. "
             "Running <i>src/extract_tables.py</i>, <i>src/build_dataset.py</i>, the notebook and then <i>src/build_report.py</i> regenerates every table, chart and number in this document."),
          H2("Source"), P_("Government of Telangana, Socio, Economic, Educational, Employment, Political and Caste (SEEEPC) Survey (Comprehensive Door to Door Household Survey), Volume IV: Caste-wise Population Data Tables.")]

Doc(str(OUT)).multiBuild(story)
print("wrote", OUT)
