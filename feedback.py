"""User feedback for the SOLUCIR app: three-star rating + open comment.

Pages
  /feedback/          form (linked from the selection screen and from the bar at the top of every view)
  /feedback/results   summary of all answers (needs ?key=<FEEDBACK_KEY>)

Storage
  - always: data/feedback.csv on the server (lost when Render restarts the free instance)
  - permanent copy (recommended online): one GitHub issue per answer, labelled "feedback", in the repo
    FEEDBACK_REPO (e.g. "moataz/SOLUCIR") using the token GITHUB_TOKEN (fine-grained, "Issues: read and write").
Environment variables: GITHUB_TOKEN, FEEDBACK_REPO, FEEDBACK_KEY (all optional).
"""
import csv
import html
import json
import os
import re
import threading
import urllib.request
from datetime import datetime, timezone

from flask import abort, request

import shared as SH

server = SH.server
CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "feedback.csv")
FIELDS = ["time_utc", "rating", "view", "role", "comment", "name"]
VIEWS = ["Selection screen", "IPLs only", "Literature only", "IPLs + literature", "AI assistant", "Whole application"]
ROLES = ["Researcher", "Practitioner / utility", "Policy maker / public body", "Student", "Other"]
STARS = {1: "Not useful", 2: "Useful", 3: "Very useful"}
_lock = threading.Lock()

STYLE = """<style>
:root{--teal:#13B5A7;--cyan:#21A0C3;--blue:#4479BF;--purple:#7A5DC7;--magenta:#C651BF;--ink:#1f2933;--ink2:#52606d}
*{box-sizing:border-box}body{margin:0;font-family:Inter,Arial,sans-serif;color:var(--ink);background:#f7f8fa}
.wrap{max-width:720px;margin:0 auto;padding:40px 22px}
.bar{height:6px;border-radius:3px;background:linear-gradient(90deg,var(--teal),var(--cyan),var(--blue),var(--purple),var(--magenta));margin-bottom:24px;width:160px}
h1{font-family:'Source Serif 4',Georgia,serif;font-weight:600;font-size:30px;margin:0 0 8px}
.lead{color:var(--ink2);line-height:1.5;margin:0 0 26px}
form,.panel{background:#fff;border:1px solid #e3e7ec;border-radius:14px;padding:26px 24px}
label.q{display:block;font-weight:600;margin:18px 0 8px}label.q:first-child{margin-top:0}
.stars{display:inline-flex;flex-direction:row-reverse;gap:6px}
.stars input{display:none}
.stars label{font-size:44px;line-height:1;color:#d5dbe1;cursor:pointer;transition:color .1s}
.stars input:checked~label,.stars label:hover,.stars label:hover~label{color:#f5b301}
.hint{color:var(--ink2);font-size:13px;margin-top:4px}
select,textarea,input[type=text]{width:100%;font:inherit;padding:10px 12px;border:1px solid #d5dbe1;border-radius:10px;background:#fff}
textarea{min-height:130px;resize:vertical}
button{margin-top:22px;background:var(--teal);color:#fff;border:0;border-radius:999px;padding:11px 26px;font:inherit;font-weight:600;cursor:pointer}
button:hover{background:#0f9b8f}
.hp{position:absolute;left:-5000px}
a{color:var(--blue)}.back{display:inline-block;margin-bottom:18px;text-decoration:none;font-size:14px}
.err{color:#b42318;font-weight:600;margin-bottom:12px}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #e6e9ed;padding:8px;text-align:left;vertical-align:top}
.kpi{display:inline-block;margin:0 26px 14px 0}.kpi b{display:block;font-size:26px;color:var(--teal)}.kpi span{font-size:12px;color:var(--ink2)}
.dist{display:flex;align-items:center;gap:10px;margin:4px 0;font-size:14px}.dist i{display:block;height:12px;background:var(--teal);border-radius:6px}
</style>"""


def _page(body, title="Rate the SOLUCIR application"):
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            f"initial-scale=1'><title>{title}</title>{STYLE}</head><body><div class='wrap'><a class='back' href='/'>◂ Back to "
            f"the application</a><div class='bar'></div>{body}</div></body></html>")


def _form(err=""):
    opts = lambda xs: "<option value=''>– select –</option>" + "".join(f"<option>{html.escape(x)}</option>" for x in xs)
    stars = "".join(f"<input type='radio' id='s{i}' name='rating' value='{i}'><label for='s{i}' title='{i} – {STARS[i]}'>★</label>"
                    for i in (3, 2, 1))
    return _page(f"""<h1>Rate the application</h1>
<p class='lead'>Your opinion helps us refine the SOLUCIR application and validate it. It takes less than a minute;
only the rating is required.</p>
<form method='post' action='/feedback/'>{f"<div class='err'>{err}</div>" if err else ""}
<label class='q'>How useful is the application for you? *</label>
<div class='stars'>{stars}</div><div class='hint'>1 star = not useful · 2 stars = useful · 3 stars = very useful</div>
<label class='q' for='view'>Which part did you mainly use?</label><select id='view' name='view'>{opts(VIEWS)}</select>
<label class='q' for='role'>You are…</label><select id='role' name='role'>{opts(ROLES)}</select>
<label class='q' for='comment'>Comments and suggestions</label>
<textarea id='comment' name='comment' maxlength='3000' placeholder='What did you find useful? What is missing, unclear or wrong? What would you add?'></textarea>
<label class='q' for='name'>Name / organisation (optional)</label><input type='text' id='name' name='name' maxlength='120'>
<input class='hp' type='text' name='website' tabindex='-1' autocomplete='off'>
<button type='submit'>Send feedback</button></form>""")


