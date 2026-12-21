import configparser, re
from pathlib import Path

def _resolve_output_html(cfg_path="kp_config.properties"):
    prop_path = Path(cfg_path)
    if not prop_path.is_absolute():
        prop_path = Path(__file__).resolve().parent / prop_path

    c = configparser.ConfigParser()
    c.read(prop_path, encoding="utf-8")
    raw = ""
    if "profile" in c:
        raw = c["profile"].get("active_profile", "").strip()
    if not raw and "birth" in c:
        raw = c["birth"].get("active_profile", "").strip() or c["birth"].get("name", "").strip()
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", raw).strip("_")
    return f"kp_report_out_{safe}.html" if safe else "kp_report_out.html"

"""
run_kp.py
Entry point for the modular KP Astrology engine and dashboard generator.
"""

from kp_astro.config_loader import load_config_from_properties
from kp_astro.console_printer import print_console_report
from kp_astro.dashboard_builder import export_dashboard, get_kp_report_data


def main():
    # Switch profiles either via kp_config.properties (`active_profile = ...` or `[birth] name = ...`)
    # or by passing active_profile="Mitra" / "Pavii" / "Dhanya" / "Jag" here:
    active_profile = None
    active_config = load_config_from_properties("kp_config.properties", active_profile=active_profile)
    report = get_kp_report_data(active_config)
    print_console_report(report)
    export_dashboard(report, templates_dir="templates", output_path=_resolve_output_html())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="KP Astrology Engine & Dashboard Generator")
    parser.add_argument("--profile", type=str, help="Override active profile name")
    parser.add_argument("--topic", type=str, help="Override topic (e.g., job, marriage, education, health)")
    parser.add_argument("--no-open", action="store_true", help="Generate HTML without opening browser")
    args = parser.parse_args()
    main()
