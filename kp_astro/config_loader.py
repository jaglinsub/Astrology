"""
kp_astro/config_loader.py
Loads KP configuration from kp_config.properties and resolves the active profile.
"""

import configparser
from datetime import datetime
from pathlib import Path
from .constants import DEFAULT_CONFIG, BUILT_IN_PROFILES


def _parse_birth_section(section, fallback: dict) -> dict:
    """Helper to parse birth fields from a configparser section."""
    data = dict(fallback)
    if "name" in section and section["name"].strip():
        data["name"] = section["name"].strip()
    dob_str = section.get("dob", data["datetime"].strftime("%Y-%m-%d")).strip()
    tob_str = section.get("tob", data["datetime"].strftime("%H:%M:%S")).strip()
    data["datetime"] = datetime.strptime(f"{dob_str} {tob_str}", "%Y-%m-%d %H:%M:%S")
    data["tz_offset_hours"] = section.getfloat("tz_offset_hours", data["tz_offset_hours"])
    data["lat"] = section.getfloat("lat", data["lat"])
    data["lon"] = section.getfloat("lon", data["lon"])
    return data


def load_config_from_properties(
    filepath: str = "kp_config.properties",
    active_profile: str = None,
) -> dict:
    """
    Loads KP configuration from kp_config.properties and resolves the active profile.

    Profile resolution priority:
      1. Explicit `active_profile` argument passed to load_config_from_properties(...)
      2. `active_profile = ...` inside `[birth]` or `[profile]` in kp_config.properties
      3. `[birth] name = ...` in kp_config.properties (used directly as the active profile key)

    Matching profile section lookup (case-insensitive):
      - Looks for `[profile.<name>]` or `[<name>]` in kp_config.properties (e.g. `[profile.Mitra]` or `[Mitra]`)
      - Falls back to `BUILT_IN_PROFILES` or `[birth]` values, and ensures `cfg["birth"]["name"]` reflects the active profile.
    """
    prop_path = Path(filepath)
    if not prop_path.is_absolute():
        # Resolve relative to project root (parent of kp_astro/)
        project_root = Path(__file__).resolve().parent.parent
        candidate_root = project_root / prop_path
        if candidate_root.exists():
            prop_path = candidate_root
        else:
            prop_path = Path.cwd() / prop_path

    if not prop_path.exists():
        raise FileNotFoundError(f"Properties file not found: {prop_path}")

    parser = configparser.ConfigParser()
    parser.read(prop_path, encoding="utf-8")

    cfg = {
        "birth": dict(DEFAULT_CONFIG["birth"]),
        "engine": dict(DEFAULT_CONFIG["engine"]),
        "query": dict(DEFAULT_CONFIG["query"]),
        "outlook": dict(DEFAULT_CONFIG["outlook"]),
        "past_events": dict(DEFAULT_CONFIG["past_events"]),
    }

    # Build a case-insensitive map of all sections in the properties file
    section_lookup = {sec.lower(): sec for sec in parser.sections()}

    # 1. Load base [birth] section first if present
    if "birth" in section_lookup:
        b_sec = parser[section_lookup["birth"]]
        cfg["birth"] = _parse_birth_section(b_sec, cfg["birth"])

    # 2. Determine active_profile:
    #    Priority: function arg -> [profile] active_profile -> [birth] active_profile -> [birth] name
    resolved_profile = active_profile
    if not resolved_profile and "profile" in section_lookup:
        resolved_profile = parser[section_lookup["profile"]].get("active_profile", "").strip()
    if not resolved_profile and "birth" in section_lookup:
        resolved_profile = parser[section_lookup["birth"]].get("active_profile", "").strip()
    if not resolved_profile:
        resolved_profile = cfg["birth"]["name"].strip()

    profile_key = resolved_profile.lower()

    # 3. Apply profile-specific overrides if a matching profile section or built-in preset exists
    matched_section = None
    for candidate in (f"profile.{profile_key}", f"birth.{profile_key}", profile_key):
        if candidate in section_lookup and candidate != "birth":
            matched_section = parser[section_lookup[candidate]]
            break

    if profile_key in BUILT_IN_PROFILES:
        cfg["birth"] = dict(BUILT_IN_PROFILES[profile_key])

    if matched_section is not None:
        cfg["birth"] = _parse_birth_section(matched_section, cfg["birth"])

    # Always synchronize [birth] name with the active profile label
    if matched_section is None or "name" not in matched_section:
        if profile_key in BUILT_IN_PROFILES:
            cfg["birth"]["name"] = BUILT_IN_PROFILES[profile_key]["name"]
        elif resolved_profile:
            cfg["birth"]["name"] = resolved_profile

    cfg["birth"]["active_profile"] = cfg["birth"]["name"]

    # 4. Load [engine], [query], [outlook] sections
    if "engine" in section_lookup:
        e = parser[section_lookup["engine"]]
        cfg["engine"]["ayanamsa"] = e.get("ayanamsa", cfg["engine"]["ayanamsa"]).upper()
        cfg["engine"]["node_type"] = e.get("node_type", cfg["engine"]["node_type"]).upper()
        cfg["engine"]["year_days"] = e.getfloat("year_days", cfg["engine"]["year_days"])

    if "query" in section_lookup:
        q = parser[section_lookup["query"]]
        cfg["query"]["topic"] = q.get("topic", cfg["query"]["topic"]).lower()
        if "window_start" in q:
            cfg["query"]["window_start"] = datetime.strptime(q["window_start"], "%Y-%m-%d")
        if "window_end" in q:
            cfg["query"]["window_end"] = datetime.strptime(q["window_end"], "%Y-%m-%d")
        cfg["query"]["dasha_depth"] = q.getint("dasha_depth", cfg["query"]["dasha_depth"])
        cfg["query"]["top_n_dates"] = q.getint("top_n_dates", cfg["query"]["top_n_dates"])
        cfg["query"]["enable_transit_match"] = q.getboolean("enable_transit_match", cfg["query"]["enable_transit_match"])
        cfg["query"]["filter_favorable_only"] = q.getboolean("filter_favorable_only", cfg["query"]["filter_favorable_only"])

    if "outlook" in section_lookup:
        o = parser[section_lookup["outlook"]]
        cfg["outlook"]["outlook_years"] = max(1, o.getint("outlook_years", cfg["outlook"]["outlook_years"]))
        cfg["outlook"]["outlook_start"] = o.get("outlook_start", cfg["outlook"]["outlook_start"]).strip()
        cfg["outlook"]["outlook_dasha_depth"] = max(2, min(4, o.getint("outlook_dasha_depth", cfg["outlook"]["outlook_dasha_depth"])))
        cfg["outlook"]["outlook_topics"] = o.get("outlook_topics", cfg["outlook"]["outlook_topics"]).strip().lower()
        if "yearly_summary_years" in o and o.get("yearly_summary_years", "").strip():
            cfg["outlook"]["yearly_summary_years"] = max(1, o.getint("yearly_summary_years"))
        else:
            cfg["outlook"]["yearly_summary_years"] = cfg["outlook"]["outlook_years"]

        cfg["outlook"]["yearly_summary_start"] = o.get("yearly_summary_start", "").strip()

    if "past_events" in section_lookup:
        pe = parser[section_lookup["past_events"]]
        cfg["past_events"]["years"] = max(1, pe.getint("years", cfg["past_events"]["years"]))
        cfg["past_events"]["end_year"] = pe.getint("end_year", cfg["past_events"]["end_year"])
        cfg["past_events"]["dasha_depth"] = max(2, min(4, pe.getint("dasha_depth", cfg["past_events"]["dasha_depth"])))

        # New conviction & deduplication knobs
        cfg["past_events"]["max_pos_per_year"] = max(1, pe.getint("max_pos_per_year", 2))
        cfg["past_events"]["max_neg_per_year"] = max(1, pe.getint("max_neg_per_year", 2))
        cfg["past_events"]["min_strength_pct"] = pe.getint("min_strength_pct", 68)
        cfg["past_events"]["min_confidence"] = pe.get("min_confidence", "HIGH").strip().upper()
        cfg["past_events"]["strict_triad"] = pe.getboolean("strict_triad", False)
        cfg["past_events"]["require_csl_promise"] = pe.getboolean("require_csl_promise", True)
        cfg["past_events"]["suppress_repeat_years"] = pe.getboolean("suppress_repeat_years", True)
        cfg["past_events"]["repeat_score_delta"] = pe.getint("repeat_score_delta", 12)
        cfg["past_events"]["life_stage_filter"] = pe.getboolean("life_stage_filter", True)
        cfg["past_events"]["max_early_life_age"] = pe.getint("max_early_life_age", 30)
        
    return cfg
