"""SOLUCIR app – combined view (IPLs + literature) at /combined/.
Reuses the data and figures of the two other views (app.py = literature, app_solucir.py = IPLs) and puts them
side by side on the common SOLUCIR first-level framework."""
import pandas as pd
import plotly.graph_objects as go
from dash import ALL, Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update

import app as LIT  # literature view (data, figures)
import app_solucir as IPA  # IPL view (data, figures)
import chat_ai as AI
import figures as F
import framework as FW
import methodology as M
import shared as SH
from chat_ai import Index

DATA, IPLQ, QA = LIT.DATA, IPA.IPL, IPA.QA          # literature cases, IPL questionnaire table, answers
IPL_LIT = LIT.IPL                                   # IPL table coded like the literature (methodology.load_ipl)
TEAL, CYAN, BLUE, PURPLE, MAGENTA = "#13B5A7", "#21A0C3", "#4479BF", "#7A5DC7", "#C651BF"
C_IPL, C_LIT = TEAL, PURPLE
STEPS = FW.FRAMEWORK
CH = pd.read_csv(FW.__file__.replace("framework.py", "data/challenges_comparison.csv"))


def lit_scope(scope):
    d = DATA
    if scope in ("eu", "eu_prim"):
        d = d[d["region"] == "Europe"]
    if scope == "eu_prim":
        d = d[d["study_type"] != "Review"]
    return d


def fw_filter(d, store):
    for k, vals in (store or {}).items():
        if vals and k in d:
            d = d.loc[d[k].map(lambda v: bool(set(vals) & set(v))).astype(bool)]
    return d


def item(key, v):
    return html.Button([html.Span(v, className="item-label"),
                        html.Span([html.Span("", id={"type": "c-ipl", "dim": key, "value": v}, className="cnt-ipl"),
                                   html.Span("", id={"type": "c-lit", "dim": key, "value": v}, className="cnt-lit")],
                                  className="cnt-pair")],
                       id={"type": "scheme", "dim": key, "value": v}, n_clicks=0, className=f"item item-{key} item-dual",
                       title=f"Filter: {v}")


def box(key):
    b = FW.BOX[key]
    return html.Div([html.Div([html.Span(b["num"], className="fw-num"), html.Span(b["label"], className="fw-lab")],
                              className=f"fw-head fw-head-{b['group']}"),
                     html.Div([item(key, v) for v in b["items"]], className="fw-items")],
                    className=f"fw-box fw-{b['group']}")


scheme = html.Div([
    html.Div([html.Span("■", style={"color": C_IPL}), " IPLs   ", html.Span("■", style={"color": C_LIT}),
              " literature cases  ·  click an item to filter both datasets"], className="fw-title"),
    html.Div([
        html.Div([html.Div("INPUT", className="fw-colhead"), box("fw_1a"), box("fw_1b")], className="fw-col"),
        html.Div("→", className="arrow"),
        html.Div([html.Div([html.Span("3", className="fw-num"), "Digitalisation"], className="fw-dighead"),
                  html.Div([item("fw_3", v) for v in FW.BOX["fw_3"]["items"]], className="fw-items fw-digitems"),
                  html.Div([box("fw_2a"), box("fw_2c"), box("fw_2b"), box("fw_2d")], className="fw-grid")],
                 className="fw-digital"),
        html.Div("→", className="arrow"),
        html.Div([html.Div("OUTPUT", className="fw-colhead"), box("fw_4a"), box("fw_4c"), box("fw_4d")], className="fw-col"),
    ], className="fw-row"),
], className="scheme")

TABS = [("fw", "Framework: IPLs vs literature"), ("challenges", "Challenges by module"), ("profile", "Profile & maturity"),
        ("perf", "Performance"), ("map", "Map"), ("ai", "Ask the data (AI)"), ("about", "How the data are combined")]

app = Dash(__name__, **SH.dash_kwargs("combined"), title="SOLUCIR · IPLs and literature", suppress_callback_exceptions=True,
           external_stylesheets=["https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&"
                                 "family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap"])

_AI = {}


def ai_index():
    if "i" not in _AI:
        a, b = LIT.ai_index(), IPA.ai_index()
        _AI["i"] = Index(a.docs + b.docs, a.overview + "\n" + b.overview)
    return _AI["i"]


AI.register(app, ai_index, "SOLUCIR combined explorer (IPLs and literature)", "both")

