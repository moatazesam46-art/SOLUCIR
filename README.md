---
title: SOLUCIR Literature Explorer
emoji: 💧
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
short_description: SOLUCIR interactive data explorer with AI assistant
---

# SOLUCIR – Decentralised water evidence explorer (Dash + Plotly)

**Run (Windows):** double-click **START_APP.bat**, then open http://127.0.0.1:8050
(or `python app.py` in Anaconda Prompt inside this folder; first time only `pip install -r requirements.txt`).

Interactive mini web application for the SOLUCIR literature-review database
**v46: 448 studies, 676 cases** in three literature strands of decentralised water systems:

| Strand | Studies | Cases | Source database |
|---|---|---|---|
| Water reuse | 142 | 333 | water reuse master dataset (S001-S142) |
| Wastewater treatment | 60 | 88 | wastewater review database (S143-S202) |
| Drinking water supply | 246 | 255 | drinking-water review database (S203-S448) |

The conceptual scheme at the top of the page is clickable and drives every view. The **Literature strand** buttons
and the **Decentralised system type** dropdown filter everything as well.

### What changed in this version (December 2026)

* Data: `data/SOLUCIR_Thesis_Database_v46_TRL.xlsx` = the v46 database + a *TRL classification* sheet built by
  `trl_classify.py` (the 333 cases of v3 keep their reviewed TRL; the 343 new cases are classified with the same rules;
  two technology families added for drinking water: point-of-use / household treatment, solar / small thermal desalination).
  To update the data: put the new database in `data/` and run `python trl_classify.py data/<file>.xlsx`, then `python plant_geo.py`.
* New filters: literature strand (water reuse / wastewater treatment / drinking-water supply) and 10 decentralised system types
  (rainwater harvesting, greywater reuse, blackwater / source separation, on-site small wastewater treatment, municipal effluent
  reuse, industrial / agro-food wastewater, stormwater, private wells / springs, small community supplies, small-scale desalination).
* Water sources (a) now include groundwater / springs and surface water; box d is "Applications / end uses" (drinking-water
  cases count as potable use).
* New tabs: **Strands & system types**, **IPL comparison** (19 SOLUCIR IPLs vs the literature of the current selection),
  **Methodology & database** (search funnel, databases, method steps).
* New tab **Official census (Europe)** (`census.py`, data `data/Decentralised_WWT_Europe_results.xlsx`): choropleth + ranking of
  the census indicators (the six maps of the report, % IAS load, % small plants, untreated load, % reuse); census vs literature
  per country (bubble chart and map of literature cases per 100,000 decentralised systems, following the dashboard filters;
  default = wastewater strand, the comparable one); UWWTD plants by size class; median removal of small vs large plants with
  the IPL and literature medians.
* World map points can be coloured by strand; plant coordinates extended to 408 of 676 cases (`plant_geo.py`).
* All charts use the SOLUCIR palette: teal `#13B5A7`, cyan `#21A0C3`, blue `#4479BF`, purple `#7A5DC7`,
  violet `#7B2FBF`, magenta `#C651BF`, lilac `#C27CF2` (defined once at the top of `figures.py` and in `assets/style.css`).

## 1. Run it

**Anaconda Prompt** (Windows) or terminal, inside this folder:

```bash
pip install -r requirements.txt        # or: conda install -c conda-forge dash plotly pandas openpyxl
python app.py
```

Then open <http://127.0.0.1:8050> in the browser. Stop with `Ctrl+C`.

**From a Jupyter notebook** (same folder):

```python
from app import app
app.run(jupyter_mode="external")   # prints a link; use "inline" to show it inside the notebook
```

An internet connection is needed for the world map outlines and the web fonts.

## 2. How to use it

| Element | What it does |
|---|---|
| Any box of the scheme (Urban wastewater, Nature-based solutions, Monitoring, Potable uses, Costs, …) | Filters **all** views. Click again to remove. Boxes in the same column combine with OR, different columns with AND. The small number is the count of cases in the current selection. |
| Section titles (a Water sources, b Treatment barriers, c Digital support, d Applications, System configuration, Cross-cutting factors) | Open the matching view (Sankey, TRL, heatmap, comparison, research gaps). |
| Cross-cutting boxes (Costs, Emissions, Legislation, Social acceptance) | Keep only cases that **report** that factor. |
| Chips under the scheme | Show the active selection; click a chip to remove it. |
| Dropdowns (region, scale, study type, TRL class) and year slider | Extra filters. |
| Click a heatmap cell / a country on the map | Adds that combination / country to the selection. |

### Views (tabs)

