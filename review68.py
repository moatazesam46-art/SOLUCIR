"""Fedrica's wastewater literature review (68 highly / partially relevant studies) from
data/Decentralised_WWT_Europe_results.xlsx: sheets Literature_database + Study_classification.
Filters: system typology, assessed aspect, relevance, year, country. Results: Figures 2-4 of the workbook."""
import re
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

FILE = Path(__file__).parent / "data" / "Decentralised_WWT_Europe_results.xlsx"
TYPOLOGIES = ["Rainwater harvesting (RWH)", "Greywater", "Blackwater / source separation",
              "Mixed domestic wastewater (on-site)", "Stormwater", "Decentralised water supply",
              "Agro-industrial / other wastewater", "General / not specified"]
TEAL, CYAN, BLUE, PURPLE, MAGENTA, LILAC = "#13B5A7", "#21A0C3", "#4479BF", "#7A5DC7", "#C651BF", "#C27CF2"
FONT = dict(family="Inter, Arial, sans-serif", size=12, color="#33414e")
IT_EN = {"francia": "France", "spagna": "Spain", "italia": "Italy", "germania": "Germany", "paesi bassi": "Netherlands",
         "nederland": "Netherlands", "regno unito": "United Kingdom", "uk": "United Kingdom", "inghilterra": "United Kingdom",
         "svezia": "Sweden", "norvegia": "Norway", "finlandia": "Finland", "danimarca": "Denmark", "polonia": "Poland",
         "portogallo": "Portugal", "grecia": "Greece", "belgio": "Belgium", "austria": "Austria", "svizzera": "Switzerland",
         "irlanda": "Ireland", "slovenia": "Slovenia", "croazia": "Croatia", "repubblica ceca": "Czechia",
         "slovacchia": "Slovakia", "ungheria": "Hungary", "romania": "Romania", "bulgaria": "Bulgaria", "cipro": "Cyprus",
         "malta": "Malta", "estonia": "Estonia", "lettonia": "Latvia", "lituania": "Lithuania", "lussemburgo": "Luxembourg",
         "serbia": "Serbia", "bosnia": "Bosnia and Herzegovina", "bih": "Bosnia and Herzegovina", "turchia": "Turkey",
         "europa": "Europe (multi-country)", "europe": "Europe (multi-country)", "european": "Europe (multi-country)",
         "mediterranei": "Europe (multi-country)", "mediterranean": "Europe (multi-country)"}
EN = sorted({v for v in IT_EN.values()} | {"France", "Spain", "Italy", "Germany", "Netherlands", "Sweden", "Norway",
                                            "Poland", "Portugal", "Greece", "Denmark", "Finland"})


def _countries(text):
    t = str(text)
    segs = re.findall(r"Paes[ei](?:/Paesi|/contesto)?\s*:\s*([^\n]+)", t)
    seg = (" ".join(segs) if segs else t[:200]).lower()
    found = []
    for k, v in sorted(IT_EN.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(k)}\b", seg) and v not in found:
            found.append(v)
    for v in EN:
        if v.lower() in seg and v not in found:
            found.append(v)
    if len(found) > 1 and "Europe (multi-country)" in found:
        found.remove("Europe (multi-country)")
    return found or ["Not reported"]


def load(path=FILE):
    if not Path(path).exists():
        return pd.DataFrame(), [], []
    raw = pd.read_excel(path, sheet_name="Study_classification", header=None)
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip() == "Record_ID"][0]
    c = raw.iloc[hdr + 1:].copy()
    c.columns = [str(x).strip() for x in raw.iloc[hdr]]
    c = c[c["Record_ID"].notna() & c["Title"].notna()]
    c["Record_ID"] = c["Record_ID"].astype(str).str.replace(r"\.0$", "", regex=True)
    typ = [t for t in TYPOLOGIES if t in c.columns]
    asp = [x for x in c.columns[3:] if x not in typ and x and x != "nan"]
    for col in typ + asp:
        c[col] = pd.to_numeric(c[col], errors="coerce").fillna(0).astype(int)
    d = pd.read_excel(path, sheet_name="Literature_database", header=3)
    d = d[d["Record_ID"].notna()].copy()
    d["Record_ID"] = d["Record_ID"].astype(str).str.replace(r"\.0$", "", regex=True)
    keep = ["Record_ID", "Authors", "Journal", "DOI", "Relevance", "Evidence score (0–10)",
            "Country and installation data", "System profile", "Treatment trains and critical issues",
            "Risk / energy / social", "Methodological evidence"]
    df = c.merge(d[[k for k in keep if k in d]], on="Record_ID", how="left")
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["typologies"] = df.apply(lambda r: [t for t in typ if r[t] == 1], axis=1)
    df["aspects"] = df.apply(lambda r: [a for a in asp if r[a] == 1], axis=1)
    df["countries"] = (df["Country and installation data"].fillna("") + "\n" + df["System profile"].fillna("")).map(_countries)
    df["Relevance"] = df["Relevance"].fillna("Not reported")
    return df, typ, asp


def filt(df, typ=None, asp=None, rel=None, ctry=None, years=None, mode="any"):
    m = pd.Series(True, index=df.index)
    if typ:
        m &= df["typologies"].map(lambda v: (set(typ) <= set(v)) if mode == "all" else bool(set(v) & set(typ)))
    if asp:
        m &= df["aspects"].map(lambda v: (set(asp) <= set(v)) if mode == "all" else bool(set(v) & set(asp)))
    if rel:
        m &= df["Relevance"].isin(rel)
    if ctry:
        m &= df["countries"].map(lambda v: bool(set(v) & set(ctry)))
    if years:
        y = df["Year"]
        m &= y.isna() | ((y >= years[0]) & (y <= years[1]))
    return df[m]