app.layout = html.Div([
    SH.nav("combined"),
    dcc.Store(id="filters", data={}),
    dcc.Store(id="ai-store", data=[], storage_type="session"),
    html.Header([html.Div([html.H1("SOLUCIR · IPLs and literature combined"),
                           html.P(f"{len(IPLQ)} SOLUCIR pilot plants (questionnaires) · {DATA['study_id'].nunique()} studies / "
                                  f"{len(DATA)} cases of the literature database · same framework and coding")]),
                 html.Div(id="status", className="status")], className="top"),
    html.Div([scheme, html.Div([html.Div(id="chips", className="chips"),
                                html.Button("Clear selection", id="clear", n_clicks=0, className="btn ghost")],
                               className="chip-row")], className="scheme-wrap"),
    html.Div([html.Label("Literature cases"),
              dcc.RadioItems(id="scope", value="eu_prim", inline=True, className="chk",
                             options=[{"label": " Europe, primary studies", "value": "eu_prim"},
                                      {"label": " Europe, all", "value": "eu"}, {"label": " all cases", "value": "all"}])],
             className="local card"),
    dcc.Tabs(id="tabs", value="fw", className="tabs",
             children=[dcc.Tab(label=l, value=v, className="tab", selected_className="tab-sel") for v, l in TABS]),
    html.Div(id="tab-body", className="body"),
    html.Footer("Both datasets are coded into the SOLUCIR first-level framework: IPLs from the questionnaire answers, "
                "literature cases from the database fields that mirror the questionnaire.", className="foot"),
], className="page")


def card(title, body, note=None):
    return html.Div([html.H3(title), body, html.P(note, className="note") if note else None], className="card")


def graph(i, **kw):
    return dcc.Loading(dcc.Graph(id=i, config={"displaylogo": False, "toImageButtonOptions": {"scale": 3}}, **kw),
                       type="dot", color=TEAL)


def kpi(v, lab):
    return html.Div([html.Div(str(v), className="kpi-v"), html.Div(lab, className="kpi-l")], className="kpi")


# ---------------------------------------------------------------------------- scheme state
@app.callback(Output("filters", "data"), Input({"type": "scheme", "dim": ALL, "value": ALL}, "n_clicks"),
              Input("clear", "n_clicks"), State("filters", "data"), prevent_initial_call=True)
def toggle(_n, _c, store):
    t = ctx.triggered_id
    if t == "clear":
        return {}
    if not isinstance(t, dict) or not ctx.triggered[0]["value"]:
        return no_update
    store = dict(store or {})
    vals = list(store.get(t["dim"], []))
    vals.remove(t["value"]) if t["value"] in vals else vals.append(t["value"])
    store[t["dim"]] = vals
    return {k: v for k, v in store.items() if v}


@app.callback(Output({"type": "c-ipl", "dim": ALL, "value": ALL}, "children"),
              Output({"type": "c-lit", "dim": ALL, "value": ALL}, "children"),
              Output({"type": "scheme", "dim": ALL, "value": ALL}, "className"),
              Output("chips", "children"), Output("status", "children"),
              Input("filters", "data"), Input("scope", "value"))
def scheme_state(store, scope):
    di, dl = fw_filter(IPLQ, store), fw_filter(lit_scope(scope), store)
    ids = [o["id"] for o in ctx.outputs_list[0]]
    ci = [str(int(di[i["dim"]].map(lambda v, x=i["value"]: x in v).sum())) for i in ids]
    cl = [str(int(dl[i["dim"]].map(lambda v, x=i["value"]: x in v).sum())) for i in ids]
    cls = [f"item item-{i['dim']} item-dual" + (" active" if i["value"] in (store or {}).get(i["dim"], []) else "")
           for i in ids]
    chips = [html.Span(f"{FW.BOX[k]['num']} {v}", className="chip") for k, vs in (store or {}).items() for v in vs]
    st = [html.B(len(di)), " IPLs · ", html.B(len(dl)), " literature cases selected"]
    return ci, cl, cls, chips, st


