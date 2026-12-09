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

* **Run locally:** double-click `START_APP.bat` (or `python main.py`) and open http://127.0.0.1:8050
* **Online:** Docker (`gunicorn main:server`), e.g. Render free web service. Set the secret `GEMINI_API_KEY` for the
  AI assistant (free key from Google AI Studio). Optional `GEMINI_MODEL`.
* **Framework:** `framework.py` (IPLs, linked questionnaire questions) and `litfw.py` (literature) use the same steps and
  items, so the combined view can compare them.
* **Data:** `data/SOLUCIR_IPL_analysis.xlsx` (questionnaires), `data/SOLUCIR_Thesis_Database_v46_TRL.xlsx` (literature),
  `data/Decentralised_WWT_Europe_results.xlsx` (official census and wastewater review), `data/challenges_comparison.csv`.