def _base(fig, h):
    fig.update_layout(font=FONT, height=h, plot_bgcolor="white", paper_bgcolor="white",
                      margin=dict(l=10, r=20, t=16, b=10), hoverlabel=dict(font_family="Inter"))
    return fig


def short(s, n=34):
    s = re.sub(r"\s*\(motivation.*?\)|\s*\(.*?\)$", "", s) if len(s) > n else s
    return s if len(s) <= n else s[:n - 1] + "…"


def fig_typologies(df, typ):
    n = [int(df[t].sum()) for t in typ]
    tot = max(sum(n), 1)
    o = sorted(range(len(typ)), key=lambda i: n[i])
    fig = go.Figure(go.Bar(y=[typ[i] for i in o], x=[n[i] for i in o], orientation="h", marker_color=TEAL,
                           text=[f"{n[i]} ({n[i] / tot:.0%})" for i in o], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x} studies<extra></extra>"))
    fig.update_xaxes(title="Number of occurrences (a study can cover several typologies)", gridcolor="#eef1f4")
    return _base(fig, 380)


def fig_aspects(df, asp):
    n = [int(df[a].sum()) for a in asp]
    N = max(len(df), 1)
    o = sorted(range(len(asp)), key=lambda i: n[i])
    fig = go.Figure(go.Bar(y=[short(asp[i], 46) for i in o], x=[n[i] / N * 100 for i in o], orientation="h",
                           marker_color=PURPLE, text=[f"{n[i]} ({n[i] / N:.0%})" for i in o], textposition="outside",
                           cliponaxis=False, customdata=[asp[i] for i in o],
                           hovertemplate="%{customdata}: %{text} of the selected studies<extra></extra>"))
    fig.update_xaxes(title="% of selected studies assessing the aspect", ticksuffix="%", gridcolor="#eef1f4", rangemode="tozero")
    return _base(fig, 380)


def fig_bubble(df, typ, asp):
    xs, ys, sz, tx = [], [], [], []
    for i, t in enumerate(typ):
        sub = df[df[t] == 1]
        for j, a in enumerate(asp):
            k = int(sub[a].sum())
            xs.append(i); ys.append(j); sz.append(k); tx.append(f"{t}<br>{a}<br><b>{k}</b> of {len(sub)} studies")
    mx = max(sz + [1])
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="markers+text", text=[str(s) if s else "0" for s in sz],
                               textfont=dict(size=10, color=["white" if s >= mx * .45 else "#33414e" for s in sz]),
                               marker=dict(size=[8 + 46 * (s / mx) ** .5 if s else 6 for s in sz],
                                           color=[MAGENTA if s == 0 else BLUE for s in sz],
                                           opacity=[.35 if s == 0 else .85 for s in sz], line=dict(width=0)),
                               hovertext=tx, hoverinfo="text"))
    fig.update_xaxes(tickvals=list(range(len(typ))), ticktext=[short(t, 22) for t in typ], tickangle=-30, showgrid=False)
    fig.update_yaxes(tickvals=list(range(len(asp))), ticktext=[short(a, 40) for a in asp], gridcolor="#eef1f4",
                     autorange="reversed")
    return _base(fig, 470)


def fig_heat(df, typ, asp):
    z, txt = [], []
    for a in asp:
        row, tr = [], []
        for t in typ:
            sub = df[df[t] == 1]
            v = sub[a].mean() * 100 if len(sub) else None
            row.append(v); tr.append("" if v is None else f"{v:.0f}%")
        z.append(row); txt.append(tr)
    fig = go.Figure(go.Heatmap(z=z, x=[short(t, 22) for t in typ], y=[short(a, 40) for a in asp], text=txt,
                               texttemplate="%{text}", zmin=0, zmax=100, xgap=2, ygap=2,
                               colorscale=[[0, "#f6f0fb"], [.25, LILAC], [.6, PURPLE], [1, "#3b2a7a"]],
                               colorbar=dict(title="% of studies", ticksuffix="%", thickness=12),
                               hovertemplate="%{y}<br>%{x}: %{z:.0f}% of studies<extra></extra>"))
    fig.update_xaxes(tickangle=-30)
    fig.update_yaxes(autorange="reversed")
    return _base(fig, 470)


def fig_years(df):
    y = df["Year"].dropna().astype(int).value_counts().sort_index()
    fig = go.Figure(go.Bar(x=y.index, y=y.values, marker_color=CYAN, hovertemplate="%{x}: %{y} studies<extra></extra>"))
    fig.update_yaxes(title="Studies", gridcolor="#eef1f4")
    return _base(fig, 280)


def fig_countries(df, top=15):
    s = df["countries"].explode().value_counts().head(top)[::-1]
    fig = go.Figure(go.Bar(y=s.index, x=s.values, orientation="h", marker_color=BLUE,
                           marker=dict(color=["#c3cad2" if k == "Not reported" else BLUE for k in s.index]),
                           text=s.values, textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x} studies<extra></extra>"))
    fig.update_xaxes(title="Studies", gridcolor="#eef1f4")
    return _base(fig, 380)