# ---------------------------------------------------------------------------- figures
def fig_framework(di, dl):
    ys, xi, xl, ni, nl, steps = [], [], [], [], [], []
    for b in STEPS:
        for it in b["items"]:
            a = int(di[b["key"]].map(lambda v: it in v).sum())
            c = int(dl[b["key"]].map(lambda v: it in v).sum())
            ys.append(f"{b['num']} · {it}")
            xi.append(a / max(len(di), 1) * 100); xl.append(c / max(len(dl), 1) * 100)
            ni.append(a); nl.append(c); steps.append(b["label"])
    ys, xi, xl, ni, nl, steps = ys[::-1], xi[::-1], xl[::-1], ni[::-1], nl[::-1], steps[::-1]
    fig = go.Figure()
    fig.add_bar(y=ys, x=xl, orientation="h", name=f"Literature ({len(dl)} cases)", marker=dict(color=C_LIT, cornerradius=3),
                customdata=list(zip(nl, steps)), hovertemplate="%{customdata[1]}<br>%{y}: %{x:.0f}% (%{customdata[0]} cases)<extra></extra>")
    fig.add_bar(y=ys, x=xi, orientation="h", name=f"IPLs ({len(di)})", marker=dict(color=C_IPL, cornerradius=3),
                customdata=list(zip(ni, steps)), hovertemplate="%{customdata[1]}<br>%{y}: %{x:.0f}% (%{customdata[0]} IPLs)<extra></extra>")
    fig.update_layout(barmode="group", height=max(500, 22 * len(ys)), bargap=0.25, bargroupgap=0.05,
                      font=dict(family=F.FONT, size=12), plot_bgcolor="white", paper_bgcolor="white",
                      margin=dict(l=10, r=20, t=30, b=10), legend=dict(orientation="h", y=1.02, x=0, traceorder="reversed"))
    fig.update_xaxes(title="% of IPLs / of literature cases", ticksuffix="%", gridcolor="#eef1f4", rangemode="tozero")
    return fig


def fig_diff(di, dl):
    rows = []
    for b in STEPS:
        for it in b["items"]:
            pi = di[b["key"]].map(lambda v: it in v).mean() * 100 if len(di) else 0
            pl = dl[b["key"]].map(lambda v: it in v).mean() * 100 if len(dl) else 0
            rows.append((f"{b['num']} · {it}", pi - pl))
    rows = sorted(rows, key=lambda r: r[1])
    fig = go.Figure(go.Bar(y=[r[0] for r in rows], x=[r[1] for r in rows], orientation="h",
                           marker=dict(color=[C_IPL if r[1] > 0 else C_LIT for r in rows], cornerradius=3),
                           hovertemplate="%{y}: %{x:+.0f} pp<extra></extra>"))
    fig.update_layout(height=max(500, 18 * len(rows)), font=dict(family=F.FONT, size=12), plot_bgcolor="white",
                      paper_bgcolor="white", margin=dict(l=10, r=20, t=10, b=10))
    fig.update_xaxes(title="IPLs minus literature (percentage points)", ticksuffix=" pp", gridcolor="#eef1f4", zeroline=True,
                     zerolinecolor="#9aa5b1")
    return fig


def fig_challenges():
    c = CH.copy()
    c["lab"] = c["module"].astype(str) + " · " + c["theme"].astype(str)
    c = c.iloc[::-1]
    fig = go.Figure()
    for col, name, colr in [("lit_pct", "All literature", "#C3B5EA"), ("eu_pct", "European literature", C_LIT),
                            ("ipl_pct", "IPLs", C_IPL)]:
        fig.add_bar(y=c["lab"], x=c[col], orientation="h", name=name, marker=dict(color=colr, cornerradius=3),
                    hovertemplate="%{y}: %{x:.0f}%<extra>" + name + "</extra>")
    fig.update_layout(barmode="group", height=760, font=dict(family=F.FONT, size=12), plot_bgcolor="white",
                      paper_bgcolor="white", margin=dict(l=10, r=20, t=30, b=10),
                      legend=dict(orientation="h", y=1.03, x=0, traceorder="reversed"))
    fig.update_xaxes(title="% of IPLs / studies reporting the challenge", ticksuffix="%", gridcolor="#eef1f4")
    return fig


def fig_ch_diff():
    c = CH.sort_values("diff")
    fig = go.Figure(go.Bar(y=c["theme"], x=c["diff"], orientation="h",
                           marker=dict(color=[C_IPL if v > 0 else C_LIT for v in c["diff"]], cornerradius=3),
                           hovertemplate="%{y}: %{x:+.0f} pp<extra></extra>"))
    fig.add_vrect(x0=-10, x1=10, fillcolor="#f1f3f5", line_width=0, layer="below")
    fig.update_layout(height=600, font=dict(family=F.FONT, size=12), plot_bgcolor="white", paper_bgcolor="white",
                      margin=dict(l=10, r=20, t=10, b=10))
    fig.update_xaxes(title="IPLs minus European literature (pp); grey band = similar (±10 pp)", ticksuffix=" pp",
                     gridcolor="#eef1f4")
    return fig


