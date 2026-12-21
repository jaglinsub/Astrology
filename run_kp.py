import argparse
from pathlib import Path
from kp_astro.config_loader import load_config_from_properties
from kp_astro.console_printer import print_console_report
from kp_astro.dashboard_builder import get_kp_report_data, export_dashboard


def _resolve_output_html() -> str:
    return str(Path(__file__).parent / "kp_report_out.html")


def parse_args():
    parser = argparse.ArgumentParser(description="Run KP Astrology Engine and build HTML dashboard.")
    parser.add_argument("--profile", type=str, default=None, help="Profile section name in kp_config.properties")
    parser.add_argument("--topic", type=str, default=None, help="Override topic (e.g., marriage, job, finance)")
    parser.add_argument("--no-open", action="store_true", help="Generate HTML without opening the browser")
    return parser.parse_args()


def main(args):
    active_config = load_config_from_properties("kp_config.properties", active_profile=args.profile)
    if args.topic:
        active_config["query"]["topic"] = args.topic.lower()

    report = get_kp_report_data(active_config)
    print_console_report(report)
    export_dashboard(
        report,
        templates_dir="templates",
        output_path=_resolve_output_html(),
        open_browser=not args.no_open,
    )


if __name__ == "__main__":
    main(parse_args())