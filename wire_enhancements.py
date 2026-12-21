#!/usr/bin/env python3
"""
Automatically wires kp_astro/enhancements.py into get_kp_report_data()
so chart_svg, transits_rp, and ayanamsa_diff are included in the report JSON.
Creates a .bak backup before modifying any file.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def find_report_file() -> Path | None:
    candidates = [
        ROOT / "kp_astro" / "dashboard_builder.py",
        ROOT / "kp_astro" / "report_builder.py",
        ROOT / "kp_astro" / "engine.py",
        ROOT / "kp_engine.py",
    ]
    for p in candidates:
        if p.exists() and "def get_kp_report_data(" in p.read_text(encoding="utf-8"):
            return p
    # Fallback search anywhere in kp_astro/
    for p in (ROOT / "kp_astro").rglob("*.py"):
        if "def get_kp_report_data(" in p.read_text(encoding="utf-8"):
            return p
    return None


def main() -> None:
    target = find_report_file()
    if not target:
        print("[ERROR] Could not find `def get_kp_report_data(` in your project.")
        return

    text = target.read_text(encoding="utf-8")
    if "compute_ayanamsa_diff(" in text:
        print(f"[OK] {target.relative_to(ROOT)} already calls enhancements.py")
        return

    # 1. Determine relative vs package import
    in_pkg = target.parent.name == "kp_astro"
    imp_line = (
        "from .enhancements import build_chart_svg_data, compute_transits_and_rp, compute_ayanamsa_diff"
        if in_pkg
        else "from kp_astro.enhancements import build_chart_svg_data, compute_transits_and_rp, compute_ayanamsa_diff"
    )

    # 2. Match the final `return {` inside get_kp_report_data()
    fn_idx = text.find("def get_kp_report_data(")
    return_m = re.search(r"([ \t]+)return\s*\{", text[fn_idx:])
    if not return_m:
        print(f"[ERROR] Could not find `return {{` inside get_kp_report_data() in {target.relative_to(ROOT)}")
        return

    indent = return_m.group(1)
    insert_pos = fn_idx + return_m.start()

    # Check whether `planet_info` and `planet_houses` are unpacked or discarded as `_`
    unpack_m = re.search(
        r"([ \t]+)_,\s*levels,\s*_,\s*cusp_eval\s*=\s*analyze_kp_significators\(planets,\s*cusps\)",
        text[fn_idx:],
    )
    new_text = text
    if unpack_m:
        abs_s = fn_idx + unpack_m.start()
        abs_e = fn_idx + unpack_m.end()
        repl = f"{unpack_m.group(1)}planet_info, levels, planet_houses, cusp_eval = analyze_kp_significators(planets, cusps)"
        new_text = new_text[:abs_s] + repl + new_text[abs_e:]
        # Adjust insert_pos after replacement length delta
        insert_pos += len(repl) - (abs_e - abs_s)

    # Build the payload wrapper so we don't have to alter existing return dict keys
    hook_code = (
        f"{indent}{imp_line}\n"
        f"{indent}_enh_data = {{\n"
        f'{indent}    "chart_svg": build_chart_svg_data(planets, cusps, planet_info, planet_houses),\n'
        f'{indent}    "transits_rp": compute_transits_and_rp(birth_cfg, engine_cfg, cusps),\n'
        f'{indent}    "ayanamsa_diff": compute_ayanamsa_diff(birth_cfg, engine_cfg),\n'
        f"{indent}}}\n"
        f"{indent}return {{\n"
        f"{indent}    **_enh_data,\n"
    )

    ret_abs_start = insert_pos
    ret_abs_end = insert_pos + len(return_m.group(0))
    new_text = new_text[:ret_abs_start] + hook_code + new_text[ret_abs_end:]

    bak = target.with_suffix(target.suffix + ".bak")
    shutil.copy2(target, bak)
    target.write_text(new_text, encoding="utf-8")
    print(f"[FIXED] Wired enhancements.py into {target.relative_to(ROOT)} (backup: {bak.name})")
    print("\nNow run: ~/venvs/kp-astro/bin/python run_kp.py")


if __name__ == "__main__":
    main()