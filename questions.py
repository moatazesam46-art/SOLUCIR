"""Typical questions about the dataset. Each answer is computed live on the current selection."""
import numpy as np
import pandas as pd

import figures as F
from data_prep import SCHEME


def _pct(a, b):
    return f"{(a / b * 100):.0f}%" if b else "-"


def _top(c, n=3):
    c = c[~c.index.isin(F.EMPTY_LABELS)].head(n)
    return ", ".join(f"**{k}** ({v})" for k, v in c.items()) or "none"


def q_overview(d, par):
    n, s = len(d), d["study_id"].nunique()
    yrs = d["year"].dropna()
    ctry = d[d["iso"].map(len) > 0].explode("iso")["iso"].nunique()
    txt = (f"The selection holds **{n} cases from {s} studies** ({int(yrs.min()) if len(yrs) else '-'}–"
           f"{int(yrs.max()) if len(yrs) else '-'}), located in **{ctry} countries**.\n\n"
           f"- Configuration: {_top(F.counts(d, 'config'))}\n"
           f"- Main water sources: {_top(F.counts(d, 'source'))}\n"
           f"- Treatment barriers: {_top(F.counts(d, 'treatment'))}\n"
           f"- Main applications: {_top(F.counts(d, 'application'))}\n"
           f"- Study types: {_top(d.drop_duplicates('study_id')['study_type'].value_counts())}")
    return txt, F.fig_sankey(d, ("config", "source", "treatment", "application"), hide_empty=True, height=460)


def q_technologies(d, par):
    c = F.counts(d, "families", drop_empty=True)
    txt = (f"Most frequent technology families in the treatment trains: {_top(c, 5)}. "
           f"A case usually combines several families (median "
           f"{int(d['families'].map(lambda f: 0 if f == ['Not specified'] else len(f)).median())} per case); "
           f"{int((d['families'].map(lambda f: f == ['Not specified'])).sum())} cases do not describe the train.")
    return txt, F.hbar(c.head(15), "Cases using each technology family (top 15)", color=F.STAGE_COLOR["treatment"], total=len(d))


def q_trl(d, par):
    out = []
    for cfg in ["Centralised", "Decentralised"]:
        t = d.loc[d["config"] == cfg, "trl"].dropna()
        if len(t):
            out.append(f"- **{cfg}**: median TRL {t.median():.0f}, mean {t.mean():.1f}, "
                       f"{_pct((t >= 7).sum(), len(t))} at TRL 7–9 (n={len(t)})")
    low = d[d["trl"] <= 4]
    txt = ("TRL of the systems by configuration:\n\n" + "\n".join(out) +
           f"\n\nLow-maturity cases (TRL ≤ 4): {len(low)} — mainly {_top(F.counts(low, 'families'), 3) if len(low) else 'none'}. "
           "Note: most TRL values are extractor judgements or rule-derived (see the TRL method sheet).")
    return txt, F.fig_trl_by(d, "config")


def q_geography(d, par):
    e = d[d["iso"].map(len) > 0]
    glob = (d["iso"].map(len) == 0).sum()
    txt = (f"{len(e)} cases are linked to a country; {glob} are multi-country or global reviews. "
           f"Regions: {_top(d['region'].value_counts(), 4)}.")
    return txt, F.fig_countries(d)


def q_source_app(d, par):
    t = F.cross(d, "source", "application")
    t = t.loc[[i for i in t.index if i not in F.EMPTY_LABELS], [c for c in t.columns if c not in F.EMPTY_LABELS]]
    lines = []
    for src in t.index:
        r = t.loc[src].sort_values(ascending=False)
        lines.append(f"- **{src}** → " + ", ".join(f"{k} ({v})" for k, v in r.head(3).items() if v))
    return "Most common applications per water source:\n\n" + "\n".join(lines), F.fig_heatmap(d, "source", "application", "row")


def q_evidence(d, par):
    shares = {lab: d[col].mean() * 100 for lab, col in F.EVIDENCE_DIMS}
    s = pd.Series(shares).sort_values()
    txt = ("Share of cases that report each assessment aspect. The least reported aspects are the main **evidence gaps**: "
           + ", ".join(f"**{k}** ({v:.0f}%)" for k, v in s.head(3).items()) + ".")
    c = pd.Series({k: int(d[col].sum()) for k, col in F.EVIDENCE_DIMS}).loc[s.index[::-1]]
    return txt, F.hbar(c, "Cases reporting each aspect", color=F.TEAL, total=len(d))


