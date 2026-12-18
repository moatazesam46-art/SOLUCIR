"""One web server for the three views of the SOLUCIR app:
/ (selection screen), /ipl/ (IPLs only), /literature/ (literature only), /combined/ (IPLs + literature)."""
import hmac
import os

from flask import Flask, Response, request

server = Flask(__name__)

# Password protection: active only when APP_PASSWORD is set (e.g. on Render -> Environment).
# APP_USER is optional (default "solucir").
APP_USER = os.environ.get("APP_USER", "solucir")
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")


@server.before_request
def _require_login():
    if not APP_PASSWORD:
        return None
    a = request.authorization
    if a and hmac.compare_digest(a.username or "", APP_USER) and hmac.compare_digest(a.password or "", APP_PASSWORD):
        return None
    return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="SOLUCIR app"'})

VIEWS = [("ipl", "IPLs only", "/ipl/"), ("literature", "Literature only", "/literature/"),
         ("combined", "IPLs + literature", "/combined/")]


def dash_kwargs(view):
    return {"server": server, "url_base_pathname": f"/{view}/"}


def nav(active):
    """navigation bar shown at the top of every view"""
    from dash import html
    return html.Nav([html.A("◂ Choose view", href="/", className="nav-home")] +
                    [html.A(lab, href=url, className="nav-link" + (" nav-active" if v == active else ""))
                     for v, lab, url in VIEWS] +
                    [html.A("⬇ Data", href="/data/", className="nav-rate nav-data"),
                     html.A("★ Rate the app", href="/feedback/", className="nav-rate")], className="topnav")
