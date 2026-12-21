#!/usr/bin/env python3
"""
Dynamically prefixes Top Peak Strength, Grouped Peak Windows, Exact Trigger Dates,
and their corresponding sidebar nav items with the active topic name (e.g., "Job — ...").
Creates a .bak backup before modifying templates/partials/scripts.html.
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS_FILE = ROOT / "templates" / "partials" / "scripts.html"

SNIPPET = """
      // Dynamic topic-prefixed labels for KPI, Peak Windows, Exact Dates & sidebar links
      const rawTopic = (meta.topic || "").toString().trim();
      const topicLabel = rawTopic
        ? rawTopic
            .toLowerCase()
            .replace(/_/g, " ")
            .replace(/\\b\\w/g, ch => ch.toUpperCase())
        : "";
      if (topicLabel) {
        // 1. KPI: Top Peak Strength
        const kpiValEl = document.getElementById("kpiPeakPct");
        if (kpiValEl && kpiValEl.parentElement) {
          const kpiLbl = kpiValEl.parentElement.querySelector(".kpi-label");
          if (kpiLbl) kpiLbl.textContent = `${topicLabel} — Top Peak Strength`;
        }

        // 2. Section title: Grouped Peak Windows
        const peakSecTitle = document.querySelector("#sec-peak-windows .card-title");
        if (peakSecTitle) peakSecTitle.textContent = `${topicLabel} — Grouped Peak Windows`;

        // 3. Section title: Exact Trigger Dates
        const dateSecTitle = document.querySelector("#sec-exact-dates .card-title");
        if (dateSecTitle) dateSecTitle.textContent = `${topicLabel} — Exact Trigger Dates`;

        // 4. Sidebar menu: Peak Windows
        const peakNav = document.querySelector('.nav-link[href="#sec-peak-windows"] span:first-child');
        if (peakNav) peakNav.textContent = `${topicLabel} — Peak Windows`;

        // 5. Sidebar menu: Exact Dates
        const dateNav = document.querySelector('.nav-link[href="#sec-exact-dates"] span:first-child');
        if (dateNav) dateNav.textContent = `${topicLabel} — Exact Dates`;
      }
"""


def main() -> None:
    if not SCRIPTS_FILE.exists():
        print("[ERROR] templates/partials/scripts.html not found")
        return

    text = SCRIPTS_FILE.read_text(encoding="utf-8")
    if "Dynamic topic-prefixed labels for KPI" in text:
        print("[OK] Topic-prefixed labels patch is already applied to scripts.html")
        return

    anchor = 'document.getElementById("navPeakCount").textContent'
    idx = text.find(anchor)
    if idx == -1:
        print("[ERROR] Could not find anchor line in templates/partials/scripts.html")
        return

    bak = SCRIPTS_FILE.with_suffix(".html.bak")
    shutil.copy2(SCRIPTS_FILE, bak)

    new_text = text[:idx] + SNIPPET.lstrip("\n") + "      " + text[idx:]
    SCRIPTS_FILE.write_text(new_text, encoding="utf-8")
    print(f"[FIXED] Added dynamic topic-prefixed labels (backup: {bak.name})")
    print("Now run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()