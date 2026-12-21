# Jyotish Compass — Modular KP Astrology Engine & Dashboard

A Krishnamurti Paddhati (KP) Astrology calculation engine and interactive HTML dashboard built with Python, `pyswisseph`, and modular HTML/CSS/JS templates.

## Features

- **Precision KP Ephemeris (`kp_astro/`):** Computes sidereal planetary longitudes, Placidus Bhava cusps, 249 Sub-Lord evaluations, and Levels A–D house significators.
- **Multi-Level Vimshottari Dasha:** Generates timelines down to Level 4 (Sookshma) and Level 5 (Prana) with automatic Level C/D fallback for empty target houses.
- **Daily Gocharam (Transit) Confluence:** Scores calendar days across Moon Star/Sub, Sun, and Mercury alignments (raw points + 0–100% relative strength scale) and groups consecutive peak trigger windows.
- **Partner Origin & Career Profile:** Evaluates 7th Cusp Sub-Lord, 7th House significators, Venus (*Sukran*), and Jupiter (*Guru*) when `topic = marriage` is active.
- **Modular Dashboard (`templates/`):** Compiles standalone HTML reports (`kp_report_out.html`) with interactive charts, topic outlook comparisons, and negative-house (`[WARN]`) filters.

## Project Structure

```text
Astrology/
├── run_kp.py                     # Main entry point
├── kp_config.example.properties  # Sample configuration template
├── kp_astro/                     # Core KP calculation & dashboard builder package
│   ├── __init__.py
│   ├── config_loader.py
│   ├── ephemeris.py
│   ├── dasha.py
│   ├── scoring.py
│   ├── partner_profile.py
│   └── dashboard_builder.py
└── templates/                    # Modular frontend assets
    ├── base.html
    ├── theme.css
    └── partials/
        ├── kpi_summary.html
        ├── partner_profile.html
        ├── charts.html
        ├── tables.html
        └── scripts.html
```

## Quick Start

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv ~/venvs/kp-astro
   ~/venvs/kp-astro/bin/pip install pyswisseph
   ```

2. **Create your local config file (ignored by Git):**
   ```bash
   cp kp_config.example.properties kp_config.properties
   ```
   Edit `kp_config.properties` with your birth date, time, latitude/longitude, and query topic.

3. **Run the engine and generate the dashboard:**
   ```bash
   ~/venvs/kp-astro/bin/python run_kp.py
   ```
   Open `kp_report_out.html` in your browser to view the interactive report.
