#!/usr/bin/env python3
"""
Updates the KP Astrology Dashboard:
  1. Updates the Birth Charts card title to:
     "<Name> — Rasi: <Tamil> | Nakshatra: <Tamil> | Lagnam: <Tamil>"
  2. Moves #sec-birth-charts to the top of the page above the KPI row (Top Peak Strength).
  3. Moves the #sec-birth-charts sidebar link to right below Dashboard.
Creates .bak backups before modifying any file.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIDEBAR_FILE = ROOT / "templates" / "partials" / "sidebar.html"
SCRIPTS_FILE = ROOT / "templates" / "partials" / "scripts.html"


def backup_and_write(path: Path, text: str, label: str) -> None:
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    path.write_text(text, encoding="utf-8")
    print(f"[FIXED] {label} -> {path.relative_to(ROOT)} (backup: {bak.name})")


def move_sidebar_link() -> None:
    if not SIDEBAR_FILE.exists():
        print("[ERROR] templates/partials/sidebar.html not found")
        return

    text = SIDEBAR_FILE.read_text(encoding="utf-8")
    # Remove any existing Birth Charts link first
    link_re = re.compile(r'[ \t]*<a\b[^>]*href="#sec-birth-charts"[^>]*>[\s\S]*?</a>\s*\n?')
    m = link_re.search(text)
    if not m:
        print("[WARN] Could not find #sec-birth-charts link in sidebar.html")
        return

    birth_link = '        <a class="nav-link" href="#sec-birth-charts"><span>Birth Charts</span></a>\n'
    cleaned = text[: m.start()] + text[m.end() :]

    # Insert right after the Dashboard link (#sec-dashboard)
    dash_re = re.compile(r'([ \t]*<a\b[^>]*href="#sec-dashboard"[^>]*>[\s\S]*?</a>\s*\n?)')
    dm = dash_re.search(cleaned)
    if not dm:
        print("[WARN] Could not find #sec-dashboard link in sidebar.html")
        return

    new_text = cleaned[: dm.end()] + birth_link + cleaned[dm.end() :]
    backup_and_write(SIDEBAR_FILE, new_text, "Moved Birth Charts link right below Dashboard")


def update_js() -> None:
    if not SCRIPTS_FILE.exists():
        print("[ERROR] templates/partials/scripts.html not found")
        return

    text = SCRIPTS_FILE.read_text(encoding="utf-8")
    marker = "// === BIRTH_CHART_TOP_AND_TITLE ==="
    if marker in text:
        print("[OK] Birth chart title & top-placement snippet already present in scripts.html")
        return

    snippet = f"""
      {marker}
      // 1. Update Birth Chart card title with Name, Rasi, Nakshatra & Lagnam (Tamil names)
      const bcCard = document.getElementById("sec-birth-charts");
      if (bcCard && data.chart_svg) {{
        const lagnaSign = (data.chart_svg.lagna && data.chart_svg.lagna.sign) || "-";
        let moonSign = "-";
        let moonNak = "-";
        const rasiBoxes = data.chart_svg.rasi_boxes || {{}};
        for (const key of Object.keys(rasiBoxes)) {{
          const found = (rasiBoxes[key] || []).find(p => p.name === "Chandra");
          if (found) {{
            moonSign = found.sign || "-";
            moonNak = found.nakshatra || "-";
            break;
          }}
        }}
        const nameStr = (data.meta && data.meta.name) || "Sample Chart";
        const bcTitle = bcCard.querySelector(".card-title");
        if (bcTitle) {{
          bcTitle.textContent = `${{nameStr}} — Rasi: ${{moonSign}} | Nakshatra: ${{moonNak}} | Lagnam: ${{lagnaSign}}`;
        }}

        // 2. Move Birth Chart card to the very top above Top Peak Strength KPI row
        const kpiEl = document.getElementById("kpiPeakPct");
        const kpiRow = kpiEl ? (kpiEl.closest(".kpi-grid") || kpiEl.closest(".grid-3") || kpiEl.parentElement.parentElement) : null;
        if (kpiRow && kpiRow.parentNode) {{
          kpiRow.parentNode.insertBefore(bcCard, kpiRow);
        }}
      }}
"""

    anchor = "function renderEnhancements(data) {"
    idx = text.find(anchor)
    if idx == -1:
        print("[ERROR] Could not find `function renderEnhancements(data)` in scripts.html")
        return

    insert_pos = idx + len(anchor)
    new_text = text[:insert_pos] + "\n" + snippet + text[insert_pos:]
    backup_and_write(SCRIPTS_FILE, new_text, "Added dynamic Birth Chart title & top placement")


def main() -> None:
    move_sidebar_link()
    update_js()
    print("\nNow run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()