def fig_map(di, dl):
    fig = go.Figure()
    g = dl.dropna(subset=["lat", "lon"])
    fig.add_scattergeo(lat=g["lat"], lon=g["lon"], mode="markers", name=f"Literature cases ({len(g)} located)",
                       marker=dict(size=7, color=C_LIT, opacity=0.6, line=dict(width=0.5, color="white")),
                       text=g["case_id"] + " · " + g["title"].astype(str).str[:70], hoverinfo="text")
    h = di.dropna(subset=["lat", "lon"]) if "lat" in di else di.iloc[:0]
    fig.add_scattergeo(lat=h["lat"], lon=h["lon"], mode="markers+text", name=f"SOLUCIR IPLs ({len(h)})",
                       text=h["ipl"], textposition="top center", textfont=dict(size=10, color="#0d8a7f"),
                       marker=dict(size=13, color=C_IPL, symbol="diamond", line=dict(width=1.2, color="white")),
                       hovertext=h["ipl"] + " · " + h["city"].astype(str), hoverinfo="text")
    fig.update_geos(scope="europe", projection_type="natural earth", showcountries=True, countrycolor="#d5dbe1",
                    showland=True, landcolor="#f7f8fa", lataxis_range=[34, 66], lonaxis_range=[-12, 35])
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=10, b=0), font=dict(family=F.FONT),
                      legend=dict(orientation="h", y=1.02, x=0))
    return fig


# ---------------------------------------------------------------------------- tabs
@app.callback(Output("tab-body", "children"), Input("tabs", "value"))
def tab_content(tab):
    if tab == "fw":
        return html.Div([html.Div(id="fw-kpis", className="kpis"), html.Div(id="fw-ipl-list", className="ipl-list"),
                         html.Div([card("Share of IPLs and of literature cases in each item of the framework", graph("g-fw"),
                                        "IPLs coded from the questionnaire answers, literature cases from the database fields "
                                        "(same items). A case or IPL can have several items in each step."),
                                   card("Difference IPLs – literature", graph("g-fw-diff"),
                                        "Positive = more frequent in the IPLs. With 19 IPLs one IPL = 5.3 pp.")],
                                  className="grid2")])
    if tab == "challenges":
        return html.Div([card("Main challenges by module: IPLs vs literature", graph("g-ch", figure=fig_challenges()),
                              "Same 18-theme coding frame for the IPL questionnaires (manual coding, 19 IPLs) and the "
                              "literature (rule-based coding; Europe n = 92, all n = 240 studies reporting challenges). "
                              "Not affected by the filters."),
                         card("Difference between IPLs and European literature", graph("g-ch-diff", figure=fig_ch_diff()))])
    if tab == "profile":
        return html.Div([html.Div(id="pr-kpis", className="kpis"), html.Div(id="pr-ipl-list", className="ipl-list")] +
                        [html.Div([card(lab, graph(f"g-pr-{k}")) for k, lab in list(M.BLOCKS.items())[i:i + 2]],
                                  className="grid2") for i in range(0, len(M.BLOCKS), 2)])
    if tab == "perf":
        return card("Removal efficiencies: median of the IPLs vs literature", graph("g-perf"),
                    "One value per case (median of its reported removals). Magenta mark = value of the literature review.")
    if tab == "map":
        return card("SOLUCIR IPLs and literature cases", graph("g-map"),
                    "Literature cases located from the city / site reported in the database (about 60% of the cases).")
    if tab == "ai":
        return AI.layout("both")
    return card("How the two datasets are combined", dcc.Markdown(
        "1. **Common framework.** Both datasets are described with the SOLUCIR first-level framework: input (1a, 1b), "
        "treatments (2a water, 2b devices, 2c biomass, 2d sludge), digitalisation (3) and outputs (4a water, 4c solid, "
        "4d sludge).\n"
        "2. **IPLs.** The items of each step are coded from the answers of the questionnaire (e.g. Q.12 input type, Q.15 "
        "treatment, Q.36 use of the water); see the *Framework & questionnaire* tab of the IPL view.\n"
        "3. **Literature.** The 87 fields of the literature database mirror the questionnaire questions; the same items are "
        "coded from the type of water treated, the treatment train and technology families, the digital tools, the uses of "
        "the recovered resources and the sludge and waste streams.\n"
        "4. **Comparison.** Shares are calculated over the selected IPLs and literature cases; by default the literature "
        "is restricted to European primary studies (no reviews), which are the most comparable to the pilots.\n"
        "5. **Challenges.** Challenges reported in the questionnaires and in the literature are coded with the same 18 "
        "themes; shares are calculated over the IPLs / studies that report at least one challenge.\n\n"
        "Items coded from free text (devices, biomass, sludge and solid outputs) are indicative and should be checked "
        "case by case."))


