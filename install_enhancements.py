#!/usr/bin/env python3
"""
Wires enhancements #2, #3, #4, #5 into:
  - kp_astro/dashboard_builder.py (or kp_engine.py fallback)
  - templates/partials/outlook_and_yearly.html (adds SVG Chart, Transit/RP, and Ayanamsa Diff cards)
  - templates/partials/sidebar.html (adds links for the new cards)
  - templates/theme.css (adds SVG chart styles, tooltip styles, and @media print rules)
  - templates/partials/scripts.html (renders SVG charts, RP/Transits, Ayanamsa Diff, and .ics export)
Creates .bak backups before modifying any file.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSS_FILE = ROOT / "templates" / "theme.css"
OUTLOOK_FILE = ROOT / "templates" / "partials" / "outlook_and_yearly.html"
SIDEBAR_FILE = ROOT / "templates" / "partials" / "sidebar.html"
SCRIPTS_FILE = ROOT / "templates" / "partials" / "scripts.html"
BUILDER_FILE = ROOT / "kp_astro" / "dashboard_builder.py"


def backup_and_write(path: Path, text: str, label: str) -> None:
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    path.write_text(text, encoding="utf-8")
    print(f"[FIXED] {label} -> {path.relative_to(ROOT)} (backup: {bak.name})")


CSS_EXTRA = """
/* === Enhancements #2 #3 #4 #5 === */
.si-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 18px;
}
.si-chart-wrap {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px;
}
.si-chart-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--accent);
  margin-bottom: 8px;
  text-align: center;
}
.si-svg {
  width: 100%;
  max-width: 340px;
  height: auto;
  display: block;
  margin: 0 auto;
}
.si-cell {
  fill: var(--surface);
  stroke: var(--border-light);
  stroke-width: 1.5;
}
.si-cell-lagna {
  fill: rgba(45, 212, 191, 0.12);
  stroke: var(--accent);
  stroke-width: 2;
}
.si-planet-chip {
  cursor: pointer;
  font-size: 11px;
  font-weight: 700;
  fill: var(--text);
}
.si-cusp-lbl {
  font-size: 9px;
  fill: var(--text-muted);
}
.chart-tooltip {
  position: fixed;
  z-index: 9999;
  pointer-events: none;
  background: var(--surface);
  border: 1px solid var(--accent);
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 0.78rem;
  color: var(--text);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  display: none;
}
.rp-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}
.rp-pill {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 10px;
}
.rp-label {
  font-size: 0.7rem;
  text-transform: uppercase;
  color: var(--text-muted);
  letter-spacing: 0.04em;
}
.rp-val {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--accent);
  margin-top: 2px;
}
.diff-flip {
  background: rgba(245, 158, 11, 0.14) !important;
  font-weight: 700;
}
.btn-ics {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 8px;
  border: 1px solid var(--accent);
  background: var(--surface-alt);
  color: var(--accent);
  font-size: 0.76rem;
  font-weight: 600;
  cursor: pointer;
  margin-left: 8px;
}
.btn-ics:hover {
  background: var(--accent-glow);
}

/* #4 Print / PDF View */
@media print {
  .sidebar, .collapse-toggle-btn, .btn-ics, .filter-pills, .toggle-row {
    display: none !important;
  }
  body, .main-content {
    background: #ffffff !important;
    color: #111827 !important;
    margin: 0 !important;
    padding: 0 !important;
    width: 100% !important;
  }
  .card, .profile-section-card {
    break-inside: avoid;
    border: 1px solid #d1d5db !important;
    box-shadow: none !important;
    background: #ffffff !important;
    color: #111827 !important;
    margin-bottom: 14px !important;
  }
  .is-collapsed > .card-collapsible-body {
    display: block !important;
  }
  #sec-yearly-summary #yearly-summary-grid {
    display: grid !important;
    grid-template-columns: repeat(2, 1fr) !important;
  }
}
"""

HTML_CARDS = """
<!-- #2 Visual Birth Chart (South Indian Rasi & Bhava Chalit) -->
<div class="card" id="sec-birth-charts">
  <div class="card-header">
    <div>
      <div class="card-title">Visual Birth Charts (Rasi &amp; Bhava Chalit)</div>
      <div class="card-subtitle">South Indian SVG layout — hover any planet for Degree, Star/Sub-Lord &amp; Houses</div>
    </div>
  </div>
  <div class="si-grid" id="si-charts-container"></div>