def _save_csv(row):
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    with _lock:
        new = not os.path.exists(CSV)
        with open(CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)


def _gh(method, path, payload=None):
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("FEEDBACK_REPO")
    if not (tok and repo):
        return None
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}{path}", method=method,
                                 data=json.dumps(payload).encode() if payload else None,
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "solucir-app"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode() or "null")


def _save_github(row):
    body = (f"**Rating:** {row['rating']}/3 ({STARS[int(row['rating'])]})\n\n**View:** {row['view'] or '–'}\n\n"
            f"**Role:** {row['role'] or '–'}\n\n**Name:** {row['name'] or '–'}\n\n**Comment:**\n\n{row['comment'] or '–'}\n\n"
            f"<!-- {json.dumps(row)} -->")
    try:
        _gh("POST", "/issues", {"title": f"App feedback: {'★' * int(row['rating'])} {row['time_utc'][:16]}",
                                "body": body, "labels": ["feedback"]})
    except Exception as e:  # never block the user because GitHub is unreachable
        print("feedback: GitHub save failed:", e)


@server.route("/feedback/", methods=["GET", "POST"])
def feedback():
    if request.method == "GET":
        return _form()
    f = request.form
    if f.get("website"):  # spam bot
        return _page("<h1>Thank you!</h1>")
    try:
        rating = int(f.get("rating", ""))
        assert rating in STARS
    except (ValueError, AssertionError):
        return _form("Please choose 1, 2 or 3 stars."), 400
    def clean(k, n, allowed=None):
        v = f.get(k, "").strip()
        v = v[:n] if k == "comment" else re.sub(r"\s+", " ", v)[:n]
        return v if allowed is None or v in allowed else ""

    row = {"time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "rating": rating,
           "view": clean("view", 60, VIEWS), "role": clean("role", 60, ROLES),
           "comment": clean("comment", 3000), "name": clean("name", 120)}
    _save_csv(row)
    threading.Thread(target=_save_github, args=(row,), daemon=True).start()
    return _page(f"""<h1>Thank you!</h1><p class='lead'>Your feedback ({'★' * rating}) has been recorded. It will help us
improve the SOLUCIR application.</p><a href='/'>Return to the application</a>""")


def _rows():
    """all answers: from GitHub issues when configured (permanent), otherwise from the local CSV"""
    try:
        out, page = [], 1
        while True:
            iss = _gh("GET", f"/issues?labels=feedback&state=all&per_page=100&page={page}")
            if iss is None:
                break
            for i in iss:
                m = re.search(r"<!-- (\{.*\}) -->", i.get("body") or "", re.S)
                if m:
                    out.append(json.loads(m.group(1)))
            if len(iss) < 100:
                return out
            page += 1
    except Exception as e:
        print("feedback: GitHub read failed:", e)
    if not os.path.exists(CSV):
        return []
    with open(CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


@server.route("/feedback/results")
def feedback_results():
    key = os.environ.get("FEEDBACK_KEY")
    if not key or request.args.get("key") != key:
        abort(404)
    rows = sorted(_rows(), key=lambda r: r["time_utc"], reverse=True)
    n = len(rows)
    rs = [int(r["rating"]) for r in rows]
    mean = f"{sum(rs) / n:.2f}" if n else "–"
    dist = "".join(f"<div class='dist'><span style='width:70px'>{'★' * s}</span><i style='width:{(rs.count(s) / n * 300) if n else 0:.0f}px'>"
                   f"</i>{rs.count(s)}</div>" for s in (3, 2, 1))
    esc = lambda x: html.escape(str(x or ""))
    trs = "".join(f"<tr><td>{esc(r['time_utc'])}</td><td>{'★' * int(r['rating'])}</td><td>{esc(r['view'])}</td>"
                  f"<td>{esc(r['role'])}</td><td>{esc(r['comment']).replace(chr(10), '<br>')}</td><td>{esc(r['name'])}</td></tr>"
                  for r in rows)
    return _page(f"""<h1>Feedback received</h1><div class='panel'>
<div class='kpi'><b>{n}</b><span>answers</span></div><div class='kpi'><b>{mean}</b><span>mean rating (1–3)</span></div>{dist}
<p><a href='/feedback/results.csv?key={html.escape(key)}'>Download CSV</a></p>
<table><tr><th>Time (UTC)</th><th>Rating</th><th>View</th><th>Role</th><th>Comment</th><th>Name</th></tr>{trs}</table></div>""",
                 "SOLUCIR app feedback")


@server.route("/feedback/results.csv")
def feedback_csv():
    key = os.environ.get("FEEDBACK_KEY")
    if not key or request.args.get("key") != key:
        abort(404)
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, FIELDS, extrasaction="ignore")
    w.writeheader()
    w.writerows(_rows())
    return buf.getvalue(), 200, {"Content-Type": "text/csv; charset=utf-8",
                                 "Content-Disposition": "attachment; filename=solucir_app_feedback.csv"}
