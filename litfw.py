"""SOLUCIR first-level framework applied to the literature cases (same steps as the IPL app, framework.py).
Each literature case is coded into the items of each step from the coded columns of data_prep and from the
extraction fields of the database (which mirror the questionnaire questions)."""
import re

import pandas as pd

LIT_FW = [
    {"key": "fw_1a", "num": "1a", "group": "input", "label": "Input – wastewater and rainwater",
     "items": ["Urban wastewater", "Greywater", "Blackwater", "Industrial wastewater", "Rainwater / stormwater"],
     "fields": "Type of water treated (Q.12)"},
    {"key": "fw_1b", "num": "1b", "group": "input", "label": "Input – drinking water sources",
     "items": ["Drinking water (household)", "Groundwater / springs", "Surface water", "Seawater / brackish"],
     "fields": "Type of water treated (Q.12)"},
    {"key": "fw_2a", "num": "2a", "group": "treatment", "label": "Water treatments",
     "items": ["Pre-treatment", "Advanced biological / NBS", "Filtration", "Disinfection"],
     "fields": "Treatment train, technology families (Q.15)"},
    {"key": "fw_2b", "num": "2b", "group": "treatment", "label": "Devices",
     "items": ["Mechanical", "IoT", "High-efficiency appliances"],
     "fields": "Collection and storage, digital monitoring, description (Q.14, Q.28b)"},
    {"key": "fw_2c", "num": "2c", "group": "treatment", "label": "Biomass – solid management",
     "items": ["Pre-treatment", "Bio-harvesting", "Dewatering / drying", "Settling", "Filter backwashing"],
     "fields": "Sludge and waste streams, treatment train (Q.33)"},
    {"key": "fw_2d", "num": "2d", "group": "treatment", "label": "Sludge treatments",
     "items": ["Pre-treatment", "Aerobic digestion", "Anaerobic digestion"],
     "fields": "Sludge and waste streams, treatment train (Q.33, Q.37)"},
    {"key": "fw_3", "num": "3", "group": "digital", "label": "Digitalisation",
     "items": ["Operation", "Monitoring", "Management"], "fields": "Digital monitoring and control (Q.28b, Q.30)"},
    {"key": "fw_4a", "num": "4a", "group": "output", "label": "Water output",
     "items": ["Agricultural reuse", "Industrial reuse", "Potable reuse", "Urban / recreational uses", "Flushing",
               "Discharge / environment", "Sewage", "Saved water"],
     "fields": "Use of recovered resources, applications (Q.35b, Q.36)"},
    {"key": "fw_4c", "num": "4c", "group": "output", "label": "Solid output",
     "items": ["Bio-fertilizer / compost", "Biofuel", "Sewage"], "fields": "Recovered resources, sludge (Q.33, Q.34)"},
    {"key": "fw_4d", "num": "4d", "group": "output", "label": "Sludge output",
     "items": ["Landfill / incineration", "P recovery", "Fertilizer / compost", "Energy / biogas"],
     "fields": "Sludge and waste streams, energy recovered (Q.37, Q.77)"},
]
BOX = {b["key"]: b for b in LIT_FW}
SRC = {"Municipal wastewater": ("fw_1a", "Urban wastewater"), "Greywater": ("fw_1a", "Greywater"),
       "Blackwater / source-separated": ("fw_1a", "Blackwater"), "Industrial wastewater": ("fw_1a", "Industrial wastewater"),
       "Rainwater / stormwater": ("fw_1a", "Rainwater / stormwater"), "Groundwater / springs": ("fw_1b", "Groundwater / springs"),
       "Surface water": ("fw_1b", "Surface water"), "Seawater / brackish": ("fw_1b", "Seawater / brackish")}
FAM = {"Pre-treatment": r"physico-chemical|coagulation|settling|screen",
       "Advanced biological / NBS": r"activated sludge|sbr|mbr|anaerobic|biofilm|wetland|pond|lagoon|soil-aquifer|bioelectro",
       "Filtration": r"membrane|filtration|electrodialysis|nf/ro|mf/uf|fo, md",
       "Disinfection": r"uv|chlorine|ozonation|aop"}
