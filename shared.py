"""One web server for the three views of the SOLUCIR app:
/ (selection screen), /ipl/ (IPLs only), /literature/ (literature only), /combined/ (IPLs + literature)."""
from flask import Flask

server = Flask(__name__)

VIEWS = [("ipl", "IPLs only", "/ipl/"), ("literature", "Literature only", "/literature/"),
         ("combined", "IPLs + literature", "/combined/")]


def dash_kwargs(view):
    return {"server": server, "url_base_pathname": f"/{view}/"}


def nav(active):
    """navigation bar shown at the top of every view"""
    from dash import html
    return html.Nav([html.A("◂ Choose view", href="/", className="nav-home")] +
                    [html.A(lab, href=url, className="nav-link" + (" nav-active" if v == active else ""))
                     for v, lab, url in VIEWS], className="topnav")