* **Strands & system types** – system types per strand, scale / TRL / applications / cross-cutting factors per strand, system type × application.
* **IPL comparison** – water type, scale, status, TRL, uses, economic/energy reporting and removal medians: IPLs (teal) vs literature (purple); options: primary studies only, Europe only.
* **Methodology & database** – screening funnel (records → relevant → extracted) per strand, search and database table, method steps, database structure.
* **Overview** – summary plots (years, study types, a–d categories, scale, TRL, mean removal per parameter class, countries).
* **Flows (Sankey)** – flows along the scheme; choose and order the stages (configuration, source, water type, treatment, technology family, digital, application, TRL class, scale).
* **Patterns (heatmap)** – any two dimensions against each other (counts or % of row) + mean removal by treatment × parameter class.
* **Research gaps (bubble)** – (1) evidence-gap map: share of cases that report each assessment aspect for every scheme element (orange = gap); (2) research gaps stated by the authors.
* **Gap map (G1–G7)** – bubble matrix of seven research gaps (G1 Combination, G2 Scale & TRL, G3 Fit-for-purpose, G4 Geographic context, G5 Building integration, G6 WEE nexus, G7 Reporting) against reuse application, region, treatment barrier, configuration, source, scale, TRL class or study type. Size = cases with the gap, colour = mean gap score (0–2) or % strong gap. Click a bubble to filter the dashboard; download the per-case scores as CSV. See section 5.
* **World map** – cases per country; plant-level points from `data/plant_coordinates.csv`.
* **Plant maps** – dot maps of the plants with tick-box layers: first *Decentralised plants* (orange), then tick *Water reuse plants* (green rings); where both apply the dot turns purple (overlay). Filters: reuse status, location type, include 'Not determined', World / Europe view, plus all dashboard filters. KPIs and a table give how many decentralised plants implement reuse, the people served (PE) and the European regions. See section 5.
* **Technology & TRL** – TRL per technology family and TRL distribution per group.
* **Centralised vs decentralised** – comparison of reporting, TRL, stated gaps and technologies (input for the comparative analysis).
* **Questions** – typical questions answered live for the current selection.
* **Cases** – searchable table with DOI links and CSV download of the selection.

## 3. How the categories are coded

Everything is computed in `data_prep.py` when the app starts, so editing the
Excel file (`data/…xlsx`) and restarting updates the dashboard. The rules are
keyword rules on the extracted text fields:

| Scheme element | Source field(s) | Rule |
|---|---|---|
| System configuration | Implementation scale, title, case description | Household / building / neighbourhood → Decentralised; regional / national / metropolitan → Centralised; otherwise text keywords (decentralised, on-site, cluster… vs centralised, municipal WWTP, WRP…); industrial site without keywords → Decentralised (on-site); else *Not determined* |
| a Water sources | Type of water treated | Urban (municipal, domestic, grey-, black-, brown-, yellow water, sewage, secondary effluent), Industrial, Stormwater (storm, rain, runoff), Seawater (sea, brackish, desalination). A case can have several. |
| b Treatment barriers | TRL classification sheet → Technology category | Engineered (grey) / Nature-based / Combined (grey + NBS) from the technology families detected in the treatment train |
| c Digital support | Digital monitoring and control | Operation (PLC, SCADA, automatic control, valves, IoT), Monitoring (sensors, online, probes, data loggers, telemetry), Management (decision support, models, digital twin, optimisation, GIS, software tools). "Not reported" → none. |
| d Applications | Use of recovered resources + Standard and application + Primary users | Urban (toilet flushing, landscape, laundry, non-potable…), Agricultural (agriculture, crops, irrigation…), Industrial (cooling, boiler, process water), Recreational (golf, recreation, amenity), Environmental (aquifer/groundwater recharge, wetlands, river augmentation), Potable (potable – not "non-potable", DPR, IPR) |
| Cross-cutting | Economic, GHG/electricity, regulatory, social fields | "Reported" = at least one of the related fields holds information |
| Research-gap themes | Study limitations + Lessons learned | 9 keyword themes (cost data, long-term / full-scale data, monitoring, emerging contaminants & pathogens, energy/GHG/LCA, regulation, social acceptance, O&M and skills, data reporting & transferability) |
| TRL | TRL classification sheet | see the *TRL method* sheet in the database |

Keyword coding is transparent but not perfect (e.g. an application mentioned
only as a possibility is counted). The **Cases** tab and the CSV download let you
check any category against the original text.

## 4. Gap map (G1–G7) – also as a separate page

`gap_map.py` scores every case 0 (gap absent), 1 (partial) or 2 (strong) on seven gaps,
using the extracted fields of the database:

