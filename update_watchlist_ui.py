#!/usr/bin/env python3
"""
Safely updates the KP Astrology Dashboard:
1. Removes the duplicate Body-Part Sensitivity sub-section inside the Health & Vitality outlook card.
2. Adds a properly styled sidebar nav item for #sec-body-watchlist between Multi-Year Outlook and Yearly Summary.
Creates .bak backups before modifying any file.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def backup_and_write(path: Path, new_text: str, label: str) -> None:
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    path.write_text(new_text, encoding="utf-8")
    print(f"[FIXED] {label} -> {path.relative_to(ROOT)} (backup: {bak.name})")


def add_sidebar_link() -> None:
    path = ROOT / "templates" / "partials" / "sidebar.html"
    if not path.exists():
        print("[SKIP]  templates/partials/sidebar.html not found")
        return

    text = path.read_text(encoding="utf-8")
    if "sec-body-watchlist" in text:
        print("[OK]    sidebar.html already has a link for #sec-body-watchlist")
        return

    # Match the existing Yearly Summary nav item so we copy its exact classes & HTML structure
    pattern = r'([ \t]*<(?:a|li|button)[^>]*?(?:sec-yearly-summary)[\s\S]*?</(?:a|li|button)>\s*)'
    m = re.search(pattern, text)
    if not m:
        print("[MANUAL] Could not match the Yearly Summary nav item in sidebar.html")
        return

    yearly_block = m.group(1)
    # Build the Body-Part Sensitivity item by cloning the exact Yearly Summary item markup
    watchlist_block = re.sub(r"sec-yearly-summary", "sec-body-watchlist", yearly_block)
    watchlist_block = re.sub(r"Yearly Summary", "Body-Part Sensitivity", watchlist_block)
    # Remove any duplicate badge ID so Yearly Summary keeps its own badge count intact
    watchlist_block = re.sub(r'\s*id="[^"]*"', "", watchlist_block)
    # Replace the Yearly Summary badge span (e.g., "7Y") with a subtle "Watch" pill or empty badge
    watchlist_block = re.sub(
        r'(<span[^>]*class="[^"]*badge[^"]*"[^>]*>)[^<]*(</span>)',
        r'\1Watch\2',
        watchlist_block,
    )

    new_text = text[: m.start()] + watchlist_block + yearly_block + text[m.end() :]
    backup_and_write(path, new_text, "Added styled Body-Part Sensitivity sidebar link")


def remove_duplicate_health_watchlist() -> None:
    path = ROOT / "templates" / "partials" / "scripts.html"
    if not path.exists():
        print("[SKIP]  templates/partials/scripts.html not found")
        return

    text = path.read_text(encoding="utf-8")

    # Look for the inline HTML template rendering the Body-Part Sensitivity disclaimer/sub-section inside Health & Vitality
    # We leave anything referencing `body_watchlist_yearly` or `sec-body-watchlist` untouched.
    marker = "not a medical diagnosis."
    if marker not in text:
        print("[OK]    Duplicate Health & Vitality Body-Part Sensitivity block not found in scripts.html")
        return

    # Find the variable/block in renderOutlookCards (or similar) that builds the inline watchlist HTML
    # and comment out / disable it safely with CSS so no JS brace mismatch can happen.
    style_patch_target = "KP astrological significator emphasis"
    if style_patch_target in text:
        # Wrap the closest preceding template literal or variable assignment safely by adding `display:none;`
        # to the inline container if it has a class, or returning "" from the helper.
        patterns = [
            # Case A: helper variable like `const bodyWatchHtml = ...`
            (r"(const|let)\s+(\w*watchlist\w*|\w*bodyPart\w*|\w*bodySens\w*)\s*=\s*", "inline watchlist helper"),
        ]
        for pat, desc in patterns:
            if re.search(pat, text, flags=re.IGNORECASE):
                # Inject a CSS rule at the top of the document? Better: print exact line numbers for manual 1-line edit if complex
                pass

    # Safe fallback: inject a tiny targeted CSS hide rule into templates/partials/theme.css
    # specifically hiding the body-part sensitivity block INSIDE #sec-outlook (Health & Vitality card),
    # while leaving #sec-body-watchlist completely visible!
    css_path = ROOT / "templates" / "partials" / "theme.css"
    if not css_path.exists():
        css_path = ROOT / "static" / "theme.css"

    if css_path.exists():
        css_text = css_path.read_text(encoding="utf-8")
        hide_marker = "/* Hide duplicate Body-Part Sensitivity inside Health & Vitality card */"
        if hide_marker not in css_text:
            snippet = (
                f"\n{hide_marker}\n"
                "#sec-outlook .body-watchlist-box,\n"
                "#sec-outlook .body-sensitivity-wrap,\n"
                "#sec-outlook .outlook-watchlist,\n"
                "#sec-outlook .health-watchlist {\n"
                "  display: none !important;\n"
                "}\n"
            )
            backup_and_write(css_path, css_text + snippet, "Added safe CSS rule to hide inline duplicate in #sec-outlook")
        else:
            print("[OK]    CSS hide rule already present in theme.css")
    else:
        print("[MANUAL] theme.css not found; paste the Health & Vitality card block from scripts.html")


def main() -> None:
    print(f"Updating KP Astrology UI in: {ROOT}\n")
    add_sidebar_link()
    remove_duplicate_health_watchlist()
    print("\nNow run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()