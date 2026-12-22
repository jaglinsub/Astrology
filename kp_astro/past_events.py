"""
kp_astro/past_events.py
Year-by-year Major Past Events analyzer (Positive & Negative) using KP Dasha house combinations.
"""

from datetime import datetime
from .dasha_timing import generate_dasha_periods

# Each rule: (id, label, required_houses, min_hits, detail)
POSITIVE_EVENT_RULES = [
    ("education",   "Major Achievement in Education",          {4, 9, 11},     2, "Strong 4/9/11 alignment for degrees, exams, or certifications."),
    ("marriage",    "Marriage / Committed Union",              {2, 7, 11},     3, "Full 2-7-11 marital promise activated."),
    ("child_birth", "Child Birth / Family Expansion",          {2, 5, 11},     3, "Classical 2-5-11 childbirth houses active."),
    ("first_job",   "First-Time Job / Career Entry",           {2, 6, 10, 11}, 3, "Service, income & gain houses (2/6/10/11) align strongly."),
    ("job_change",  "New Job Change / Role Shift",             {5, 9, 10},     3, "5/9/10 transition houses indicate role or employer shift."),
    ("promotion",   "Promotion, Recognition & Status Rise",    {6, 10, 11},    3, "High-visibility career gains (6-10-11) activated."),
]

NEGATIVE_EVENT_RULES = [
    ("marriage_delay", "Delayed Marriage / Unmarried Stretch",   {1, 6, 10},     3, "1-6-10 houses negate 2-7-11 marital timing."),
    ("divorce",        "Divorce / Marital Separation",           {1, 6, 10, 12}, 3, "Strong separation combination (1/6/10/12) active."),
    ("child_issue",    "Child Delay / Child Health Concern",     {5, 6, 8, 12},  3, "5th house afflicted by 6/8/12 — delay or child wellness care."),
    ("fin_impact",     "Major Financial Impact / Loss",          {5, 8, 12},     3, "8/12 outflow with 5th house dip suggests financial strain."),
    ("legal_issues",   "Unlawful / Legal / Litigation Issues",   {6, 8, 12},     3, "6-8-12 triad signals disputes, penalties, or legal friction."),
    ("bad_health",     "Bad Health Conditions / Hospitalization",{1, 6, 8, 12},  3, "1st house linked with 6/8/12 — low vitality or health care."),
]


def _score_rules(active_houses: set, rules: list) -> list:
    hits = []
    for rule_id, label, req_houses, min_hits, detail in rules:
        matched = sorted(active_houses & req_houses)
        if len(matched) >= min_hits:
            strength = round((len(matched) / len(req_houses)) * 100)
            hits.append({
                "id": rule_id,
                "label": label,
                "matched_houses": matched,
                "strength_pct": strength,
                "detail": detail,
            })
    hits.sort(key=lambda x: (-x["strength_pct"], x["label"]))
    return hits


def build_past_events_report(
    birth_cfg: dict,
    engine_cfg: dict,
    past_cfg: dict,
    planets: dict,
    planet_houses: dict,
) -> dict:
    """Builds a year-by-year list of major Positive and Negative KP past events."""
    years_count = max(1, int(past_cfg.get("years", 10)))
    end_year = int(past_cfg.get("end_year") or 0)
    if end_year <= 0:
        end_year = datetime.now().year
    start_year = end_year - years_count + 1
    depth = max(2, min(4, int(past_cfg.get("dasha_depth", 3))))

    span_start = datetime(start_year, 1, 1)
    span_end = datetime(end_year, 12, 31)

    periods = generate_dasha_periods(
        birth_cfg["datetime"],
        planets["Chandra"],
        engine_cfg["year_days"],
        span_start,
        span_end,
        max_depth=depth,
    )

    entries = []
    for yr in range(start_year, end_year + 1):
        yr_start = datetime(yr, 1, 1)
        yr_end = datetime(yr, 12, 31)

        pos_map = {}
        neg_map = {}
        dominant_chains = []

        for chain, p_s, p_e in periods:
            eff_s = max(yr_start, p_s)
            eff_e = min(yr_end, p_e)
            dur = (eff_e - eff_s).days
            if dur < 10:
                continue

            active_lords = chain[1:] if len(chain) > 1 else chain
            active_houses = set()
            for lord in active_lords:
                active_houses.update(planet_houses.get(lord, set()))

            chain_str = "-".join(chain)
            if len(dominant_chains) < 3 and chain_str not in dominant_chains:
                dominant_chains.append(chain_str)

            for ev in _score_rules(active_houses, POSITIVE_EVENT_RULES):
                prev = pos_map.get(ev["id"])
                if not prev or ev["strength_pct"] > prev["strength_pct"]:
                    pos_map[ev["id"]] = {**ev, "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}", "chain": chain_str}

            for ev in _score_rules(active_houses, NEGATIVE_EVENT_RULES):
                prev = neg_map.get(ev["id"])
                if not prev or ev["strength_pct"] > prev["strength_pct"]:
                    neg_map[ev["id"]] = {**ev, "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}", "chain": chain_str}

        positives = sorted(pos_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))[:4]
        negatives = sorted(neg_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))[:4]

        entries.append({
            "year": yr,
            "chains": dominant_chains,
            "positives": positives,
            "negatives": negatives,
        })

    return {
        "years": years_count,
        "start_year": start_year,
        "end_year": end_year,
        "entries": entries,
    }