</div>

<!-- #3 Current Transits & Ruling Planets (RP) -->
<div class="card" id="sec-transits-rp">
  <div class="card-header">
    <div>
      <div class="card-title">Current Transits &amp; Ruling Planets (RP)</div>
      <div class="card-subtitle" id="rp-timestamp">Live snapshot at report generation</div>
    </div>
  </div>
  <div class="rp-grid" id="rp-grid"></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>Planet</th>
          <th>Sign &amp; Degree</th>
          <th>Natal Bhava</th>
          <th>Nakshatra</th>
          <th>Star Lord</th>
          <th>Sub-Lord</th>
        </tr>
      </thead>
      <tbody id="transits-tbody"></tbody>
    </table>
  </div>
</div>

<!-- #5 Ayanamsa Comparison (KP vs. Lahiri) -->
<div class="card" id="sec-ayanamsa-diff">
  <div class="card-header">
    <div>
      <div class="card-title">Ayanamsa Comparison (KP vs. Lahiri)</div>
      <div class="card-subtitle">Highlights every Cusp Sub-Lord that flips between KP and Lahiri</div>
    </div>
  </div>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>Cusp</th>
          <th>KP Sign &amp; Deg</th>
          <th>KP Sub-Lord</th>
          <th>Lahiri Sign &amp; Deg</th>
          <th>Lahiri Sub-Lord</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody id="ayanamsa-diff-tbody"></tbody>
    </table>
  </div>
