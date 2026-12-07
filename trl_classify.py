"""
Builds the 'TRL classification' sheet for the database used by the dashboard.

* Cases already classified in the previous version (v3_TRL, 333 cases) keep their reviewed values.
* New cases are classified with the same decision rules (see sheet 'TRL method'):
    1 recorded numeric TRL  ->  kept (ranges / several technologies: lowest value; progressions "5 > 7": end value)
    2 'conventional / commercial' stated  -> 9
    3 operational status + implementation scale
    4 planned / modelled with a described train -> reference TRL of the least mature technology family
    5 review-level, governance, no single system -> Not applicable
* Technology families are matched in 'Treatment train' (+ collection system for drinking-water supply).

Run:  python trl_classify.py  [v46.xlsx]   ->  data/SOLUCIR_Thesis_Database_v46_TRL.xlsx
"""
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data" / "SOLUCIR_Thesis_Database_Consolidated_v46.xlsx"
OLD = HERE / "data" / "SOLUCIR_Thesis_Database_Consolidated_v3_TRL.xlsx"
OUT = HERE / "data" / "SOLUCIR_Thesis_Database_v46_TRL.xlsx"

G, N = "Engineered (grey)", "Nature-based (NBS)"
# (family, reference TRL, category, regex on lower-case text, regex on original text for abbreviations)
FAMILIES = [
    ("Conventional activated sludge / SBR", 9, G, r"activated sludge|mechanical-biological|biological treatment|sequencing batch|oxidation ditch|extended aeration|nereda|granular sludge|biological oxidation|secondary treatment|aerated stabili", r"\b(CAS|SBRs?|A2O|A/O|BNR)\b"),
    ("Biofilm reactors (MBBR, trickling filter, RBC)", 9, G, r"moving bed|trickling filter|rotating biological|biofilter|biological aerated filter", r"\b(MBBR|IFAS|RBC|BAF)\b"),
    ("MBR (aerobic)", 9, G, r"(?<!anaerobic )membrane bioreactor", r"\b(MBRs?|AeMBR)\b"),
    ("Anaerobic MBR", 6, G, r"anaerobic membrane", r"\bAnMBR\b"),
    ("Anaerobic treatment (UASB, septic tank, anaerobic filter)", 9, G, r"septic tank|anaerobic filter|anaerobic baffled|anaerobic digest|imhoff|biogas", r"\b(UASB|ABR)\b"),
    ("Low-pressure membranes (MF/UF)", 9, G, r"microfiltration|ultrafiltration|ultra-filtration", r"\b(MF|UF)\b"),
    ("High-pressure membranes (NF/RO)", 9, G, r"reverse osmosis|nanofiltration|swro|bwro|brackish (ground)?water desalination", r"\b(RO|NF|CCRO|SWRO|BWRO)\b"),
    ("Emerging membranes (FO, MD)", 5, G, r"forward osmosis|membrane distillation", r"\b(FO|MD)\b"),
    ("Granular media / sand filtration", 9, G, r"sand filt|media filt|rapid filt|cartridge filt|disc filt|cloth filt|gravel filt|slow sand|biosand|multimedia filt|dual.?media|mesh filt|screen filt|sediment filt|leaf (screen|filter)|first[- ]flush|\bfilters?\b|(?<!ultra)(?<!micro)(?<!nano)(?<!ultra-)(?<!bank )filtration", None),
    ("Adsorption / ion exchange (GAC, PAC, IX)", 9, G, r"activated carbon|ion exchange|zeolite|adsorption|biochar|carbon filt", r"\b(GAC|PAC|BAC|IX)\b"),
    ("UV disinfection", 9, G, r"ultraviolet|uv[- ]?(lamp|disinf|steril|unit|treat|reactor|system)", r"\bUV\b"),
    ("Chlorine-based disinfection", 9, G, r"chlorin|hypochlorit|chloramin|chlorine dioxide", r"\b(NaOCl|ClO2)\b"),
    ("Ozonation", 9, G, r"ozon", r"\bO3\b"),
    ("UV/H2O2 and other mature AOPs", 9, G, r"advanced oxidation|uv/h2o2|uv-aop|uv \+ h2o2", r"\bAOPs?\b"),
    ("Emerging AOPs (photocatalysis, Fenton, electro-oxidation)", 5, G, r"photocatal|fenton|electro-?oxidation|sonolysis|ultrasound|cold plasma", None),
    ("Physico-chemical (coagulation, DAF, settling)", 9, G, r"coagul|floccul|flotation|clarifi|sedimentation|settl|lamella|precipitat|actiflo|aeration and filtration|iron (and manganese )?removal|manganese removal|arsenic removal|softening|remineral", r"\bDAF\b"),
    ("Electrochemical / bioelectrochemical", 4, G, r"electrocoag|electrochem|microbial fuel|bioelectro|electrolysis", r"\bMFCs?\b"),
    ("Electrodialysis (ED/EDR)", 9, G, r"electrodialysis", r"\b(EDR|ED)\b"),
    ("Thermal / ZLD (evaporation, crystallisation)", 8, G, r"zero liquid|evaporator|brine concentrator|crystalli|multi-effect|multi-stage flash|mechanical vapou?r", r"\b(ZLD|MVC|MED|MSF)\b"),
    ("Solar / small thermal desalination", 6, G, r"solar still|solar distill|humidification|solar desalination|solar-driven desal", r"\bHDH\b"),
    ("Point-of-use / household treatment (filters, SODIS, boiling)", 9, G, r"point[- ]of[- ](use|entry)|ceramic filt|household (water )?(treatment|filter)|jug filter|sodis|solar disinfection|boil", r"\b(POU|POE|HWTS)\b"),
    ("Nutrient recovery (struvite, stripping)", 7, G, r"struvite|ammonia strip|ammonia recovery|nutrient recovery", None),
    ("Nanomaterials / novel adsorbents", 3, G, r"nanoparticle|nanocomposite|nanomaterial|graphene", r"\bMOFs?\b"),
    ("Constructed wetlands", 9, N, r"wetland|reed bed|living machine|phytoremed", r"\bCWs?\b"),
    ("Soil-aquifer treatment / MAR", 9, N, r"soil[- ]aquifer|managed aquifer|aquifer recharge|groundwater recharge|infiltration basin|bank filtration|soil passage|soil infiltration|infiltration through soil|slow rate infiltration", r"\b(SAT|MAR)\b"),
    ("Stabilisation ponds / lagoons", 9, N, r"stabili[sz]ation pond|lagoon|maturation pond|facultative pond|polishing pond|waste stabili", r"\bWSPs?\b"),
    ("Green walls / roofs / bioretention", 6, N, r"green wall|living wall|green roof|vertical garden|vertical ecosystem|bioretention|rain garden|bioswale|green fa", r"\bSUDS\b"),
    ("Algae / aquatic-plant systems", 6, N, r"microalga|algae|algal|duckweed|water hyacinth|aquatic plant|photobioreactor", r"\bHRAP\b"),
]
REF = {f[0]: f[1] for f in FAMILIES}
CAT = {f[0]: f[2] for f in FAMILIES}


