"""SOLUCIR app – single entry point.
Starts one web server with a selection screen (/) and three views:
/ipl/ (IPLs only), /literature/ (literature only), /combined/ (IPLs + literature).
Local use:  python main.py  -> http://127.0.0.1:8050
Online:     gunicorn main:server"""
import os

import shared as SH
import app as _lit  # noqa: F401  (registers /literature/)
import app_solucir as _ipl  # noqa: F401  (registers /ipl/)
import app_combined as _comb  # noqa: F401  (registers /combined/)
import feedback as _fb  # noqa: F401  (registers /feedback/)
import downloads as _dl  # noqa: F401  (registers /data/)

server = SH.server
N_IPL, N_STUDIES, N_CASES = len(_ipl.IPL), _lit.DATA["study_id"].nunique(), len(_lit.DATA)

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>SOLUCIR · decentralised water explorer</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap" rel="stylesheet">
<style>
:root{--teal:#13B5A7;--cyan:#21A0C3;--blue:#4479BF;--purple:#7A5DC7;--magenta:#C651BF;--ink:#1f2933;--ink2:#52606d}
*{box-sizing:border-box}body{margin:0;font-family:Inter,Arial,sans-serif;color:var(--ink);background:#f7f8fa}
.wrap{max-width:1120px;margin:0 auto;padding:48px 24px}
h1{font-family:'Source Serif 4',Georgia,serif;font-weight:600;font-size:34px;margin:0 0 8px}
.lead{color:var(--ink2);font-size:16px;margin:0 0 34px;max-width:780px;line-height:1.5}
.bar{height:6px;border-radius:3px;background:linear-gradient(90deg,var(--teal),var(--cyan),var(--blue),var(--purple),var(--magenta));margin-bottom:28px;width:180px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}
a.card{display:flex;flex-direction:column;text-decoration:none;color:inherit;background:#fff;border:1px solid #e3e7ec;border-radius:14px;
padding:26px 24px 22px;transition:box-shadow .15s,transform .15s,border-color .15s;border-top:6px solid var(--c)}
a.card:hover{box-shadow:0 10px 26px rgba(15,23,42,.10);transform:translateY(-2px);border-color:var(--c)}
.tag{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--c)}
.card h2{font-family:'Source Serif 4',Georgia,serif;font-size:24px;margin:8px 0 10px}
.card p{color:var(--ink2);line-height:1.5;font-size:14.5px;margin:0 0 16px;flex:1}
.num{display:flex;gap:18px;margin-bottom:18px}.num b{display:block;font-size:24px;color:var(--c)}.num span{font-size:12px;color:var(--ink2)}
.go{font-weight:600;color:var(--c)}
.rate{display:flex;gap:16px;align-items:center;margin-top:22px;background:#fff;border:1px solid #e3e7ec;border-radius:14px;padding:16px 20px;text-decoration:none;color:var(--ink2);font-size:14px;line-height:1.45}
.rate:hover{border-color:#f5b301;box-shadow:0 6px 18px rgba(15,23,42,.08)}.rate b{color:var(--ink)}.rate .st{font-size:28px;color:#f5b301;letter-spacing:2px}
.foot{margin-top:34px;color:var(--ink2);font-size:13px;line-height:1.5}
@media(max-width:900px){.grid{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<div class="bar"></div>
<h1>SOLUCIR · Decentralised water and wastewater explorer</h1>
<p class="lead">Interactive results of the SOLUCIR questionnaires on the Inspirational Pilots (IPLs) and of the literature review
on decentralised water reuse, wastewater treatment and drinking water supply. Choose what you want to explore.</p>
<div class="grid">
<a class="card" href="/ipl/" style="--c:var(--teal)"><span class="tag">Questionnaires</span><h2>IPLs only</h2>
<p>The SOLUCIR pilot plants: framework and questionnaire, technologies, performance, costs, social aspects, governance,
open answers and map.</p><div class="num"><div><b>{n_ipl}</b><span>IPLs</span></div><div><b>146</b><span>questions</span></div>
<div><b>7</b><span>modules</span></div></div><span class="go">Open ›</span></a>
<a class="card" href="/literature/" style="--c:var(--purple)"><span class="tag">Literature review</span><h2>Literature only</h2>
<p>Case studies of the literature database: strands, flows, patterns, research gaps, maps, official census, technology
and TRL, wastewater review of 68 studies.</p><div class="num"><div><b>{n_studies}</b><span>studies</span></div>
<div><b>{n_cases}</b><span>cases</span></div></div><span class="go">Open ›</span></a>
<a class="card" href="/combined/" style="--c:var(--blue)"><span class="tag">Comparison</span><h2>IPLs + literature</h2>
<p>Both datasets on the same SOLUCIR framework: how the pilots compare with the literature, challenges by module,
profile and maturity, performance and a joint map.</p><div class="num"><div><b>{n_ipl}</b><span>IPLs</span></div>
<div><b>{n_cases}</b><span>cases</span></div></div><span class="go">Open ›</span></a>
</div>
<p class="foot">Each view has an AI assistant (“Ask the data”) that answers questions from the app data only. You can change view at
any time from the bar at the top of the page.</p>
<a class="rate" href="/data/"><span class="st" style="color:#13B5A7">⬇</span><span><b>Download the data</b><br>Merged
database (IPLs + literature on the same framework), literature database and official census, as Excel files.</span></a>
<a class="rate" href="/feedback/"><span class="st">★★★</span><span><b>Rate the application</b><br>Tell us how useful it is and what
we should improve: three-star rating and open comments.</span></a>
</div></body></html>"""


@server.route("/")
def home():
    return PAGE.replace("{n_ipl}", str(N_IPL)).replace("{n_studies}", str(N_STUDIES)).replace("{n_cases}", str(N_CASES))


if __name__ == "__main__":
    server.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8050)), debug=False)