def ipl_list(di):
    """names of the IPLs in the current selection (so a filtered result can be identified)"""
    if di.empty:
        return html.Div("No IPL matches the selected items.", className="ipl-list-empty")
    def nm(r):
        place = ", ".join(str(x) for x in (r.get("city"), r.get("country")) if pd.notna(x) and str(x) not in ("", "No answer"))
        return f"{r['ipl']} – {place}" + (f" ({r['partner']})" if pd.notna(r.get("partner")) and str(r.get("partner")) else "")
    return html.Div([html.B(f"IPLs in the selection ({len(di)}): ")] +
                    [html.Span(nm(r), className="ipl-chip", title=str(r.get("description") or "")[:400])
                     for _, r in di.sort_values("num").iterrows()])


@app.callback(Output("fw-ipl-list", "children"), Input("filters", "data"))
def fw_ipl_list(store):
    return ipl_list(fw_filter(IPLQ, store))


@app.callback(Output("pr-ipl-list", "children"), Input("filters", "data"))
def pr_ipl_list(store):
    return ipl_list(fw_filter(IPLQ, store))


@app.callback(Output("fw-kpis", "children"), Output("g-fw", "figure"), Output("g-fw-diff", "figure"),
              Input("filters", "data"), Input("scope", "value"))
def fw_update(store, scope):
    di, dl = fw_filter(IPLQ, store), fw_filter(lit_scope(scope), store)
    k = [kpi(len(di), "IPLs selected"), kpi(len(dl), "literature cases selected"),
         kpi(dl["study_id"].nunique(), "literature studies"),
         kpi(di["country"].nunique() if "country" in di else "–", "IPL countries")]
    return k, fig_framework(di, dl), fig_diff(di, dl)


def _ipl_lit_rows(store):
    ids = {str(i).replace(" ", "").upper() for i in fw_filter(IPLQ, store)["ipl"]}
    col = "IPL" if "IPL" in IPL_LIT else "ipl"
    return IPL_LIT[IPL_LIT[col].astype(str).str.replace(" ", "").str.upper().isin(ids)]


@app.callback(Output("pr-kpis", "children"), *[Output(f"g-pr-{k}", "figure") for k in M.BLOCKS],
              Input("filters", "data"), Input("scope", "value"))
def profile(store, scope):
    dl = fw_filter(lit_scope(scope), store)
    il = _ipl_lit_rows(store)
    lab = f"Literature ({len(dl)} cases)"
    figs = [F.fig_ipl_compare(M.ipl_rows(il, dl, b), lab) for b in M.BLOCKS]
    k = [kpi(len(il), "IPLs compared"), kpi(len(dl), "literature cases"),
         kpi(f"{(pd.to_numeric(il.get('TRL'), errors='coerce') >= 7).mean() * 100:.0f}%" if len(il) else "–", "IPLs at TRL 7–9"),
         kpi(f"{(dl['trl'] >= 7).sum() / max(dl['trl'].notna().sum(), 1) * 100:.0f}%", "literature at TRL 7–9")]
    return (k, *figs)


@app.callback(Output("g-perf", "figure"), Input("filters", "data"), Input("scope", "value"))
def perf(store, scope):
    return F.fig_ipl_removal(M.ipl_removal(_ipl_lit_rows(store), LIT.PAR, fw_filter(lit_scope(scope), store)))


@app.callback(Output("g-map", "figure"), Input("filters", "data"), Input("scope", "value"))
def mapfig(store, scope):
    return fig_map(fw_filter(IPLQ, store), fw_filter(lit_scope(scope), store))


server = app.server