def s(x):
    return "" if x is None or (isinstance(x, float) and pd.isna(x)) else str(x)


def families(train):
    t = s(train)
    if re.match(r"\s*(not reported|not applicable|none|no treatment|n/?a)\b", t, re.I) and len(t) < 40:
        return []
    low = t.lower()
    out = []
    for name, _, _, rx, rx_abbr in FAMILIES:
        if re.search(rx, low) or (rx_abbr and re.search(rx_abbr, t)):
            out.append(name)
    return out


def category(fams, train):
    if not fams:
        return "No treatment" if re.search(r"\b(no treatment|untreated|none)\b", s(train), re.I) else "Not specified"
    cats = {CAT[f] for f in fams}
    return "Combined (grey + NBS)" if len(cats) == 2 else cats.pop()


def recorded(trl):
    """numeric TRL from the 'TRL (1-9)' cell, or None"""
    t = s(trl)
    if not re.match(r"\s*\d", t):
        return None
    m = re.search(r"(\d)\s*(?:>|→|->|to)\s*(\d)", t)            # progression: end value
    if m:
        return int(m.group(2))
    nums = [int(n) for n in re.findall(r"(?<![\d.])([1-9])(?![\d.])", t.split("(")[0])]
    return min(nums) if nums else None


def rule_based(status, scale, text):
    st, sc, tx = s(status).lower(), s(scale).lower(), s(text).lower()
    if re.search(r"\blab|bench", st + " " + sc):
        return (3 if "synthetic" in tx else 4), "Lab / bench system"
    if st.startswith("operational"):
        if sc.startswith("pilot"):
            return 6, "Operational pilot (real environment)"
        return 9, "Full-scale system in routine operation"
    if "construction" in st:
        return 8, "Full-scale system under construction (design qualified)"
    if st.startswith("pilot"):
        if re.match(r"(household|building|community|neighbourhood|village|industrial)", sc):
            return 7, "Demonstration at real scale (pilot status, full-size installation)"
        if re.search(r"real|operating|on-?site|full-scale|field", tx):
            return 6, "Pilot at an operating site, real water"
        return 5, "Pilot, operating environment not specified"
    return None, ""


