"""
SOLUCIR - interactive literature-review dashboard (Dash + Plotly).
Decentralised water systems: water reuse, wastewater treatment and drinking-water supply (448 studies, v46 database).

Run:   python app.py            -> open http://127.0.0.1:8050
In Jupyter:  %run app.py  or  from app import app; app.run(jupyter_mode="tab")

The conceptual scheme at the top is clickable: every box filters all views;
section headers (a, b, c, d, configuration, cross-cutting) open the matching view.
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
from dash import ALL, Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update

sys.path.insert(0, str(Path(__file__).parent))
import data_prep as dp  # noqa: E402
import figures as F  # noqa: E402
import gap_map as GM  # noqa: E402
import methodology as M  # noqa: E402
import census as C  # noqa: E402
import review68 as RV  # noqa: E402
from questions import QUESTIONS  # noqa: E402

DATA, PAR = dp.load()
import litfw as LFW  # noqa: E402
DATA = LFW.add_columns(DATA, dp.DEFAULT_FILE)
DATA = GM.add_gap_codes(DATA)  # research-gap scores G1-G7 (see gap_map.py)
IPL = M.load_ipl()             # 19 coded SOLUCIR IPLs (data/ipl_coded.csv)
CENSUS, PERF, CNOTES = C.load()  # official census of decentralised wastewater systems (country level)
SCHEME = dp.SCHEME
# graphs whose clicks feed the filter store (pattern ids, so the store callback works on every tab)
HEAT_ID = {"type": "clickable", "id": "heat"}
MAP_ID = {"type": "clickable", "id": "map"}
GAPMAP_ID = {"type": "clickable", "id": "gapmap"}
GRAPH_CFG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2}}

# ----------------------------------------------------------------------------
# filtering
# ----------------------------------------------------------------------------
FILTER_LABEL = {"strand": "Strand", "system_type": "System type", "config": "Configuration", "source": "Source", "treatment": "Treatment", "digital": "Digital",
                "application": "Application", "crosscut": "Reports", "iso": "Country", "families": "Technology",
                "scale": "Scale", "region": "Region", "study_type": "Study type", "trl_class": "TRL class",
                "source_detail": "Water type", "status": "Status", "gaps": "Gap theme", "gap_open": "Gap"}


FILTER_LABEL.update({b["key"]: f"{b['num']} {b['label']}" for b in LFW.LIT_FW})


def filtered(store, systype, region, scale, stype, trlc, years):
    f = dict(store or {})
    for col, v in (("system_type", systype), ("region", region), ("scale", scale), ("study_type", stype), ("trl_class", trlc)):
        if v:
            f[col] = v
    d = F.apply_filters(DATA, f)
    if years and len(years) == 2:
        y = d["year"]
        d = d[(y.isna() & (years[0] == YMIN)) | ((y >= years[0]) & (y <= years[1]))]
    return d


def graph(id_, **kw):
    return dcc.Loading(dcc.Graph(id=id_, config=GRAPH_CFG, **kw), type="dot", color="#13B5A7")


# ----------------------------------------------------------------------------
# conceptual scheme (clickable)
# ----------------------------------------------------------------------------
def item(dim, value, sub=None):
    return html.Button(
        [html.Span(value, className="item-label"), html.Span(sub, className="item-sub") if sub else None,
         html.Span("", className="item-count", id={"type": "count", "dim": dim, "value": value})],
        id={"type": "scheme", "dim": dim, "value": value}, n_clicks=0, className=f"item item-{dim}",
        title=f"Filter: {value}")


def column(dim, icon):
    sc = SCHEME[dim]
    items = [item(dim, v, dp.DIGITAL_SUB.get(v) if dim == "digital" else None) for v in sc["items"]]
    return html.Div([
        html.Button([html.Span(sc["letter"], className="letter"), sc["label"]], className=f"col-head head-{dim}",
                    id={"type": "nav", "tab": NAV[dim], "src": dim}, n_clicks=0, title="Open the matching view"),
        html.Div([html.Div(icon, className="col-icon")] + items, className=f"col-body body-{dim}"),
    ], className="scheme-col")


NAV = {"config": "compare", "source": "flows", "treatment": "trl", "digital": "patterns",
       "application": "flows", "crosscut": "gaps"}
ICONS = {"source": "💧", "treatment": "🛡", "digital": "🖥", "application": "🌱"}

def fw_box(key):
    b = LFW.BOX[key]
    return html.Div([
        html.Div([html.Span(b["num"], className="fw-num"), html.Span(b["label"], className="fw-lab")],
                 className=f"fw-head fw-head-{b['group']}", title="Coded from: " + b["fields"]),
        html.Div([item(key, v) for v in b["items"]], className="fw-items"),
        html.Div("from " + b["fields"], className="fw-src"),
    ], className=f"fw-box fw-{b['group']}")


STRAND_NOTE = {"Water reuse": "reuse of treated water, greywater, rainwater",
               "Wastewater treatment": "decentralised / small-scale wastewater systems",
               "Drinking water supply": "wells & springs, small supplies, rainwater, desalination"}

scheme = html.Div([
    html.Div([html.Span("Literature strand", className="strand-head")] +
             [item("strand", v, STRAND_NOTE[v]) for v in SCHEME["strand"]["items"]], className="strand-row"),
    html.Div([
        html.Button("System configuration", className="config-head", id={"type": "nav", "tab": "compare", "src": "config"}, n_clicks=0,
                    title="Open the centralised vs decentralised comparison"),
        html.Div([item("config", "Centralised"), html.Span("/", className="slash"), item("config", "Decentralised")],
                 className="config-items"),
    ], className="config-box"),
    html.Div("SOLUCIR first-level framework · click an item to filter all views (counts = cases)", className="fw-title"),
    html.Div([
        html.Div([html.Div("INPUT", className="fw-colhead"), fw_box("fw_1a"), fw_box("fw_1b")], className="fw-col"),
        html.Div("→", className="arrow"),
        html.Div([html.Div([html.Span("3", className="fw-num"), "Digitalisation"], className="fw-dighead"),
                  html.Div([item("fw_3", v, dp.DIGITAL_SUB.get(v)) for v in LFW.BOX["fw_3"]["items"]],
                           className="fw-items fw-digitems"),
                  html.Div([fw_box("fw_2a"), fw_box("fw_2c"), fw_box("fw_2b"), fw_box("fw_2d")], className="fw-grid")],
                 className="fw-digital"),
        html.Div("→", className="arrow"),
        html.Div([html.Div("OUTPUT", className="fw-colhead"), fw_box("fw_4a"), fw_box("fw_4c"), fw_box("fw_4d")],
                 className="fw-col"),
    ], className="fw-row"),
    html.Button("Cross-cutting assessment and implementation factors", className="cc-head",
                id={"type": "nav", "tab": "gaps", "src": "crosscut"}, n_clicks=0, title="Open the research-gap view"),
    html.Div([item("crosscut", v) for v in SCHEME["crosscut"]["items"]], className="cc-row"),
], className="scheme")

# ----------------------------------------------------------------------------
# controls
# ----------------------------------------------------------------------------
YMIN, YMAX = int(DATA["year"].min()), int(DATA["year"].max())


def dd(id_, col, ph):
    opts = sorted(DATA[col].dropna().unique())
    return dcc.Dropdown(id=id_, options=[{"label": o, "value": o} for o in opts], multi=True, placeholder=ph,
                        className="dd")


controls = html.Div([
    dcc.Dropdown(id="f-systype", options=[{"label": t, "value": t} for t, _ in dp.SYSTEM_TYPES] +
                 [{"label": "Other / not specified", "value": "Other / not specified"}],
                 multi=True, placeholder="Decentralised system type", className="dd"),
    dd("f-region", "region", "Region"), dd("f-scale", "scale", "Implementation scale"),
    dd("f-stype", "study_type", "Study type"), dd("f-trl", "trl_class", "TRL class"),
    html.Div([html.Span("Year", className="yr-lab"),
              dcc.RangeSlider(id="f-years", min=YMIN, max=YMAX, step=1, value=[YMIN, YMAX],
                              marks={y: {"label": str(y), "style": {"color": "#8a94a0", "fontSize": "11px"}}
                                     for y in sorted({YMIN, YMAX} | {y for y in range(YMIN, YMAX + 1) if y % 10 == 0
                                                                     and y - YMIN >= 4 and YMAX - y >= 4})},
                              tooltip={"placement": "top", "always_visible": False}),
              html.Span(id="yr-val", className="yr-val")], className="yr"),
], className="controls")

TABS = [("overview", "Overview"), ("strands", "Strands & system types"), ("flows", "Flows (Sankey)"), ("patterns", "Patterns (heatmap)"),
        ("gaps", "Research gaps (bubble)"), ("gapmap", "Gap map (G1–G7)"), ("map", "World map"), ("plants", "Plant maps"), ("census", "Official census (Europe)"), ("review", "Wastewater review (68 studies)"), ("trl", "Technology & TRL"),
        ("compare", "Centralised vs decentralised"), ("ipl", "IPL comparison"), ("questions", "Questions"),
        ("method", "Methodology & database"), ("cases", "Cases"), ("ai", "Ask the data (AI)")]

DIM_OPTS = [{"label": v[0], "value": k} for k, v in dp.DIMENSIONS.items()]
STAGE_OPTS = [{"label": F.STAGE_LABEL.get(k, dp.DIMENSIONS[k][0]), "value": k}
              for k in ["strand", "system_type", "config", "source", "source_detail", "treatment", "families", "digital",
                        "application", "trl_class", "scale"]]


def card(title, body, note=None, cls=""):
    return html.Div([html.Div([html.H3(title), html.P(note, className="note") if note else None], className="card-head"),
                     body], className="card " + cls)


def tab_content(tab):
    if tab == "review":
        return review_layout()
    if tab == "ai":
        return AI.layout("lit")
    if tab == "overview":
        return html.Div([
            html.Div(id="kpis", className="kpis"),
            html.Div([card("Studies by publication year", graph("g-years")),
                      card("Studies by type", graph("g-stype"))], className="grid2"),
            html.Div([card("a · Water sources", graph("g-src")), card("b · Treatment barriers", graph("g-trt"))], className="grid2"),
            html.Div([card("c · Digital support", graph("g-dig")), card("d · Applications / end uses", graph("g-app"))], className="grid2"),
            html.Div([card("Implementation scale", graph("g-scale")), card("TRL distribution", graph("g-trld"), "Cases without a TRL (reviews, not classifiable) are not shown.")], className="grid2"),
            html.Div([card("Mean removal by parameter class", graph("g-rem"),
                           "Removal (%) from the Parameters sheet; ranges averaged, log removals excluded."),
                      card("Top countries (cases)", graph("g-ctry"))], className="grid2"),
        ])
    if tab == "strands":
        return html.Div([
            html.Div(id="st-kpis", className="kpis"),
            card("Decentralised system types in the three literature strands", graph("g-st-types"),
                 "A case can belong to several system types (e.g. rainwater + greywater). Colour = literature strand: "
                 "water reuse, decentralised wastewater treatment, decentralised drinking-water supply."),
            html.Div([card("Implementation scale by strand", graph("g-st-scale"), "% of each strand's cases."),
                      card("Maturity (TRL class) by strand", graph("g-st-trl"), "% of each strand's cases.")], className="grid2"),
            html.Div([card("Applications / end uses by strand", graph("g-st-app")),
                      card("Cross-cutting factors reported by strand", graph("g-st-cc"))], className="grid2"),
            card("System types × applications", graph("g-st-heat"), "Number of cases in each combination."),
        ])
    if tab == "ipl":
        blocks = list(M.BLOCKS.items())
        return html.Div([
            html.Div([html.Label("Literature cases compared"),
                      dcc.RadioItems(id="ipl-prim", options=[{"label": " primary studies only (no reviews)", "value": "prim"},
                                                             {"label": " all cases", "value": "all"}],
                                     value="prim", inline=True, className="chk"),
                      dcc.Checklist(id="ipl-eu", options=[{"label": " Europe only", "value": "eu"}], value=[],
                                    className="chk")], className="local card"),
            html.Div(id="ipl-kpis", className="kpis"),
            html.Div([card(lab, graph(f"g-ipl-{k}")) for k, lab in blocks[:2]], className="grid2"),
            html.Div([card(lab, graph(f"g-ipl-{k}")) for k, lab in blocks[2:4]], className="grid2"),
            html.Div([card(lab, graph(f"g-ipl-{k}")) for k, lab in blocks[4:6]], className="grid2"),
            card("Removal efficiencies: median IPL vs literature", graph("g-ipl-rem"),
                 "One value per case (median of its reported removals); log removals excluded. Magenta mark = value of "
                 "the literature review (report Table 8)."),
        ], className="ipl-tab")
    if tab == "method":
        rows = M.method_rows(DATA)
        return html.Div([
            html.Div([kpi(DATA["study_id"].nunique(), "studies extracted"), kpi(len(DATA), "cases (systems)"),
                      kpi(len(PAR), "parameter rows"), kpi(sum(r["records"] for r in rows), "records screened"),
                      kpi(sum(r["relevant"] for r in rows), "relevant studies")], className="kpis"),
            card("From search to database: screening funnel per strand",
                 graph("g-funnel", figure=nt(F.fig_search_funnel(rows))),
                 "Records and relevant studies from the three literature searches; extracted = studies coded in the database "
                 "(counted live)."),
            card("Literature searches and databases", dash_table.DataTable(
                id="method-tbl", columns=[{"name": n, "id": c} for c, n in [("strand", "Strand"), ("search", "Search"), ("records", "Records"),
                                                            ("relevant", "Relevant"), ("extracted", "Extracted"),
                                                            ("cases", "Cases"), ("cov", "Coverage"), ("database", "Source database")]],
                data=[dict(r, cov=f"{r['coverage']:.0f}%") for r in rows],
                style_cell={"fontFamily": F.FONT, "fontSize": 12, "textAlign": "left", "padding": "6px 8px",
                            "whiteSpace": "normal", "height": "auto", "maxWidth": 360, "border": "1px solid #e6e9ed"},
                style_header={"backgroundColor": "#f2f2f2", "fontWeight": 600, "color": "#1f2933"})),
            card("Method", html.Div([html.Div([html.B(t), html.P(x)], className="gm-def") for t, x in M.STEPS],
                                     className="gm-defs")),
            card("Database structure (Excel)", dcc.Markdown(
                "- **Study index** - one row per study (ID, reference, source batch, study type)\n"
                "- **Literature dataset** - one row per case, 87 fields mapped to the SOLUCIR questionnaire (modules M1-M7)\n"
                "- **TRL classification / TRL method** - standardised TRL, technology families and rules\n"
                "- **Parameters** - quantitative results (influent, effluent, removal, standard, compliance)\n"
                "- **Extraction evidence** - page / table behind key values\n"
                "- **Field dictionary** - definition and allowed values of every field\n\n"
                f"File: `data/{dp.DEFAULT_FILE.name}`. Download the current selection in the Cases tab.")),
        ])
    if tab == "flows":
        return card("Flows along the conceptual scheme", html.Div([
            html.Div([html.Label("Stages (in order)"),
                      dcc.Dropdown(id="sk-stages", options=STAGE_OPTS, multi=True,
                                   value=["source", "treatment", "digital", "application"], className="dd wide"),
                      dcc.Checklist(id="sk-hide", options=[{"label": " merge 'not reported' labels", "value": "hide"}],
                                    value=[], className="chk")], className="local"),
            graph("g-sankey")]),
            "Each case carries a weight of 1, split evenly when it has several labels in a stage (e.g. two water sources).")
    if tab == "patterns":
        return html.Div([
            card("Relationships between two dimensions", html.Div([
                html.Div([html.Label("Rows"), dcc.Dropdown(id="hm-r", options=DIM_OPTS, value="families", clearable=False, className="dd"),
                          html.Label("Columns"), dcc.Dropdown(id="hm-c", options=DIM_OPTS, value="application", clearable=False, className="dd"),
                          dcc.RadioItems(id="hm-n", options=[{"label": " counts", "value": "count"}, {"label": " % of row", "value": "row"}],
                                         value="count", inline=True, className="chk")], className="local"),
                graph(HEAT_ID)]), "Number of cases in each combination. Click a cell to filter the whole dashboard."),
            card("Treatment performance: mean removal by treatment and parameter class", html.Div([
                html.Div([html.Label("Rows"), dcc.Dropdown(id="rh-r", options=[{"label": "Treatment barrier (b)", "value": "treatment"},
                                                                                 {"label": "Technology family", "value": "families"},
                                                                                 {"label": "System configuration", "value": "config"},
                                                                                 {"label": "Water source (a)", "value": "source"}],
                                                           value="treatment", clearable=False, className="dd")], className="local"),
                graph("g-remheat")])),
        ])
    if tab == "gaps":
        return html.Div([
            card("Evidence-gap map: what the studies report", html.Div([
                html.Div([html.Label("Rows"), dcc.Dropdown(id="eg-by", options=[{"label": SCHEME[k]["label"], "value": k}
                                                                                for k in ["strand", "config", "source", "treatment", "digital", "application"]] +
                                                                               [{"label": "Decentralised system type", "value": "system_type"}],
                                                           multi=True, value=["strand", "config", "source", "treatment", "application"], className="dd wide")],
                         className="local"),
                graph("g-evid")]),
                "Bubble size = cases reporting the aspect; colour = share of the row's cases that report it. Magenta bubbles are evidence gaps."),
            card("Research gaps stated by the authors", html.Div([
                html.Div([html.Label("Group by"), dcc.Dropdown(id="sg-by", options=[{"label": dp.DIMENSIONS[k][0], "value": k}
                                                                                    for k in ["strand", "config", "source", "treatment", "scale", "trl_class", "region"]],
                                                               value="config", clearable=False, className="dd")], className="local"),
                graph("g-stated")]),
                "Themes keyword-coded from 'Study limitations' and 'Lessons learned'. Labels = % of the group's cases mentioning the theme."),
        ])
    if tab == "gapmap":
        return html.Div([
            card("Research-gap map: where the literature leaves decentralised water systems uncovered", html.Div([
                html.Div([html.Label("Columns"),
                          dcc.Dropdown(id="gm-dim", options=[{"label": v, "value": k} for k, v in GM.COL_DIMS.items()],
                                       value="application", clearable=False, className="dd"),
                          html.Label("Colour"),
                          dcc.RadioItems(id="gm-col", options=[{"label": " mean score (0-2)", "value": "mean"},
                                                               {"label": " % strong gap", "value": "pct"}],
                                         value="mean", inline=True, className="chk"),
                          html.Button("Download gap scores (CSV)", id="gm-dl-btn", className="btn"),
                          dcc.Download(id="gm-dl")], className="local"),
                html.Div(id="gm-insight", className="answer gm-insight"),
                graph(GAPMAP_ID)]),
                "Each case is scored 0 (gap absent), 1 (partial) or 2 (strong) on seven gaps. Bubble size = cases with the "
                "gap (score 1-2); colour = mean score of the column's cases. Click a bubble to filter the whole dashboard."),
            card("How the gaps are scored", html.Div([
                html.Div([html.B(GM.GAP_DEFS[g][0]), html.P(GM.GAP_DEFS[g][1])], className="gm-def") for g in GM.GAPS
            ], className="gm-defs"), "Rules applied to the extracted fields (gap_map.py). Edit them there to change the coding."),
        ])
    if tab == "census":
        if CENSUS.empty:
            return card("Official census", html.P("File data/Decentralised_WWT_Europe_results.xlsx not found."))
        nc = CNOTES.get("noncompliance", [])
        return html.Div([
            dcc.Store(id="cen-sel", data=None),
            html.Div([kpi(f"{CENSUS['dec_systems'].sum() / 1e6:.1f} M", "decentralised systems (final census)"),
                      kpi(f"{CENSUS['dec_pe'].sum() / 1e6:.1f} M", "PE served"),
                      html.Div(id="cen-cap-kpi", style={"display": "contents"}),
                      kpi(f"{CENSUS['ias_systems'].sum() / 1e6:.1f} M", "individual systems (IAS)"),
                      kpi(len(CENSUS), "countries")], className="kpis"),
            card("Official census of decentralised wastewater systems", html.Div([
                html.Div([html.Label("Plant capacity"),
                          dcc.RadioItems(id="cen-cap", options=[{"label": " all small plants < 2,000 PE", "value": "lt2000"},
                                                                {"label": " < 1,000 PE", "value": "lt1000"},
                                                                {"label": " 1,000–2,000 PE", "value": "1000_2000"}],
                                         value="lt2000", inline=True, className="chk")], className="local"),
                html.Div([html.Label("Indicator"),
                          dcc.Dropdown(id="cen-ind", options=[{"label": v[0], "value": k} for k, v in C.INDICATORS.items()],
                                       value="dec_systems", clearable=False, className="dd wide"),
                          dcc.Checklist(id="cen-log", options=[{"label": " log colour scale", "value": "log"}], value=["log"],
                                        className="chk"),
                          html.Button("Clear country selection", id="cen-clear", n_clicks=0, className="btn ghost")],
                         className="local"),
                html.Div(id="cen-detail", className="cen-detail"),
                html.Div([html.Div(graph("g-cen-map"), style={"flex": "1.4", "minWidth": 0}),
                          html.Div(graph("g-cen-rank"), style={"flex": "1", "minWidth": 0})], className="cen-row")]),
                "Country level, as in the six maps of the report. Sources: EEA UWWTD Waterbase 2022-23 (13th call), Eurostat "
                "env_ww_con 2024, national registers, LeAF 2006; 'Data basis' in the hover. Values are not recalculated."),
            card("Official census vs literature: where is the evidence missing?", html.Div([
                html.Div([html.Label("Literature cases counted"),
                          dcc.RadioItems(id="cen-scope", options=[{"label": " wastewater strand (comparable)", "value": "ww"},
                                                                  {"label": " all strands", "value": "all"}],
                                         value="ww", inline=True, className="chk")], className="local"),
                html.Div(id="cen-insight", className="answer"),
                html.Div([html.Div(graph("g-cen-bubble"), style={"flex": "1.2", "minWidth": 0}),
                          html.Div(graph("g-cen-gap"), style={"flex": "1", "minWidth": 0})], className="cen-row")]),
                "Bubble = country (size = PE served). Dotted lines = medians; magenta = above-median number of systems and "
                "below-median literature. Map: literature cases per 100,000 decentralised systems (magenta = under-studied). "
                "Literature counts follow the dashboard filters; the census covers wastewater only."),
            html.Div([card("UWWTD plants by size class", graph("g-cen-size"),
                           "Active UWWTD plants; countries ordered by the share of plants below 2,000 PE."),
                      card("Performance of small vs large plants", graph("g-cen-perf"),
                           "Median removal of UWWTD plants by size class (1 - discharged / incoming load) with the medians of the "
                           "SOLUCIR IPLs and of the literature selection. Non-compliance: " +
                           "; ".join(f"{t.lstrip('% ')} {s_:.0f}% (< 2,000 PE) vs {l_:.0f}% (≥ 2,000 PE)" for t, s_, l_ in nc) + ".")],
                     className="grid2"),
        ])
    if tab == "plants":
        chk = lambda id_, opts, val: dcc.Checklist(id=id_, options=opts, value=val, className="chk", inline=True,
                                                   inputClassName="chk-in", labelClassName="chk-lab")
        return html.Div([
            html.Div(id="pm-kpis", className="kpis"),
            card("Decentralised plants and water reuse (literature)", html.Div([
                html.Div([
                    html.Div([html.Label("Map layers (tick to add)"),
                              chk("pm-layers", [{"label": "All treatment plants", "value": "all"},
                                                {"label": "Decentralised plants", "value": "dec"},
                                                {"label": "Water reuse plants", "value": "reuse"}], ["dec"])], className="pm-ctl"),
                    html.Div([html.Label("View"),
                              dcc.RadioItems(id="pm-view", options=[{"label": "World", "value": "world"},
                                                                    {"label": "Europe", "value": "europe"}],
                                             value="world", inline=True, className="chk", inputClassName="chk-in",
                                             labelClassName="chk-lab")], className="pm-ctl"),
                    html.Div([html.Label("Reuse status"),
                              chk("pm-status", [{"label": s_, "value": s_} for s_ in F.REUSE_STATUS],
                                  ["Operational", "Pilot / demonstration"])], className="pm-ctl"),
                    html.Div([html.Label("Location type"),
                              chk("pm-loc", [{"label": l_, "value": k_} for k_, l_ in F.LOC_LABEL.items()],
                                  ["site", "area"])], className="pm-ctl"),
                    html.Div([html.Label("Configuration"),
                              chk("pm-nd", [{"label": "Also include 'Not determined'", "value": "nd"}], [])], className="pm-ctl"),
                ], className="pm-controls"),
                graph("pm-map"),
                html.Div(id="pm-legend", className="pm-legend"),
            ]), "Step 1: Decentralised plants only (teal dots). Step 2: tick 'Water reuse plants' - blue rings are plants that "
                "implement reuse, purple dots are decentralised plants that ALSO implement reuse (the overlay). All other dashboard "
                "filters (scheme, region, scale, TRL, years) apply here too."),
            card("European regions with decentralised plants that implement water reuse",
                 dash_table.DataTable(
                     id="pm-regions",
                     columns=[{"name": "Region", "id": "region"}, {"name": "Country", "id": "country"},
                              {"name": "Plants", "id": "plants"}, {"name": "Studies", "id": "studies"},
                              {"name": "People served / PE", "id": "people", "type": "numeric",
                               "format": {"specifier": ",.0f"}},
                              {"name": "Cases with people data", "id": "with_people"}],
                     page_size=20, sort_action="native",
                     style_table={"overflowX": "auto"},
                     style_cell={"fontFamily": F.FONT, "fontSize": 12, "textAlign": "left", "padding": "6px 8px",
                                 "border": "1px solid #e6e9ed"},
                     style_header={"backgroundColor": "#f3f5f7", "fontWeight": 600, "color": "#1f2933"},
                     style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"}]),
                 "Regions are sub-national (NUTS-2 style) names from data/plant_coordinates.csv. People = population equivalent / "
                 "inhabitants stated in the database; empty where the study does not report it. A plant described in several studies "
                 "is counted once per case."),
        ])
    if tab == "map":
        return card("Where the reviewed plants and facilities are", html.Div([
            html.Div([html.Label("Colour plant points by"),
                      dcc.RadioItems(id="map-col", options=[{"label": " configuration", "value": "config"},
                                                            {"label": " literature strand", "value": "strand"}],
                                     value="strand", inline=True, className="chk")], className="local"),
            graph(MAP_ID)]),
                    "Cases per country (multi-country reviews excluded). Click a country to filter. Plant-level points appear when "
                    "data/plant_coordinates.csv is filled in.")
    if tab == "trl":
        return html.Div([
            card("TRL by technology family", graph("g-trlfam"),
                 "Each dot is a case (colour = configuration); diamond = mean. Families with fewer than 2 observed cases are hidden."),
            card("TRL distribution by group", html.Div([
                html.Div([html.Label("Group by"), dcc.Dropdown(id="tb-by", options=[{"label": dp.DIMENSIONS[k][0], "value": k}
                                                                                    for k in ["strand", "config", "treatment", "source", "scale", "study_type"]],
                                                               value="treatment", clearable=False, className="dd")], className="local"),
                graph("g-trlby")])),
        ])
    if tab == "compare":
        return html.Div([
            html.Div(id="cmp-kpis", className="kpis"),
            html.Div([card("Share of cases reporting each aspect", graph("g-cmp")),
                      card("TRL distribution", graph("g-cmp-trl"))], className="grid2"),
            card("Stated research gaps", graph("g-cmp-gaps")),
            card("Technology families used", graph("g-cmp-fam")),
        ])
    if tab == "questions":
        return card("Typical questions about the dataset and the literature review", html.Div([
            dcc.Dropdown(id="q-sel", options=[{"label": q, "value": k} for k, q, _ in QUESTIONS], value="overview",
                         clearable=False, className="dd wide q-dd"),
            html.Div(dcc.Markdown(id="q-text"), className="answer"),
            graph("g-q"),
        ]), "Answers are recalculated for the current scheme selection and filters.")
    if tab == "cases":
        cols = [("case_id", "Case"), ("ref", "Reference"), ("title", "Title"), ("strand", "Strand"), ("systype_s", "System type"),
                ("country", "Country"), ("config", "Config."),
                ("source_s", "Source"), ("treatment", "Treatment"), ("trl", "TRL"), ("application_s", "Applications"), ("link", "DOI")]
        return card("Cases in the current selection", html.Div([
            html.Div([html.Button("Download CSV", id="dl-btn", className="btn"), dcc.Download(id="dl")], className="local"),
            dash_table.DataTable(
                id="tbl", columns=[{"name": n, "id": c, "presentation": "markdown"} if c == "link" else {"name": n, "id": c}
                                   for c, n in cols],
                page_size=15, sort_action="native", filter_action="native", markdown_options={"link_target": "_blank"},
                style_table={"overflowX": "auto"},
                style_cell={"fontFamily": F.FONT, "fontSize": 12, "textAlign": "left", "padding": "6px 8px",
                            "whiteSpace": "normal", "height": "auto", "maxWidth": 320, "border": "1px solid #e6e9ed"},
                style_header={"backgroundColor": "#f3f5f7", "fontWeight": 600, "color": "#1f2933"},
                style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"}],
            )]))
    return html.Div()


# ----------------------------------------------------------------------------
# app
# ----------------------------------------------------------------------------
import shared as SH  # noqa: E402
app = Dash(__name__, **SH.dash_kwargs("literature"), title="SOLUCIR · decentralised water evidence explorer", suppress_callback_exceptions=True,
           external_stylesheets=["https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&"
                                 "family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap"])
server = app.server

import chat_ai as AI  # noqa: E402
import knowledge as K  # noqa: E402
_AI = {}


def ai_index():
    if "i" not in _AI:
        _AI["i"] = K.build_lit(DATA, CENSUS, M.METHOD if hasattr(M, "METHOD") else None, review=(REV, REV_TYP, REV_ASP))
    return _AI["i"]


AI.register(app, ai_index, "Decentralised water evidence explorer (literature)", "lit")

app.layout = html.Div([
    SH.nav("literature"),
    dcc.Store(id="filters", data={}),
    dcc.Store(id="ai-store", data=[], storage_type="session"),
    dcc.Store(id="hm-store", data={"r": "families", "c": "application"}),
    dcc.Store(id="gm-store", data={"dim": "application"}),
    html.Header([
        html.Div([html.H1("SOLUCIR · Decentralised water evidence explorer"),
                  html.P(f"Literature review database · {DATA['study_id'].nunique()} studies · {len(DATA)} cases · "
                         + " · ".join(f"{k.lower()} {v}" for k, v in DATA.groupby('strand')['study_id'].nunique()
                                      .reindex(SCHEME['strand']['items']).fillna(0).astype(int).items()) + " studies")]),
        html.Div(id="status", className="status"),
    ], className="top"),
    html.Div([scheme, html.Div([html.Div(id="chips", className="chips"),
                                html.Button("Clear selection", id="clear", n_clicks=0, className="btn ghost")],
                               className="chip-row")], className="scheme-wrap"),
    controls,
    dcc.Tabs(id="tabs", value="overview", className="tabs",
             children=[dcc.Tab(label=l, value=v, className="tab", selected_className="tab-sel") for v, l in TABS]),
    html.Div(id="tab-body", className="body"),
    html.Footer("Categories are coded from the extracted text fields with keyword rules (see README and the Methodology tab). "
                "TRL values: see the 'TRL method' sheet of the database.", className="foot"),
], className="page")


# ---- filter store: scheme clicks, map / heatmap clicks, chip removal, clear
@app.callback(Output("filters", "data"),
              Input({"type": "scheme", "dim": ALL, "value": ALL}, "n_clicks"),
              Input({"type": "chip", "dim": ALL, "value": ALL}, "n_clicks"),
              Input("clear", "n_clicks"),
              Input({"type": "clickable", "id": ALL}, "clickData"),
              State("filters", "data"), State("hm-store", "data"), State("gm-store", "data"),
              prevent_initial_call=True)
def update_filters(_s, _c, _clr, clicks, store, hm, gm):
    store = dict(store or {})
    trig = ctx.triggered_id
    if trig is None:
        return no_update
    if trig == "clear":
        return {}
    if isinstance(trig, dict) and trig.get("type") in ("scheme", "chip"):
        if not ctx.triggered[0]["value"]:
            return no_update
        dim, val = trig["dim"], trig["value"]
        vals = set(store.get(dim, []))
        vals.symmetric_difference_update({val}) if trig["type"] == "scheme" else vals.discard(val)
        if vals:
            store[dim] = sorted(vals)
        else:
            store.pop(dim, None)
        return store
    if isinstance(trig, dict) and trig.get("type") == "clickable":
        cd = ctx.triggered[0]["value"]
        if not cd or not cd.get("points"):
            return no_update
        pt = cd["points"][0]
        if trig["id"] == "map" and pt.get("location"):
            store["iso"] = [pt["location"]]
        elif trig["id"] == "heat" and hm:
            store[hm["r"]] = [pt["y"]]
            store[hm["c"]] = [pt["x"]]
        elif trig["id"] == "gapmap" and gm and pt.get("customdata"):
            col_value, row = pt["customdata"][0], int(pt["customdata"][1])
            store[gm["dim"]] = [col_value]
            store["gap_open"] = [GM.GAP_LABEL[GM.GAPS[row]]]
        return store
    return no_update




@app.callback(Output("tabs", "value"), Input({"type": "nav", "tab": ALL, "src": ALL}, "n_clicks"), prevent_initial_call=True)
def navigate(_):
    trig = ctx.triggered_id
    if not trig or not ctx.triggered[0]["value"]:
        return no_update
    return trig["tab"]


@app.callback(Output("tab-body", "children"), Input("tabs", "value"))
def render_tab(tab):
    return tab_content(tab)


@app.callback(Output("yr-val", "children"), Input("f-years", "value"))
def year_label(v):
    return f"{v[0]} – {v[1]}" if v and len(v) == 2 else ""


FILTER_INPUTS = [Input("filters", "data"), Input("f-systype", "value"), Input("f-region", "value"), Input("f-scale", "value"),
                 Input("f-stype", "value"), Input("f-trl", "value"), Input("f-years", "value")]


@app.callback(Output({"type": "scheme", "dim": ALL, "value": ALL}, "className"),
              Output({"type": "count", "dim": ALL, "value": ALL}, "children"),
              Output("chips", "children"), Output("status", "children"),
              *FILTER_INPUTS)
def scheme_state(store, *rest):
    d = filtered(store, *rest)
    store = store or {}
    classes, nums = [], []
    for o in ctx.outputs_list[0]:
        dim, val = o["id"]["dim"], o["id"]["value"]
        active = val in store.get(dim, [])
        if dim == "crosscut":
            n = int(d["cc_" + val].sum())
        else:
            col = d[dim]
            n = int(col.map(lambda v: val in v).sum()) if isinstance(DATA[dim].iloc[0], list) else int((col == val).sum())
        classes.append(f"item item-{dim}" + (" active" if active else "") + (" zero" if n == 0 else ""))
        nums.append(str(n))
    chips = []
    for dim, vals in store.items():
        for v in vals:
            label = v
            if dim == "iso":
                label = dp.ISO_NAME.get(v, next((c for i, c in zip(DATA["iso"], DATA["country"]) if v in i), v)).split(";")[0]
            chips.append(html.Button([html.Span(FILTER_LABEL.get(dim, dim) + ": ", className="chip-dim"), label, " ×"],
                                     id={"type": "chip", "dim": dim, "value": v}, n_clicks=0, className="chip"))
    if not chips:
        chips = [html.Span("Click any box in the scheme to filter all views. Click a section title to open its view.",
                           className="hint")]
    status = [html.B(f"{len(d)}"), " cases · ", html.B(f"{d['study_id'].nunique()}"), " studies selected"]
    return classes, nums, chips, status


def nt(fig):
    """figures inside a titled card do not repeat the title"""
    fig.update_layout(title=None, margin=dict(t=16))
    return fig


def kpi(v, lab):
    return html.Div([html.Div(str(v), className="kpi-v"), html.Div(lab, className="kpi-l")], className="kpi")


@app.callback(Output("kpis", "children"), Output("g-years", "figure"), Output("g-stype", "figure"), Output("g-src", "figure"),
              Output("g-trt", "figure"), Output("g-dig", "figure"), Output("g-app", "figure"), Output("g-scale", "figure"),
              Output("g-trld", "figure"), Output("g-rem", "figure"), Output("g-ctry", "figure"), *FILTER_INPUTS)
def overview(*a):
    d = filtered(*a)
    if d.empty:
        e = F.empty()
        return [kpi("0", "cases")], *([e] * 10)
    dec = (d["config"] == "Decentralised").sum()
    trl = d["trl"].dropna()
    k = [kpi(d["study_id"].nunique(), "studies"), kpi(len(d), "cases"),
         kpi(d[d["iso"].map(len) > 0].explode("iso")["iso"].nunique(), "countries"),
         kpi(f"{dec / len(d) * 100:.0f}%", "decentralised"),
         kpi(f"{trl.median():.0f}" if len(trl) else "-", "median TRL"),
         kpi(f"{d['cc_Costs'].mean() * 100:.0f}%", "report costs")]
    figs = (F.fig_years(d), F.fig_study_type(d), F.fig_scheme_counts(d, "source"), F.fig_scheme_counts(d, "treatment"),
            F.fig_scheme_counts(d, "digital"), F.fig_scheme_counts(d, "application"), F.fig_scheme_counts(d, "scale"),
            F.fig_trl_dist(d), F.fig_removal(PAR, d), F.fig_countries(d))
    return (k, *[nt(f) for f in figs])


@app.callback(Output("g-sankey", "figure"), Input("sk-stages", "value"), Input("sk-hide", "value"), *FILTER_INPUTS)
def sankey(stages, hide, *a):
    if not stages or len(stages) < 2:
        return F.empty("Choose at least two stages")
    return F.fig_sankey(filtered(*a), stages, hide_empty=bool(hide))


@app.callback(Output(HEAT_ID, "figure"), Output("hm-store", "data"), Input("hm-r", "value"), Input("hm-c", "value"),
              Input("hm-n", "value"), *FILTER_INPUTS)
def heat(r, c, n, *a):
    if r == c:
        return F.empty("Choose two different dimensions"), no_update
    return F.fig_heatmap(filtered(*a), r, c, n), {"r": r, "c": c}


@app.callback(Output("g-remheat", "figure"), Input("rh-r", "value"), *FILTER_INPUTS)
def remheat(r, *a):
    return F.fig_removal_heatmap(PAR, filtered(*a), r)


@app.callback(Output("g-evid", "figure"), Input("eg-by", "value"), *FILTER_INPUTS)
def evid(by, *a):
    return F.fig_evidence_gaps(filtered(*a), by or ["config"])


@app.callback(Output("g-stated", "figure"), Input("sg-by", "value"), *FILTER_INPUTS)
def stated(by, *a):
    return F.fig_stated_gaps(filtered(*a), by)


@app.callback(Output(GAPMAP_ID, "figure"), Output("gm-insight", "children"), Output("gm-store", "data"),
              Input("gm-dim", "value"), Input("gm-col", "value"), *FILTER_INPUTS)
def gapmap(dim, color_by, *a):
    d = filtered(*a)
    if d.empty:
        return GM.fig_gap_map(d), "No cases match the current selection.", {"dim": dim}
    txt = GM.insight(GM.gap_matrix(d, dim), dim).replace("<b>", "**").replace("</b>", "**")
    return GM.fig_gap_map(d, dim, color_by), dcc.Markdown(txt), {"dim": dim}


@app.callback(Output("gm-dl", "data"), Input("gm-dl-btn", "n_clicks"),
              *[State(i.component_id, i.component_property) for i in FILTER_INPUTS], prevent_initial_call=True)
def gap_download(_, *a):
    t = filtered(*a)[["case_id", "study_id", "title", "config", "region"] + GM.GAPS + ["gap_total"]]
    return dcc.send_data_frame(t.to_csv, "solucir_gap_scores.csv", index=False)


@app.callback(Output(MAP_ID, "figure"), Input("map-col", "value"), *FILTER_INPUTS)
def worldmap(color_by, *a):
    return F.fig_map(filtered(*a), color_by=color_by or "strand")


ISO3_NAME = dict(zip(CENSUS["iso3"], CENSUS["country"])) if not CENSUS.empty else {}


def _clicked_country(click, kind):
    """country name from the clickData of a census graph"""
    try:
        pt = click["points"][0]
    except (TypeError, KeyError, IndexError):
        return None
    if kind == "bar":
        return pt.get("y")
    if kind == "bubble":
        cd = pt.get("customdata")
        return cd[0] if isinstance(cd, (list, tuple)) and cd else None
    return ISO3_NAME.get(pt.get("location"))


@app.callback(Output("cen-sel", "data"), Input("g-cen-rank", "clickData"), Input("g-cen-map", "clickData"),
              Input("g-cen-bubble", "clickData"), Input("g-cen-gap", "clickData"), Input("cen-clear", "n_clicks"),
              State("cen-sel", "data"), prevent_initial_call=True)
def census_select(c_bar, c_map, c_bub, c_gap, _clear, cur):
    trig = ctx.triggered_id
    if trig == "cen-clear":
        return None
    kind = {"g-cen-rank": "bar", "g-cen-bubble": "bubble"}.get(trig, "map")
    name = _clicked_country({"g-cen-rank": c_bar, "g-cen-map": c_map, "g-cen-bubble": c_bub, "g-cen-gap": c_gap}.get(trig), kind)
    if not name:
        return no_update
    return None if name == cur else name      # a second click on the same country clears the selection


@app.callback(Output("cen-detail", "children"), Input("cen-sel", "data"), Input("cen-scope", "value"), *FILTER_INPUTS)
def census_detail(sel, scope, *a):
    if not sel:
        return html.Span("Tip: click a country on the map or a bar to highlight it everywhere in this tab.", className="cen-tip")
    r = CENSUS[CENSUS["country"] == sel]
    if r.empty:
        return ""
    r = r.iloc[0]
    d = filtered(*a)
    if scope == "ww":
        d = d[d["strand"] == "Wastewater treatment"]
    lc = C.literature_counts(d, CENSUS).set_index("country")
    fmt = lambda v, u="": "n.a." if pd.isna(v) else (f"{v:,.1f}%" if u == "%" else f"{v:,.0f}")
    items = [("Decentralised systems", fmt(r["dec_systems"])), ("PE served", fmt(r["dec_pe"])), ("IAS", fmt(r["ias_systems"])),
             ("Small plants < 2,000 PE", fmt(r["small_plants"])), ("% IAS load", fmt(r["pct_ias_load"], "%")),
             ("% reuse", fmt(r["pct_reuse"], "%")), ("Literature cases", fmt(lc.at[sel, "cases"])),
             ("Literature studies", fmt(lc.at[sel, "studies"]))]
    return html.Div([html.B(sel), html.Span(f" · data basis: {r['basis']}", className="cen-basis")] +
                    [html.Span([html.Small(k), html.Strong(v)], className="cen-chip") for k, v in items], className="cen-detail-in")


CAP = {"lt2000": ("small_plants", "small collective plants < 2,000 PE"),
       "lt1000": ("plants_lt1000", "small collective plants < 1,000 PE"),
       "1000_2000": ("plants_1000_2000", "small collective plants 1,000–2,000 PE")}


@app.callback(Output("cen-cap-kpi", "children"), Output("cen-ind", "value"), Input("cen-cap", "value"))
def census_capacity(cap):
    """capacity filter: KPI + map/ranking switched to the plants of the chosen capacity class"""
    col, lab = CAP.get(cap or "lt2000", CAP["lt2000"])
    return kpi(f"{CENSUS[col].sum():,.0f}", lab), col


@app.callback(Output("g-cen-map", "figure"), Output("g-cen-rank", "figure"), Input("cen-ind", "value"), Input("cen-log", "value"),
              Input("cen-sel", "data"))
def census_map(ind, log, sel):
    lab, unit, fmt = C.INDICATORS[ind]
    use_log = bool(log) and unit != "%"
    return (F.fig_census_map(CENSUS, ind, lab, unit, fmt, log=use_log, selected=sel),
            nt(F.fig_census_rank(CENSUS, ind, lab, unit, fmt, log=use_log, selected=sel)))


@app.callback(Output("cen-insight", "children"), Output("g-cen-bubble", "figure"), Output("g-cen-gap", "figure"),
              Output("g-cen-size", "figure"), Output("g-cen-perf", "figure"), Input("cen-scope", "value"), Input("cen-sel", "data"),
              *FILTER_INPUTS)
def census_vs_lit(scope, sel, *a):
    d = filtered(*a)
    if scope == "ww":
        d = d[d["strand"] == "Wastewater treatment"]
    lc = C.literature_counts(d, CENSUS)
    lab = "wastewater strand" if scope == "ww" else "all strands"
    x = lc[lc["dec_systems"] > 0]
    under = x[(x["dec_systems"] >= x["dec_systems"].median()) & (x["cases"] <= x["cases"].median())]
    under = under.sort_values("dec_systems", ascending=False)
    none = x[x["cases"] == 0].sort_values("dec_systems", ascending=False)
    txt = dcc.Markdown(
        f"**{int(lc['cases'].sum())} literature cases** ({lab}, current filters) are located in the {len(CENSUS)} census countries. "
        + (f"Countries with many decentralised systems but little literature: "
           + ", ".join(f"**{r.country}** ({r.dec_systems / 1e3:,.0f}k systems, {int(r.cases)} case{'' if int(r.cases) == 1 else 's'})" for r in under.head(5).itertuples())
           + ". " if len(under) else "")
        + (f"No literature case at all for {len(none)} countries, e.g. " + ", ".join(none["country"].head(6)) + "." if len(none) else ""))
    return (txt, nt(F.fig_census_vs_lit(lc, lab, selected=sel)), F.fig_census_gap_map(lc, selected=sel), nt(F.fig_size_classes(CENSUS)),
            nt(F.fig_perf_by_size(PERF, M.ipl_removal(IPL, PAR, d))))


@app.callback(Output("st-kpis", "children"), Output("g-st-types", "figure"), Output("g-st-scale", "figure"),
              Output("g-st-trl", "figure"), Output("g-st-app", "figure"), Output("g-st-cc", "figure"),
              Output("g-st-heat", "figure"), *FILTER_INPUTS)
def strands(*a):
    d = filtered(*a)
    if d.empty:
        e = F.empty()
        return [kpi("0", "cases")], e, e, e, e, e, e
    k = []
    for st in SCHEME["strand"]["items"]:
        s_ = d[d["strand"] == st]
        k.append(kpi(f"{s_['study_id'].nunique()} / {len(s_)}", f"{st.lower()} · studies / cases"))
    k.append(kpi(f"{(d['config'] == 'Decentralised').mean() * 100:.0f}%", "decentralised"))
    k.append(kpi(d[d["iso"].map(len) > 0].explode("iso")["iso"].nunique(), "countries"))
    return (k, nt(F.fig_strand_types(d)), nt(F.fig_strand_kpi_bars(d, "scale")), nt(F.fig_strand_kpi_bars(d, "trl_class")),
            nt(F.fig_strand_kpi_bars(d, "application")), nt(F.fig_strand_kpi_bars(d, "crosscut")),
            nt(F.fig_heatmap(d, "system_type", "application", "count")))


@app.callback(Output("ipl-kpis", "children"), *[Output(f"g-ipl-{k}", "figure") for k in M.BLOCKS], Output("g-ipl-rem", "figure"),
              Input("ipl-prim", "value"), Input("ipl-eu", "value"), *FILTER_INPUTS)
def ipl_compare(prim, eu, *a):
    d = filtered(*a)
    if prim == "prim":
        d = d[d["study_type"] != "Review"]
    if eu:
        d = d[d["region"] == "Europe"]
    lab = f"Literature ({len(d)} cases)"
    figs = [nt(F.fig_ipl_compare(M.ipl_rows(IPL, d, b), lab)) for b in M.BLOCKS]
    k = [kpi(len(IPL), "SOLUCIR IPLs (coded)"), kpi(len(d), "literature cases compared"),
         kpi(d["study_id"].nunique(), "literature studies"),
         kpi(f"{(pd.to_numeric(IPL.get('TRL'), errors='coerce') >= 7).mean() * 100:.0f}%" if len(IPL) else "-", "IPLs at TRL 7-9"),
         kpi(f"{(d['trl'] >= 7).sum() / max(d['trl'].notna().sum(), 1) * 100:.0f}%", "literature at TRL 7-9")]
    return (k, *figs, nt(F.fig_ipl_removal(M.ipl_removal(IPL, PAR, d))))



@app.callback(Output("pm-map", "figure"), Output("pm-kpis", "children"), Output("pm-regions", "data"),
              Output("pm-legend", "children"),
              Input("pm-layers", "value"), Input("pm-view", "value"), Input("pm-status", "value"),
              Input("pm-loc", "value"), Input("pm-nd", "value"), *FILTER_INPUTS)
def plantmaps(layers, view, status, loc, nd, *a):
    d = filtered(*a)
    nd = bool(nd)
    fig = F.fig_plant_map(d, layers, loc, status, nd, view)
    S = F.overlay_summary(d, loc, status, nd)
    pe = f"{S['people']:,.0f}" if S["people_n"] else "n.r."
    eu_pe = f"{S['eu_people']:,.0f}" if S["eu_people_n"] else "n.r."
    kp = [kpi(S["n_dec"], "decentralised plants mapped"), kpi(S["n_reuse"], "plants with water reuse mapped"),
          kpi(S["n_both"], "decentralised + reuse (overlay)"),
          kpi(pe, f"people served / PE (stated for {S['people_n']} of {S['n_both']})"),
          kpi(S["eu_n"], f"of these in Europe ({len(S['eu_regions'])} regions)"),
          kpi(eu_pe, f"people served in Europe (stated for {S['eu_people_n']})")]
    leg = [html.Span([html.I(style={"background": F.PLANT_PALETTE[k]}), lab], className="pm-key")
           for k, lab in (("all", "all plants"), ("dec", "decentralised"), ("reuse", "water reuse (ring)"),
                          ("both", "decentralised + reuse"))]
    reg = S["eu_regions"].copy()
    reg["people"] = reg["people"].where(reg["with_people"] > 0)
    return fig, kp, reg.to_dict("records"), leg


@app.callback(Output("g-trlfam", "figure"), Output("g-trlby", "figure"), Input("tb-by", "value"), *FILTER_INPUTS)
def trlviews(by, *a):
    d = filtered(*a)
    return F.fig_trl_families(d), F.fig_trl_by(d, by)


@app.callback(Output("cmp-kpis", "children"), Output("g-cmp", "figure"), Output("g-cmp-trl", "figure"),
              Output("g-cmp-gaps", "figure"), Output("g-cmp-fam", "figure"), *FILTER_INPUTS)
def compare(*a):
    d = filtered(*a)
    d2 = d[d["config"].isin(["Centralised", "Decentralised"])]
    k = []
    for cfg in ["Centralised", "Decentralised"]:
        s = d2[d2["config"] == cfg]
        t = s["trl"].dropna()
        k += [kpi(len(s), f"{cfg.lower()} cases"), kpi(f"{t.mean():.1f}" if len(t) else "-", f"mean TRL · {cfg.lower()}")]
    k.append(kpi((d["config"] == "Not determined").sum(), "configuration not determined"))
    fam = F.fig_heatmap(d2, "families", "config", "row") if len(d2) else F.empty()
    return k, F.fig_config_compare(d2), F.fig_trl_by(d2, "config"), F.fig_stated_gaps(d2, "config"), fam


@app.callback(Output("q-text", "children"), Output("g-q", "figure"), Input("q-sel", "value"), *FILTER_INPUTS)
def answer(q, *a):
    d = filtered(*a)
    if d.empty:
        return "No cases match the current selection.", F.empty()
    fn = {k: f for k, _, f in QUESTIONS}[q]
    txt, fig = fn(d, PAR)
    return txt, fig if fig is not None else F.empty("")


def table_frame(d):
    t = d.copy()
    t["ref"] = t["authors"].str.split(";").str[0].str.split(",").str[0] + " et al. (" + t["year"].fillna(0).astype(int).astype(str) + ")"
    t["source_s"] = t["source"].map("; ".join)
    t["systype_s"] = t["system_type"].map("; ".join)
    t["application_s"] = t["application"].map("; ".join)
    t["link"] = t["doi"].map(lambda u: f"[link]({u})" if u.startswith("http") else (f"[doi](https://doi.org/{u})" if u.startswith("10.") else ""))
    t["trl"] = t["trl"].map(lambda x: "" if pd.isna(x) else int(x))
    t["title"] = t["title"].str.slice(0, 140)
    return t


@app.callback(Output("tbl", "data"), *FILTER_INPUTS)
def table(*a):
    t = table_frame(filtered(*a))
    return t[["case_id", "ref", "title", "strand", "systype_s", "country", "config", "source_s", "treatment", "trl", "application_s",
              "link"]].to_dict("records")


@app.callback(Output("dl", "data"), Input("dl-btn", "n_clicks"), *[State(i.component_id, i.component_property) for i in FILTER_INPUTS],
              prevent_initial_call=True)
def download(_, *a):
    t = filtered(*a).copy()
    for c in ["system_type", "source", "source_detail", "families", "digital", "application", "crosscut", "gaps", "iso", "gap_open",
              "gap_strong"]:
        t[c] = t[c].map("; ".join)
    return dcc.send_data_frame(t.to_csv, "solucir_selection.csv", index=False)



# ---------------------------------------------------------------------------- wastewater review (68 studies)
REV, REV_TYP, REV_ASP = RV.load()


def _opts(vals, short=False):
    return [{"label": " " + (RV.short(v, 60) if short else v), "value": v} for v in vals]


def review_layout():
    if REV.empty:
        return card("Wastewater review", html.P("Sheets Literature_database / Study_classification not found in "
                                                "data/Decentralised_WWT_Europe_results.xlsx."))
    y0, y1 = int(REV["Year"].min()), int(REV["Year"].max())
    ctry = sorted(c for c in REV["countries"].explode().unique() if c != "Not reported") + ["Not reported"]
    return html.Div([
        card("Filters · wastewater literature review", html.Div([
            html.Div([html.Label("System typology (type of water)"),
                      dcc.Checklist(id="rv-typ", options=_opts(REV_TYP), value=[], className="rv-check")], className="rv-col"),
            html.Div([html.Label("Assessed aspect"),
                      dcc.Checklist(id="rv-asp", options=_opts(REV_ASP, True), value=[], className="rv-check")], className="rv-col"),
            html.Div([html.Label("Relevance"),
                      dcc.Checklist(id="rv-rel", options=_opts(sorted(REV["Relevance"].unique())), value=[], className="rv-check"),
                      html.Label("Combine the selected boxes", style={"marginTop": "12px"}),
                      dcc.RadioItems(id="rv-mode", options=[{"label": " any of them (OR)", "value": "any"},
                                                            {"label": " all of them (AND)", "value": "all"}],
                                     value="any", className="rv-check"),
                      html.Label("Country", style={"marginTop": "12px"}),
                      dcc.Dropdown(id="rv-ctry", options=[{"label": c, "value": c} for c in ctry], multi=True,
                                   placeholder="All countries"),
                      html.Button("Clear filters", id="rv-clear", n_clicks=0, className="btn ghost",
                                  style={"marginTop": "12px"})], className="rv-col"),
            html.Div([html.Label("Publication year"),
                      dcc.RangeSlider(id="rv-years", min=y0, max=y1, step=1, value=[y0, y1],
                                      marks={y: str(y) for y in range(y0 - y0 % 5 + 5, y1 + 1, 5)},
                                      tooltip={"placement": "bottom"})], className="rv-years"),
        ], className="rv-filters"),
             "Studies classified in the review workbook (sheet Study_classification: 1 = topic present). A study can belong "
             "to several typologies and aspects. Click a cell of the bubble chart or heat map to filter on it."),
        html.Div(id="rv-kpis", className="kpis"),
        html.Div([card("Figure 2 · Decentralised systems by type of water treated", graph("rv-g-typ")),
                  card("Aspects assessed in the selected studies", graph("rv-g-asp"))], className="grid2"),
        html.Div([card("Figure 3 · Literature gaps: typology × assessed aspect", graph("rv-g-bub"),
                       "Bubble = number of studies; magenta = gap (no study)."),
                  card("Figure 4 · Gap heat map: share of studies per typology assessing each aspect", graph("rv-g-heat"),
                       "% of the studies of each typology (column).")], className="grid2"),
        html.Div([card("Studies by publication year", graph("rv-g-yr")),
                  card("Countries (where reported)", graph("rv-g-ctry"),
                       "Country taken from the extraction fields; most studies do not report it.")], className="grid2"),
        card("Studies", dash_table.DataTable(
            id="rv-tbl", page_size=15, sort_action="native", filter_action="native",
            columns=[{"name": n, "id": c, "presentation": "markdown"} if c == "doi" else {"name": n, "id": c}
                     for c, n in [("Year", "Year"), ("Title", "Title"), ("Authors", "Authors"), ("Journal", "Journal"),
                                  ("Relevance", "Relevance"), ("typ", "Typologies"), ("asp", "Aspects"),
                                  ("ctry", "Country"), ("doi", "DOI")]],
            style_table={"overflowX": "auto"},
            style_cell={"fontFamily": F.FONT, "fontSize": 12, "textAlign": "left", "padding": "6px 8px",
                        "whiteSpace": "normal", "height": "auto", "maxWidth": 340, "border": "1px solid #e6e9ed"},
            style_header={"backgroundColor": "#f3f5f7", "fontWeight": 600, "color": "#1f2933"},
            style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"}])),
    ])


@app.callback(Output("rv-typ", "value"), Output("rv-asp", "value"), Output("rv-rel", "value"),
              Output("rv-ctry", "value"), Output("rv-years", "value"),
              Input("rv-clear", "n_clicks"), Input("rv-g-bub", "clickData"), Input("rv-g-heat", "clickData"),
              State("rv-typ", "value"), State("rv-asp", "value"), prevent_initial_call=True)
def rv_set(_n, bub, heat, typ, asp):
    t = ctx.triggered_id
    if t == "rv-clear":
        return [], [], [], [], [int(REV["Year"].min()), int(REV["Year"].max())]
    cd = bub if t == "rv-g-bub" else heat
    if not cd:
        return (no_update,) * 5
    pt = cd["points"][0]
    if t == "rv-g-bub":
        ti, ai = int(pt["x"]), int(pt["y"])
    else:
        ti = [RV.short(x, 22) for x in REV_TYP].index(pt["x"])
        ai = [RV.short(x, 40) for x in REV_ASP].index(pt["y"])
    return [REV_TYP[ti]], [REV_ASP[ai]], no_update, no_update, no_update


@app.callback(Output("rv-kpis", "children"), Output("rv-g-typ", "figure"), Output("rv-g-asp", "figure"),
              Output("rv-g-bub", "figure"), Output("rv-g-heat", "figure"), Output("rv-g-yr", "figure"),
              Output("rv-g-ctry", "figure"), Output("rv-tbl", "data"),
              Input("rv-typ", "value"), Input("rv-asp", "value"), Input("rv-rel", "value"), Input("rv-ctry", "value"),
              Input("rv-years", "value"), Input("rv-mode", "value"))
def rv_update(typ, asp, rel, ctry, years, mode):
    d = RV.filt(REV, typ, asp, rel, ctry, years, mode or "any")
    gaps = sum(1 for t in REV_TYP for a in REV_ASP if len(d[d[t] == 1]) and d[d[t] == 1][a].sum() == 0)
    kp = [kpi(len(d), f"of {len(REV)} studies selected"),
          kpi(int((d["Relevance"] == "Highly Relevant").sum()), "highly relevant"),
          kpi(f"{int(d['Year'].min())}–{int(d['Year'].max())}" if len(d) else "–", "publication years"),
          kpi(gaps, "typology × aspect gaps (0 studies)")]
    rows = [{"Year": int(r["Year"]) if pd.notna(r["Year"]) else "", "Title": r["Title"],
             "Authors": str(r.get("Authors") or "")[:120], "Journal": "" if pd.isna(r.get("Journal")) else r.get("Journal"),
             "Relevance": r["Relevance"], "typ": "; ".join(r["typologies"]), "asp": "; ".join(r["aspects"]),
             "ctry": ", ".join(r["countries"]),
             "doi": f"[{r['DOI']}](https://doi.org/{r['DOI']})" if isinstance(r.get("DOI"), str) else ""}
            for _, r in d.sort_values("Year", ascending=False).iterrows()]
    return (kp, RV.fig_typologies(d, REV_TYP), RV.fig_aspects(d, REV_ASP), RV.fig_bubble(d, REV_TYP, REV_ASP),
            RV.fig_heat(d, REV_TYP, REV_ASP), RV.fig_years(d), RV.fig_countries(d), rows)

if __name__ == "__main__":
    app.run(debug=False, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8050)))
