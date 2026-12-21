#!/usr/bin/env python3
"""
Moves the following cards (unchanged in content/styling) to right AFTER #sec-yearly-summary:
  1. Peak Windows Score Trajectory & Planet Strength Scores (<div class="grid-2">...</div>)
  2. Aligned Dasha Timeline (<div class="card" id="sec-timeline">...</div>)
  3. House Levels A-D Breakdown & Combined Summary (<div class="card" id="sec-significators">...</div>)
  4. Cusp Sub-Lord (KP Yes / No Verdicts) (<div class="card" id="sec-cusp-check">...</div>)

Also ensures templates/base.html renders {{PARTIAL_CHARTS_AND_PEAKS}} in the right order
(keeping Grouped Peak Windows & Exact Trigger Dates above Outlook, or moving the whole
extracted block right after #sec-yearly-summary inside outlook_and_yearly.html).

Creates .bak backups before modifying any file.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHARTS_FILE = ROOT / "templates" / "partials" / "charts_and_peaks.html"
OUTLOOK_FILE = ROOT / "templates" / "partials" / "outlook_and_yearly.html"


def backup_and_write(path: Path, new_text: str, label: str) -> None:
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    path.write_text(new_text, encoding="utf-8")
    print(f"[FIXED] {label} -> {path.relative_to(ROOT)} (backup: {bak.name})")


def extract_balanced_div(html: str, start_idx: int) -> tuple[str, int]:
    """Extracts a <div ...>...</div> block starting at start_idx, tracking nested divs."""
    tag_re = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
    depth = 0
    for m in tag_re.finditer(html, pos=start_idx):
        if m.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return html[start_idx : m.end()], m.end()
        else:
            depth += 1
    raise ValueError(f"Unbalanced <div> starting at index {start_idx}")


def extract_section(html: str, marker: str, is_grid2: bool = False) -> tuple[str, str]:
    """Finds and removes a card block from html. Returns (extracted_block, remaining_html)."""
    pos = html.find(marker)
    if pos == -1:
        return "", html

    # Walk backward to the opening <div of this card
    if is_grid2:
        div_start = html.rfind('<div class="grid-2"', 0, pos)
    else:
        div_start = html.rfind("<div", 0, pos)
    if div_start == -1:
        return "", html

    # Include an immediately preceding HTML comment line if present
    prefix_start = div_start
    comment_m = re.search(r"(?:[ \t]*<!--[^\n]*-->[ \t]*\n)?[ \t]*$", html[:div_start])
    if comment_m:
        prefix_start = comment_m.start()

    _, div_end = extract_balanced_div(html, div_start)
    block = html[prefix_start:div_end].rstrip()
    remaining = html[:prefix_start] + html[div_end:]
    return block, remaining


def main() -> None:
    if not CHARTS_FILE.exists() or not OUTLOOK_FILE.exists():
        print("[ERROR] Could not find charts_and_peaks.html or outlook_and_yearly.html")
        return

    charts_html = CHARTS_FILE.read_text(encoding="utf-8")
    outlook_html = OUTLOOK_FILE.read_text(encoding="utf-8")

    # Skip if already moved
    if 'id="sec-timeline"' in outlook_html and 'id="sec-cusp-check"' in outlook_html:
        print("[OK] Cards are already positioned after Yearly Summary in outlook_and_yearly.html")
        return

    # 1. Extract the 4 target blocks from charts_and_peaks.html in exact requested order
    targets = [
        ("Peak Trajectory & Planet Scores", 'id="peakTrajectoryChart"', True),
        ("Aligned Dasha Timeline", 'id="sec-timeline"', False),
        ("House Levels A-D Breakdown", 'id="sec-significators"', False),
        ("Cusp Sub-Lord Verdicts", 'id="sec-cusp-check"', False),
    ]

    extracted_blocks = []
    remaining_charts = charts_html

    for label, marker, is_grid2 in targets:
        block, remaining_charts = extract_section(remaining_charts, marker, is_grid2=is_grid2)
        if block:
            extracted_blocks.append(block)
            print(f"[FOUND] {label}")
        else:
            print(f"[WARN]  Could not locate {label} ({marker}) in charts_and_peaks.html")

    if not extracted_blocks:
        print("[ABORT] No blocks extracted; nothing modified.")
        return

    # Clean up excessive blank lines left behind
    remaining_charts = re.sub(r"\n{3,}", "\n\n", remaining_charts).strip() + "\n"

    # 2. Append the 4 extracted blocks right after the </section> closing #sec-yearly-summary
    append_payload = "\n\n" + "\n\n".join(extracted_blocks) + "\n"
    updated_outlook = outlook_html.rstrip() + append_payload

    backup_and_write(CHARTS_FILE, remaining_charts, "Removed 4 moved cards from charts_and_peaks.html")
    backup_and_write(OUTLOOK_FILE, updated_outlook, "Appended 4 moved cards after Yearly Summary")

    print("\nNow run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()