def classify(row):
    fams = families(row["Treatment train"])
    cat = category(fams, row["Treatment train"])
    comp = min((REF[f] for f in fams), default=None)
    stype = s(row["Study type"])
    rb, basis = rule_based(row["Operational status"], row["Implementation scale"], s(row["Case description"]) + " " + s(row["Treatment train"]))
    rec = recorded(row["TRL (1-9)"])
    raw = s(row["TRL (1-9)"]).lower()
    if rec is not None:
        src = "Extractor judgement (recorded at extraction)" if re.search(r"extractor|estimat|judg|assess", raw + " " + s(row["Notes"]).lower()) else "Recorded at extraction (source not flagged)"
        trl, basis, conf = rec, "Recorded value kept", ("High" if rb is not None and abs(rb - rec) <= 1 else "Medium")
    elif re.search(r"conventional|commercial|established|implied", raw):
        trl, src, basis, conf = 9, "Implied in study (commercial technologies)", "Study states conventional / commercial technologies", "Medium"
    elif rb is not None and not re.match(r"\s*not applicable", s(row["Operational status"]), re.I):
        trl, src, conf = rb, "Derived from operational status and scale", "Medium"
    elif comp is not None and not stype.startswith("Review"):
        trl, src, basis, conf = comp, "Derived from component maturity", "Least mature technology family in the train", "Low"
    elif stype.startswith("Review") or re.search(r"not applicable", s(row["Operational status"]) + raw, re.I):
        trl, src, basis, conf = None, "Not applicable", "Review-level / governance / no single system", "-"
    else:
        trl, src, basis, conf = None, "Not classifiable", "No technology and no stage described", "-"
    check = ""
    if trl is not None and rec is not None:
        if rb is not None and abs(rb - rec) >= 2:
            check = f"Recorded {rec} vs rule-based {rb}"
        elif comp is not None and rec > comp + 1:
            check = f"Recorded {rec} > least mature unit ({comp}) + 1"
    mclass = ("Not applicable" if trl is None else "Research (TRL 1-3)" if trl <= 3 else
              "Development (TRL 4-6)" if trl <= 6 else "Deployment (TRL 7-9)")
    return [row["Study ID"], row["Case ID"], s(row["Country"]), stype, s(row["Operational status"]), s(row["Implementation scale"]),
            s(row["TRL (1-9)"]), trl if trl is not None else "Not applicable", (f"{comp}-{max(REF[f] for f in fams)}" if fams else "-"),
            mclass, src, basis, conf, rb if rb is not None else "-", comp if comp is not None else "Not specified", cat,
            "; ".join(fams) or "Not specified", check]