</div>
<div id="chart-tooltip" class="chart-tooltip"></div>
"""

JS_EXTRA = """
    // === ENHANCEMENTS #2 #3 #4 #5 ===
    function renderEnhancements(data) {
      // #2 South Indian SVG Charts
      const chartsWrap = document.getElementById("si-charts-container");
      const tooltip = document.getElementById("chart-tooltip");
      if (chartsWrap && data.chart_svg) {
        const siPos = {
          11: [0, 0], 0: [1, 0], 1: [2, 0], 2: [3, 0],
          10: [0, 1],                       3: [3, 1],
          9:  [0, 2],                       4: [3, 2],
          8:  [0, 3], 7: [1, 3], 6: [2, 3], 5: [3, 3],
        };
        const buildSvg = (title, boxes, isRasi) => {
          const lagnaIdx = data.chart_svg.lagna.sign_idx;
          let cells = "";
          for (let s = 0; s < 12; s++) {
            const [col, row] = siPos[s];
            const x = col * 80;
            const y = row * 80;
            const isLagna = isRasi && s === lagnaIdx;
            const items = isRasi ? (boxes[String(s)] || []) : (boxes[String(((s - lagnaIdx + 12) % 12) + 1)] || []);
            const lbl = isRasi ? (isLagna ? "ASC" : "") : `H${((s - lagnaIdx + 12) % 12) + 1}`;
            const chips = items.map((p, idx) => {
              const py = y + 28 + Math.floor(idx / 2) * 16;
              const px = x + 10 + (idx % 2) * 34;
              const tip = `${p.name}: ${p.deg}° ${p.sign} | ${p.nakshatra} | Star: ${p.star_lord} | Sub: ${p.sub_lord} | H: [${p.houses.join(",")}]`;
              return `<text x="${px}" y="${py}" class="si-planet-chip" data-tip="${tip}">${p.short}</text>`;
            }).join("");
            cells += `<rect x="${x}" y="${y}" width="80" height="80" class="si-cell ${isLagna ? "si-cell-lagna" : ""}" />`;
            if (lbl) cells += `<text x="${x + 6}" y="${y + 13}" class="si-cusp-lbl">${lbl}</text>`;
            cells += chips;
          }
          cells += `<text x="160" y="156" text-anchor="middle" fill="var(--accent)" font-size="13" font-weight="700">${title}</text>`;
          cells += `<text x="160" y="174" text-anchor="middle" fill="var(--text-muted)" font-size="10">${data.chart_svg.lagna.sign} ${data.chart_svg.lagna.deg}°</text>`;
          return `<div class="si-chart-wrap"><div class="si-chart-title">${title}</div><svg viewBox="0 0 320 320" class="si-svg">${cells}</svg></div>`;
        };
        chartsWrap.innerHTML =
          buildSvg("Rasi Chart (D1)", data.chart_svg.rasi_boxes, true) +
          buildSvg("Bhava Chalit (Placidus)", data.chart_svg.bhava_boxes, false);

        chartsWrap.querySelectorAll(".si-planet-chip").forEach(el => {
          el.addEventListener("mouseenter", e => {
            if (!tooltip) return;
            tooltip.textContent = el.getAttribute("data-tip");
            tooltip.style.display = "block";
          });
          el.addEventListener("mousemove", e => {
            if (!tooltip) return;
            tooltip.style.left = (e.clientX + 12) + "px";
            tooltip.style.top = (e.clientY + 12) + "px";
          });
          el.addEventListener("mouseleave", () => {
            if (tooltip) tooltip.style.display = "none";
          });
        });
      }

      // #3 Current Transits & Ruling Planets (RP)
      const rpGrid = document.getElementById("rp-grid");
      const trBody = document.getElementById("transits-tbody");
      if (data.transits_rp && rpGrid && trBody) {
        const tsEl = document.getElementById("rp-timestamp");
        if (tsEl) tsEl.textContent = `Snapshot taken: ${data.transits_rp.timestamp}`;
        const rp = data.transits_rp.ruling_planets;
        const rpItems = [
          ["Day Lord", rp.day_lord],
          ["Moon Sign / Star / Sub", `${rp.moon_sign_lord} / ${rp.moon_star_lord} / ${rp.moon_sub_lord}`],
          ["Lagna Sign / Star / Sub", `${rp.lagna_sign_lord} / ${rp.lagna_star_lord} / ${rp.lagna_sub_lord}`],
        ];
        rpGrid.innerHTML = rpItems.map(([k, v]) => `<div class="rp-pill"><div class="rp-label">${k}</div><div class="rp-val">${v}</div></div>`).join("");
        trBody.innerHTML = data.transits_rp.transits.map(t => `
          <tr>
            <td><strong>${t.planet}</strong></td>
            <td>${t.sign} ${t.deg}°</td>
            <td>H${t.natal_bhava}</td>
            <td>${t.nakshatra}</td>
            <td>${t.star_lord}</td>
            <td>${t.sub_lord}</td>
          </tr>
        `).join("");
      }

      // #5 Ayanamsa Diff
      const diffBody = document.getElementById("ayanamsa-diff-tbody");
      if (data.ayanamsa_diff && diffBody) {
        diffBody.innerHTML = data.ayanamsa_diff.map(d => `
          <tr class="${d.flipped ? "diff-flip" : ""}">
            <td>Cusp ${d.cusp}</td>
            <td>${d.kp_sign} ${d.kp_deg}°</td>
            <td>${d.kp_sub}</td>
            <td>${d.lahiri_sign} ${d.lahiri_deg}°</td>
            <td>${d.lahiri_sub}</td>
            <td>${d.flipped ? "FLIPPED" : "Same"}</td>
          </tr>
        `).join("");
      }

      // #4 Export Peak Dates (.ics) Button inside Exact Trigger Dates header
      const exactHeader = document.querySelector("#sec-exact-dates .card-header");
      if (exactHeader && !document.getElementById("btn-export-ics")) {
        const btn = document.createElement("button");
        btn.id = "btn-export-ics";
        btn.type = "button";
        btn.className = "btn-ics";
        btn.textContent = "Export .ics";
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Jyotish Compass//KP Astrology//EN"];
          const topic = (data.meta && data.meta.topic) || "KP";
          (data.exact_dates || []).forEach((d, idx) => {
            const dt = (d.date || "").replace(/-/g, "");
            if (!dt) return;
            lines.push("BEGIN:VEVENT");
            lines.push(`UID:kp-${topic}-${dt}-${idx}@jyotishcompass`);
            lines.push(`DTSTART;VALUE=DATE:${dt}`);
            lines.push(`SUMMARY:${topic} Peak Trigger (${d.strength_pct}% / ${d.score} pts)`);
            lines.push(`DESCRIPTION:${(d.reasons || "").replace(/\\n/g, " ")}`);
            lines.push("END:VEVENT");
          });
          lines.push("END:VCALENDAR");
          const blob = new Blob([lines.join("\\r\\n")], { type: "text/calendar;charset=utf-8" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `kp_peak_dates_${topic.toLowerCase()}.ics`;
          a.click();
          URL.revokeObjectURL(url);
        });
        exactHeader.appendChild(btn);
      }
    }
