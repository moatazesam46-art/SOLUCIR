---
title: SOLUCIR Explorer
emoji: 💧
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
short_description: SOLUCIR interactive data explorer with AI assistant
---

# SOLUCIR · Decentralised water and wastewater explorer

One app with a selection screen and three views:

| URL | View | Main module |
|---|---|---|
| `/` | selection screen | `main.py` |
| `/ipl/` | IPLs only (questionnaires) | `app_solucir.py` |
| `/literature/` | literature only (database v46, official census, wastewater review) | `app.py` |
| `/combined/` | IPLs + literature on the same framework | `app_combined.py` |
| `/data/` | data downloads (merged database, literature database, official census) | `downloads.py` |
| `/feedback/` | user rating (1–3 stars) and comments; `/feedback/results?key=…` summary | `feedback.py` |

* **Run locally:** double-click `START_APP.bat` (or `python main.py`) and open http://127.0.0.1:8050
* **Online:** Docker (`gunicorn main:server`), e.g. Render free web service. Set the secret `GEMINI_API_KEY` for the
  AI assistant (free key from Google AI Studio). Optional `GEMINI_MODEL`.
* **Framework:** `framework.py` (IPLs, linked questionnaire questions) and `litfw.py` (literature) use the same steps and
  items, so the combined view can compare them.
* **Data:** `data/SOLUCIR_IPL_analysis.xlsx` (questionnaires), `data/SOLUCIR_Thesis_Database_v46_TRL.xlsx` (literature),
  `data/Decentralised_WWT_Europe_results.xlsx` (official census and wastewater review), `data/challenges_comparison.csv`.

## Environment variables (Render → Environment)

| Variable | Needed for | Required |
|---|---|---|
| `GEMINI_API_KEY` | AI assistant ("Ask the data") | yes, for the AI tab |
| `FEEDBACK_KEY` | password of the feedback results page `/feedback/results?key=…` | recommended |
| `GITHUB_TOKEN`, `FEEDBACK_REPO` | permanent storage of the ratings as GitHub issues (token with "Issues: read and write" on the repo, e.g. `user/SOLUCIR`) | recommended online (the free Render disk is wiped at each restart) |
| `APP_PASSWORD`, `APP_USER` | password protection of the whole app (user default `solucir`) | optional |

## Main features

* Clickable SOLUCIR first-level framework: every item filters all charts, tables and maps; the selected IPLs are listed by name.
* Official census (literature view → "Official census (Europe)"): plant capacity filter (< 2,000 PE, < 1,000 PE, 1,000–2,000 PE;
  UWWTD Waterbase 2022-23, Germany from the Destatis 2019 size classes).
* Downloads: merged database (IPLs + literature coded on the same framework, census by country), literature database, census.
* AI assistant: retrieval (BM25) over the app data + Gemini; answers only from the data and cites the IPL, question or study.
* User feedback: three-star rating and open comments, linked from every view.