HEAD = ["Study ID", "Case ID", "Country", "Study type", "Operational status", "Implementation scale", "TRL as extracted",
        "TRL (standardised)", "TRL range (components / project)", "Maturity class", "TRL source", "Basis / rule applied",
        "Confidence", "Rule-based TRL (status and scale)", "Component-based TRL (least mature unit)", "Technology category",
        "Technology families", "Consistency check"]


def main():
    lit = pd.read_excel(SRC, sheet_name="Literature dataset", header=1)
    lit = lit[lit["Case ID"].notna()]
    old = pd.read_excel(OLD, sheet_name="TRL classification", header=3)
    old = old[old["Case ID"].notna()].set_index("Case ID")
    oldlit = pd.read_excel(OLD, sheet_name="Literature dataset", header=1).set_index("Case ID")
    rows, kept = [], 0
    for _, r in lit.iterrows():
        cid = r["Case ID"]
        if cid in old.index and s(oldlit.at[cid, "Title"])[:40] == s(r["Title"])[:40]:
            rows.append([old.at[cid, h] if h != "Case ID" else cid for h in HEAD]); kept += 1
        else:
            rows.append(classify(r))
    wb = openpyxl.load_workbook(SRC)
    if "TRL classification" in wb.sheetnames:
        del wb["TRL classification"]
    ws = wb.create_sheet("TRL classification", 2)
    ws["A1"] = "TRL classification of the identified technologies and systems (one row per case)"
    ws["A2"] = (f"TRL (standardised) is the value used for analysis. {kept} cases keep the reviewed classification of v3_TRL; "
                f"{len(rows) - kept} new cases classified with the same rules by trl_classify.py (see 'TRL method').")
    ws["A1"].font = Font(name="Arial", bold=True, size=12)
    ws["A2"].font = Font(name="Arial", italic=True, size=9)
    ws.append([]); ws.append(HEAD)
    for c in ws[4]:
        c.font = Font(name="Arial", bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="12B3A6")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, r in enumerate(rows):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else v for v in r])
        if i >= kept:
            for c in ws[ws.max_row]:
                c.fill = PatternFill("solid", fgColor="EAF4EE")
    for col, w in zip("ABCDEFGHIJKLMNOPQR", [8, 10, 22, 20, 18, 22, 16, 10, 12, 18, 26, 34, 10, 10, 12, 18, 50, 28]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "C5"; ws.auto_filter.ref = f"A4:R{ws.max_row}"
    # method sheet: copy from v3 and add the new families
    wo = openpyxl.load_workbook(OLD, read_only=True)["TRL method"]
    if "TRL method" in wb.sheetnames:
        del wb["TRL method"]
    wm = wb.create_sheet("TRL method", 3)
    for r in wo.iter_rows(values_only=True):
        wm.append(list(r))
    wm.append([])
    wm.append(["6. Families added for the drinking-water and wastewater cases (v46)"])
    wm.append(["Ref. TRL", "Technology family", "Matched terms", "Category"])
    for f in FAMILIES:
        if f[0] in ("Solar / small thermal desalination", "Point-of-use / household treatment (filters, SODIS, boiling)"):
            wm.append([f[1], f[0], f[3].replace("|", ", "), f[2]])
    wm.append(["", "Physico-chemical family extended with aeration, iron/manganese/arsenic removal, softening, remineralisation; "
                   "thermal family with MED / MSF / MVC (desalination)."])
    wm.column_dimensions["A"].width = 10; wm.column_dimensions["B"].width = 50; wm.column_dimensions["C"].width = 70
    wb.save(OUT)
    df = pd.DataFrame(rows, columns=HEAD)
    print(OUT.name, len(df), "kept", kept)
    print(df.iloc[kept:]["TRL source"].value_counts().to_string())
    print(df.iloc[kept:]["Technology category"].value_counts().to_string())
    print(df.iloc[kept:]["Maturity class"].value_counts().to_string())


if __name__ == "__main__":
    main()