def q_stated_gaps(d, par):
    c = F.counts(d, "gaps", drop_empty=True)
    txt = (f"Research gaps / limitations most often stated in the studies: {_top(c, 4)}. "
           "Themes are keyword-coded from 'Study limitations' and 'Lessons learned'.")
    return txt, F.fig_stated_gaps(d, "config")


def q_removal(d, par):
    p = par[par["case_id"].isin(d["case_id"])].dropna(subset=["removal"])
    if p.empty:
        return "No removal efficiencies are reported for this selection.", None
    g = p.groupby("par_category")["removal"].agg(["mean", "count"]).sort_values("mean", ascending=False)
    txt = (f"{len(p)} removal values (%) from {p['case_id'].nunique()} cases. Highest mean removal: "
           + ", ".join(f"**{k}** {r['mean']:.0f}% (n={int(r['count'])})" for k, r in g.head(3).iterrows())
           + ". Log-removal values are not included.")
    return txt, F.fig_removal(par, d)


def q_digital(d, par):
    has = d["digital"].map(lambda x: x != ["None reported"])
    txt = (f"{has.sum()} of {len(d)} cases ({_pct(has.sum(), len(d))}) report some digital support: "
           f"{_top(F.counts(d, 'digital'), 3)}. Decentralised: "
           f"{_pct(has[d['config'] == 'Decentralised'].sum(), (d['config'] == 'Decentralised').sum())}, "
           f"centralised: {_pct(has[d['config'] == 'Centralised'].sum(), (d['config'] == 'Centralised').sum())}.")
    return txt, F.fig_heatmap(d, "digital", "scale", "count")


def q_nbs(d, par):
    sub = d[d["treatment"].isin(["Nature-based solutions", "Combined treatment trains"])]
    if sub.empty:
        return "No nature-based or combined trains in this selection.", None
    t = sub["trl"].dropna()
    txt = (f"{len(sub)} cases use nature-based ({(sub['treatment'] == 'Nature-based solutions').sum()}) or combined "
           f"({(sub['treatment'] == 'Combined treatment trains').sum()}) treatment. Mean TRL {t.mean():.1f}. "
           f"Most frequent units: {_top(F.counts(sub, 'families'), 4)}.")
    return txt, F.fig_heatmap(sub, "families", "config", "count")


def q_costs(d, par):
    has = d["cc_Costs"]
    sub = d[has]
    txt = (f"{has.sum()} of {len(d)} cases ({_pct(has.sum(), len(d))}) give some economic information "
           f"(CAPEX, OPEX, revenues, avoided costs or qualitative notes). By scale: {_top(sub['scale'].value_counts(), 4)}. "
           "Use the Cases tab to read the reported values.")
    return txt, F.hbar(sub["scale"].value_counts(), "Cases reporting costs, by scale", color=F.STAGE_COLOR["crosscut"])


def q_strands(d, par):
    lines = []
    for st in ["Water reuse", "Wastewater treatment", "Drinking water supply"]:
        sub = d[d["strand"] == st]
        if len(sub):
            t = sub["trl"].dropna()
            lines.append(f"- **{st}**: {len(sub)} cases / {sub['study_id'].nunique()} studies; main system types "
                         f"{_top(F.counts(sub, 'system_type'), 3)}; {_pct((sub['config'] == 'Decentralised').sum(), len(sub))} "
                         f"decentralised; median TRL {t.median():.0f}" + (f" (n={len(t)})" if len(t) else ""))
    return ("The database covers three literature strands of decentralised water systems:\n\n" + "\n".join(lines)
            ), F.fig_strand_types(d)


QUESTIONS = [
    ("overview", "What does the current selection contain?", q_overview),
    ("strands", "How do water reuse, wastewater and drinking-water systems differ?", q_strands),
    ("tech", "Which treatment technologies are used most often?", q_technologies),
    ("trl", "How mature (TRL) are centralised vs decentralised systems?", q_trl),
    ("geo", "Where are the case studies located?", q_geography),
    ("srcapp", "Which applications / end uses are served by each water source?", q_source_app),
    ("evidence", "Which assessment aspects are least reported (evidence gaps)?", q_evidence),
    ("gaps", "Which research gaps do the studies state most often?", q_stated_gaps),
    ("removal", "What removal performance is reported per parameter class?", q_removal),
    ("digital", "How common is digital monitoring and control, and at which scale?", q_digital),
    ("nbs", "Which nature-based / combined solutions appear, and how mature are they?", q_nbs),
    ("costs", "How many cases report cost data?", q_costs),
]