| Gap | 0 | 1 | 2 |
|---|---|---|---|
| G1 Combination | 2+ signals: ≥2 water sources · combined grey+NBS train or ≥3 technology families · ≥2 applications · resource recovery | one signal | none |
| G2 Scale & TRL | TRL 7–9, not a pilot | TRL 4–6 or pilot | TRL 1–3 or no TRL |
| G3 Fit-for-purpose | application reported + compliance with standards assessed | application + standard/target named | otherwise |
| G4 Geographic context | specific country + climate zone or transferability | one of the two | neither |
| G5 Building integration | decentralised + collection & storage described | decentralised only, or centralised + collection & storage | otherwise |
| G6 WEE nexus | 2+ signals: energy data · GHG emissions · resource recovery or water savings | one signal | none |
| G7 Reporting | 4–5 of: performance, costs, digital monitoring, operation & reliability, risk | 2–3 | 0–1 |

Run it on its own to get a page you can open or send without the app:

```bash
python gap_map.py
```

It writes `gap_map.html` (stand-alone, opens in any browser; four views:
application, region, treatment, configuration) and `gap_codes.csv` (the G1–G7 score of every case, to check the coding).
The rules are in `GAP_DEFS` and `add_gap_codes()`; change them there and rerun.

## 5. Plant locations and the Plant maps tab

`plant_geo.py` holds a hand-made gazetteer (city / site -> latitude, longitude, location type, European region) and writes
`data/plant_coordinates.csv` (212 of 219 cases with a named place are located). The app creates the file on first start if it is missing.
To correct a dot, edit `Latitude` / `Longitude` / `EU region` in the CSV and restart (or add a line to `plant_geo.py` and run `python plant_geo.py`).

* **Location type**: `site` = named plant/city (dot at the city centre, not the plant gate), `area` = county, basin or multi-site row,
  `laboratory`, `hypothetical`. Default view shows site + area.
* **Decentralised** = configuration coded *Decentralised* (section 3); tick "Also include Not determined" to add the uncertain cases.
* **Water reuse** = the case recovers treated water, greywater or rainwater (*Recovered resources*) AND states a use (*Use of recovered
  resources*). The *Reuse status* tick-boxes keep Operational + Pilot/demonstration by default; add Planned / Under construction if wanted.
* **People served** = population equivalent / inhabitants stated in the database (`parse_people()` in `data_prep.py`). Only explicit
  persons / PE are used; households are not converted; numbers of a wider catchment, a city or a utility ("Not reported (city 7.7 million)")
  are ignored. Several cases of one study with the same site and the same figure are counted once. Most cases do not report it, so totals are
  a lower bound - the KPI shows for how many cases the figure exists.

## Files

```
app.py            layout and callbacks (Dash)
data_prep.py      reads the Excel database and codes the cases against the scheme
figures.py        all Plotly figures (pure functions, reusable in notebooks); fig_plant_map / overlay_summary = Plant maps tab
plant_geo.py      plant gazetteer -> data/plant_coordinates.csv (coordinates, location type, European region)
gap_map.py        G1-G7 gap scoring + gap-map figure; run alone to export gap_map.html
gap_map_template.html  layout of the stand-alone gap-map page
gap_map.html      stand-alone gap map (generated)
gap_codes.csv     G1-G7 score per case (generated)
questions.py      the typical questions and their live answers
assets/style.css  styling (scheme colours follow the conceptual figure)
trl_classify.py   builds the TRL classification sheet -> data/SOLUCIR_Thesis_Database_v46_TRL.xlsx
methodology.py    search numbers, method text, IPL vs literature comparison
census.py         official census of decentralised wastewater systems (country level) and comparison with the literature
data/             database v46 (+ TRL sheet), v3_TRL (reviewed TRLs reused), ipl_coded.csv, plant coordinates
```




## Online version and AI assistant

* **Hosting:** the folder is ready for a Docker host (Hugging Face Spaces, Render). The `Dockerfile` starts
  `gunicorn app:server` on the port given by the host (`PORT`, default 7860).
* **AI assistant (tab "Ask the data (AI)"):** questions are answered by Google Gemini using only the app data
  (`chat_ai.py`, `knowledge.py`). Each question retrieves the most relevant records (BM25 keyword search) and sends
  only those to Gemini, which must cite the identifiers it used.
* **Secret:** set `GEMINI_API_KEY` in the host settings (Hugging Face: *Settings → Variables and secrets → New secret*;
  Render: *Environment*). Never put the key in the files. Optional `GEMINI_MODEL` (default `gemini-3.5-flash-lite`).
* Without the key the app works normally and the AI tab shows a short message.
* Limits: at most 10 questions per minute for the whole server, plus the free Gemini quota.
