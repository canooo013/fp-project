# CO₂ Emissions Analysis — Functional Programming Project

## 1. Project Title and Short Description

This project is a **Functional Data Processing and Visualization System** built for the Functional Programming course (2019B3010) at Istanbul Esenyurt University.

It processes the **Our World in Data CO₂ Emissions dataset** (50,000+ rows, 215 countries, 1990–2023) using strict functional programming principles in Python. The pipeline reads raw CSV data, cleans it using Maybe/Either monads, transforms and aggregates it with pure functions and higher-order functions, produces four meaningful charts, and exports results as PNG images and a JSON file for an interactive web dashboard.

---

## 2. How to Install and Run

> Requires Python 3.9+. No web server needed.

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/co2-fp-project.git
cd co2-fp-project

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the dataset (one-time)
python -c "
import requests, os
os.makedirs('data', exist_ok=True)
url = 'https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv'
r = requests.get(url)
open('data/owid_co2.csv', 'wb').write(r.content)
print('Dataset downloaded.')
"

# 4. Run the full pipeline
python src/main.py

# 5. (Optional) Open the web dashboard
#    Open web/index.html in any browser — no server needed.
```

---

## 3. What the Program Does

When `python src/main.py` is executed, the following pipeline runs:

| Stage | File | What Happens |
|-------|------|--------------|
| **Load** | `effects.py` | CSV is read from disk using `Either.try_apply` — any I/O error becomes a `Left` |
| **Validate** | `pipeline.py` | Required columns are checked; missing columns return `Left(error)` |
| **Clean** | `pipeline.py` | Each row is cleaned via `Maybe.of()` chains; missing values produce `Nothing` and get a safe default |
| **Filter** | `pipeline.py` | Invalid rows, aggregate regions, and out-of-range years are removed with pure filter functions |
| **Transform** | `pipeline.py` | New columns (co2_per_capita, gdp_per_capita, co2_normalized) are added using `df.assign()` (immutable) |
| **Aggregate** | `pipeline.py` | Global trend, top emitters, and scatter data are computed with `groupby` + `reduce` |
| **Visualize** | `visualize.py` | Four matplotlib charts are created as pure Figure objects |
| **Save** | `effects.py` | PNG files and chart_data.json are written to `output/` |

---

## 4. FP Concepts Used

| Concept | Where in Code | Short Explanation |
|---------|---------------|-------------------|
| **Pure Functions** | `pipeline.py` — all functions | Every function returns new data, never modifies input, has no side effects |
| **Immutability** | `pipeline.py` — `df.assign()`, `copy()` | DataFrames are never mutated; `assign()` always returns a new DataFrame |
| **Maybe Monad** | `monads.py` `Just` / `Nothing`; used in `pipeline.py` `clean_row()` | Handles missing/null values without `if val is None` chains |
| **Either Monad** | `monads.py` `Right` / `Left`; used in `effects.py` and `pipeline.py` `validate_dataframe()` | Handles errors without bare `try/except`; errors are values |
| **Functors** | `monads.py` — `.map()` on both `Maybe` and `Either` | `.map()` applies a function inside the container; chaining shown in `clean_row()` |
| **Monad Bind** | `monads.py` — `.bind()` on both; used in `safe_float()` | Chains Maybe/Either-returning functions (flat_map) |
| **map()** | `pipeline.py` — `clean_dataframe()`, `run_pipeline()` | Applies `clean_row` to every row; applies pipeline stages via `.map()` on Either |
| **filter()** | `pipeline.py` — `filter_real_countries()` | Removes aggregate region entries using Python's built-in `filter()` |
| **reduce()** | `pipeline.py` — `compose()`, `pipe()`, `compute_summary_stats()` | Used for function composition and for accumulating totals |
| **Function Composition** | `pipeline.py` — `compose()`, `pipe()`, `apply_pipeline()` | `pipe(f, g, h)(x)` = `h(g(f(x)))` built with `reduce` |
| **Higher-Order Functions** | `pipeline.py` — `make_year_filter()`, `make_country_filter()` | Return filter functions configured by parameters; HOF pattern |
| **functools.partial** | `pipeline.py` — `filter_modern_era`, `filter_major_economies` | Pre-configured filter functions using `partial` semantics |
| **functools.lru_cache** | `pipeline.py` — `get_top_emitters_cached()` | Caches results for repeated calls with same arguments |
| **Either.try_apply** | `monads.py`, used in `effects.py` | Lifts any throwing function into Either — replaces all bare try/except |
| **Effect Isolation** | `effects.py` | All I/O (file read/write, print) is isolated here; `pipeline.py` and `visualize.py` are pure |

---

## 5. Sample Output

After running `python src/main.py`, the terminal shows:

```
════════════════════════════════════════════════════════════
  DATASET SUMMARY
════════════════════════════════════════════════════════════
  Total Records             7293
  Countries                 215
  Year Range                (1990, 2023)
  Max Co2 Country           China
  Max Co2 Mt                12172.01

════════════════════════════════════════════════════════════
  TOP CO2 EMITTERS (Latest Year)
════════════════════════════════════════════════════════════
  Rank  Country                   CO2 (Mt)        Per Capita (t)
  1     China                     12172.01        8.56
  2     United States             4918.41         14.32
  3     India                     3062.76         2.13
  4     Russia                    1733.13         11.92
  ...
```

Four PNG charts are saved to `output/`:
- `chart1_global_trend.png` — Global CO₂ emissions line chart (1990–2023)
- `chart2_top_emitters.png` — Top 15 emitters horizontal bar chart
- `chart3_co2_vs_gdp.png` — CO₂ per capita vs GDP per capita bubble scatter
- `chart4_major_economies.png` — Multi-line trend for 9 major economies

Open `web/index.html` in a browser for the interactive Chart.js dashboard.

---

## 6. Project Structure

```
co2-fp-project/
│
├── README.md
├── requirements.txt
│
├── src/
│   ├── main.py          ← Entry point — orchestrates the full pipeline
│   ├── monads.py        ← Maybe and Either monad implementations
│   ├── pipeline.py      ← All pure data processing functions
│   ├── visualize.py     ← Pure chart-building functions
│   └── effects.py       ← All I/O and side-effect functions
│
├── data/
│   └── owid_co2.csv     ← Downloaded dataset (Our World in Data)
│
├── output/
│   ├── chart1_global_trend.png
│   ├── chart2_top_emitters.png
│   ├── chart3_co2_vs_gdp.png
│   ├── chart4_major_economies.png
│   └── chart_data.json  ← Used by web dashboard
│
└── web/
    └── index.html       ← Interactive Chart.js dashboard
```

---

## 7. Known Limitations

- **Dataset coverage**: Some small island nations and territories have incomplete CO₂ data for certain years; these rows are handled by the Maybe monad (missing values default to `None`).
- **GCP aggregate entries**: The OWID dataset includes regional aggregates (e.g. "Asia (GCP)") alongside country data. These are filtered out using keyword matching — a more robust approach would join against a canonical ISO country list.
- **Visualization library**: Charts use `matplotlib` (static PNG) and `Chart.js` (interactive web). A production system might use Plotly or Vega-Lite for richer interactivity.
- **No streaming**: The full 50k-row CSV is loaded into memory. For very large datasets, a streaming/lazy approach with generators would be more memory-efficient.
- **lru_cache with DataFrames**: `lru_cache` requires hashable arguments; DataFrame-based caching is not applied directly to pipeline stages for this reason.