NEG = r"not reported|not applicable|not known|no sludge|none\b|n/a"
RX = {
    "fw_2b": {"Mechanical": r"vacuum toilet|urine[- ]divert|separation toilet|composting toilet|pump(ing)? station|"
                            r"dry toilet|macerat",
              "IoT": r"\biot\b|sensor|smart meter|telemetr|scada|remote monitor|online monitor|data logger",
              "High-efficiency appliances": r"water[- ]saving (device|fixture|appliance)|low[- ]flush|dual[- ]flush|"
                                            r"efficient (fixture|appliance|device|shower|tap)|aerator|vacuum toilet"},
    "fw_2c": {"Pre-treatment": r"screen|grit|first[- ]flush",
              "Bio-harvesting": r"alga|microalga|duckweed|biomass harvest",
              "Dewatering / drying": r"dewater|drying bed|sludge drying|reed bed|centrifug|filter press",
              "Settling": r"settl|sediment|septic tank|imhoff|clarifier|sludge accumul",
              "Filter backwashing": r"backwash"},
    "fw_2d": {"Pre-treatment": r"thicken",
              "Aerobic digestion": r"compost|aerobic digest|aerobic stabili",
              "Anaerobic digestion": r"anaerobic digest|digester|biogas|uasb|anaerobic co-digest"},
    "fw_4c": {"Bio-fertilizer / compost": r"compost|fertili|struvite|nutrient recover|soil amend|urine",
              "Biofuel": r"biogas|biofuel|biomethane|energy recover",
              "Sewage": r"(to|into) (the )?sewer"},
    "fw_4d": {"Landfill / incineration": r"landfill|incinerat",
              "P recovery": r"phosph(orus|ate) recover|struvite|p[- ]recovery",
              "Fertilizer / compost": r"sludge[^.]{0,60}(agricultur|compost|land application|fertili)|"
                                      r"(compost|land application)[^.]{0,40}sludge",
              "Energy / biogas": r"biogas|digester gas|methane recover"},
}


def _t(*vals):
    return " ".join(str(v) for v in vals if isinstance(v, str)).lower()


def add_columns(data, xlsx):
    raw = pd.read_excel(xlsx, sheet_name="Literature dataset", header=1)
    raw = raw.rename(columns=lambda c: str(c).strip())
    keep = ["Case ID", "Collection and storage systems", "Resource recovery systems", "Recovered resources",
            "Sludge and waste streams", "Energy recovered"]
    raw = raw[[c for c in keep if c in raw]].drop_duplicates("Case ID").set_index("Case ID")
    rows = {k: [] for k in BOX}
    for _, r in data.iterrows():
        x = raw.loc[r["case_id"]] if r["case_id"] in raw.index else pd.Series(dtype=object)
        out = {k: [] for k in BOX}
        for s in r.get("source_detail") or []:
            if s in SRC:
                k, v = SRC[s]
                out[k].append(v)
        fam = " ".join(r.get("families") or []).lower() + " " + _t(r.get("treatment_train"))
        out["fw_2a"] = [i for i, rx in FAM.items() if re.search(rx, fam)]
        if r.get("treatment") == "Nature-based solutions" and "Advanced biological / NBS" not in out["fw_2a"]:
            out["fw_2a"].append("Advanced biological / NBS")
        txt_dev = _t(x.get("Collection and storage systems"), r.get("digital_raw"), r.get("description"), r.get("treatment_train"))
        sl = _t(x.get("Sludge and waste streams"))
        sl = "" if re.match(NEG, sl.strip()) else sl
        txt_sl = sl + " " + _t(r.get("treatment_train"))
        txt_rec = _t(x.get("Recovered resources"), x.get("Resource recovery systems"), x.get("Energy recovered")) + " " + sl
        for k, txt in (("fw_2b", txt_dev), ("fw_2c", txt_sl), ("fw_2d", txt_sl), ("fw_4c", txt_rec), ("fw_4d", sl + " " + txt_rec)):
            out[k] = [i for i, rx in RX[k].items() if re.search(rx, txt)]
        out["fw_3"] = list(r.get("digital") or [])
        app = set(r.get("application") or [])
        use = _t(r.get("use_raw"), r.get("standard_raw"))
        a = []
        if "Agricultural uses" in app: a.append("Agricultural reuse")
        if "Industrial uses" in app: a.append("Industrial reuse")
        if "Potable uses" in app: a.append("Potable reuse")
        if app & {"Urban uses", "Recreational uses"}: a.append("Urban / recreational uses")
        if re.search(r"toilet|wc\b|flush", use + " " + _t(r.get("description"))): a.append("Flushing")
        if "Environmental uses" in app or re.search(r"discharg|groundwater recharge|aquifer recharge", use): a.append("Discharge / environment")
        if re.search(r"\bsewer", use + " " + sl): a.append("Sewage")
        if r.get("system_type") and "Rainwater harvesting" in (r.get("system_type") or []) or re.search(r"water sav", use):
            a.append("Saved water")
        out["fw_4a"] = [i for i in BOX["fw_4a"]["items"] if i in a]
        for k in BOX:
            rows[k].append(out[k])
    for k in BOX:
        data[k] = rows[k]
    return data
