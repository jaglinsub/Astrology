#!/usr/bin/env python3
"""
Reorders <nav class="nav-list"> links in templates/partials/sidebar.html
to match the updated dashboard section order.
Creates a .bak backup before modifying.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIDEBAR_FILE = ROOT / "templates" / "partials" / "sidebar.html"

DESIRED_ORDER = [
    "#sec-dashboard",
    "#sec-peak-windows",
    "#sec-exact-dates",
    "#sec-outlook",
    "#sec-body-watchlist",
    "#sec-yearly-summary",
    "#sec-timeline",
    "#sec-significators",
    "#sec-cusp-check",
]


def main() -> None:
    if not SIDEBAR_FILE.exists():
        print("[ERROR] templates/partials/sidebar.html not found")
        return

    text = SIDEBAR_FILE.read_text(encoding="utf-8")

    nav_m = re.search(r'(<nav\s+class="nav-list"[^>]*>)([\s\S]*?)(</nav>)', text)
    if not nav_m:
        print("[ERROR] Could not find <nav class=\"nav-list\">...</nav> in sidebar.html")
        return

    open_tag, nav_body, close_tag = nav_m.groups()

    # Extract every active <a>...</a> link inside <nav> (ignoring commented-out blocks)
    cleaned_body = re.sub(r"<!--[\s\S]*?-->", "", nav_body)
    links = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>[\s\S]*?</a>', cleaned_body)
    full_tags = re.findall(r'(<a\b[^>]*href="([^"]+)"[^>]*>[\s\S]*?</a>)', cleaned_body)

    tag_map = {href: tag for tag, href in full_tags}

    ordered_tags = []
    for href in DESIRED_ORDER:
        if href in tag_map:
            ordered_tags.append(tag_map.pop(href))

    # Append any unexpected extra links at the end so nothing gets lost
    for href, tag in tag_map.items():
        print(f"[INFO] Keeping extra link at end: {href}")
        ordered_tags.append(tag)

    indented = "\n".join("        " + t.strip() for t in ordered_tags)
    new_nav = f"{open_tag}\n{indented}\n      {close_tag}"
    new_text = text[: nav_m.start()] + new_nav + text[nav_m.end() :]

    bak = SIDEBAR_FILE.with_suffix(".html.bak")
    shutil.copy2(SIDEBAR_FILE, bak)
    SIDEBAR_FILE.write_text(new_text, encoding="utf-8")

    print(f"[FIXED] Reordered {len(ordered_tags)} sidebar links (backup: {bak.name})")
    print("Now run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()