"""


def main() -> None:
    # 1. CSS
    if CSS_FILE.exists():
        css = CSS_FILE.read_text(encoding="utf-8")
        if "/* === Enhancements #2 #3 #4 #5 === */" not in css:
            backup_and_write(CSS_FILE, css.rstrip() + "\n" + CSS_EXTRA, "Added SVG, RP, Diff, ICS & @media print CSS")

    # 2. HTML cards
    if OUTLOOK_FILE.exists():
        html = OUTLOOK_FILE.read_text(encoding="utf-8")
        if 'id="sec-birth-charts"' not in html:
            backup_and_write(OUTLOOK_FILE, html.rstrip() + "\n" + HTML_CARDS, "Added Birth Charts, Transits/RP & Ayanamsa Diff cards")

    # 3. Sidebar links
    if SIDEBAR_FILE.exists():
        sb = SIDEBAR_FILE.read_text(encoding="utf-8")
        if 'href="#sec-birth-charts"' not in sb and "</nav>" in sb:
            links = (
                '        <a class="nav-link" href="#sec-birth-charts"><span>Birth Charts</span></a>\n'
                '        <a class="nav-link" href="#sec-transits-rp"><span>Transits &amp; RP</span></a>\n'
                '        <a class="nav-link" href="#sec-ayanamsa-diff"><span>KP vs Lahiri</span></a>\n'
            )
            backup_and_write(SIDEBAR_FILE, sb.replace("</nav>", links + "      </nav>", 1), "Added sidebar links for new sections")

    # 4. JS renderer
    if SCRIPTS_FILE.exists():
        js = SCRIPTS_FILE.read_text(encoding="utf-8")
        if "function renderEnhancements(" not in js and "initDashboard(DATA);" in js:
            new_js = js.replace(
                "initDashboard(DATA);",
                JS_EXTRA + "\n    initDashboard(DATA);\n    renderEnhancements(DATA);",
                1,
            )
            backup_and_write(SCRIPTS_FILE, new_js, "Added SVG, RP, Diff & .ics JS renderer")

    print("\nNow wire kp_astro/enhancements.py inside kp_astro/dashboard_builder.py (or kp_engine.py):")
    print("  from .enhancements import build_chart_svg_data, compute_transits_and_rp, compute_ayanamsa_diff")
    print("  report['chart_svg'] = build_chart_svg_data(planets, cusps, planet_info, planet_houses)")
    print("  report['transits_rp'] = compute_transits_and_rp(birth_cfg, engine_cfg, cusps)")
    print("  report['ayanamsa_diff'] = compute_ayanamsa_diff(birth_cfg, engine_cfg)")
    print("\nThen run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()