"""
kp_astro — Modular KP Astrology Calculation & Dashboard Package
"""

from .config_loader import load_config_from_properties
from .dashboard_builder import get_kp_report_data, export_dashboard
from .console_printer import print_console_report

__all__ = ["load_config_from_properties", "get_kp_report_data", "export_dashboard", "print_console_report"]
