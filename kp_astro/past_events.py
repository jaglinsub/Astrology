"""
kp_astro/past_events.py
Astrologer-grade Major Past Events analyzer using KP Cusp Sub-Lord promise gating
and classical 12th-house negation triads.
"""

from datetime import datetime
from .dasha_timing import generate_dasha_periods

# Format: (id, domain, label, primary_cusp, required_houses, min_hits, rationale)
POSITIVE_EVENT_RULES = [
    ("edu_peak",    "Education",     "Academic Peak / Degree / Distinction",   9,  {4, 9, 11},     3, "4-9-11 alignment brings graduation, honors, or higher-ed milestones."),
    ("edu_exam",    "Education",     "Competitive Exam / Scholarship Win",     6,  {4, 6, 9, 11},  3, "6th house overcomes competition; 4-9-11 delivers the seat/rank."),
    ("first_job",   "Career",        "First-Time Job / Career Entry",          6,  {2, 6, 10, 11}, 3, "Service (6), profession (10), and income (2, 11) align."),
    ("promotion",   "Career",        "Promotion / Authority & Status Rise",   10,  {6, 10, 11},    3, "Pure 6-10-11 elevation triad with minimal breaks."),
    ("job_change",  "Career",        "Job Change / Better Opportunity",       10,  {5, 9, 10, 11}, 3, "5th ends prior role; 9-10-11 transitions to higher scope."),
    ("business",    "Career",        "Independent Business / Trade Launch",    7,  {2, 7, 10, 11}, 3, "7th brings clients/trade; 2-10-11 generates profit."),
    ("windfall",    "Wealth",        "Bonus / Windfall / Speculative Gain",   11,  {2, 5, 6, 11},  3, "5th (speculation/skill) + 6th (others' money) flowing into 2-11."),
    ("debt_clear",  "Wealth",        "Debt Clearance / Loan Recovery",         6,  {2, 6, 11},     3, "6th house loan/debt converts into 2-11 recovery."),
    ("property",    "Assets",        "Property / Home / Vehicle Purchase",     4,  {4, 11, 12},    3, "4th (asset) + 11th (gain) + 12th (capital investment)."),
    ("marriage",    "Relationships", "Marriage / Permanent Union",             7,  {2, 7, 11},     3, "Classical 2-7-11 marital promise fully activated."),
    ("romance",     "Relationships", "Love / Deep Romantic Relationship",      5,  {5, 7, 11},     3, "5th (romance/attraction) backed by 7-11 partnership."),
    ("child_birth", "Family",        "Child Birth / Family Addition",          5,  {2, 5, 11},     3, "Classical 2-5-11 childbirth triad activated."),
    ("foreign",     "Travel",        "Foreign Travel / Overseas Relocation",  12,  {3, 9, 12},     3, "3rd (leaving home) + 9th (long travel) + 12th (abroad)."),
    ("relocation",  "Travel",        "Domestic Relocation / City Shift",       3,  {3, 4, 11},     3, "3rd (change of base) + 4th (new residence)."),
    ("recovery",    "Health",        "Recovery from Illness / Vitality Surge", 1,  {1, 5, 11},     3, "5th (12th from 6th) clears disease; 1-11 restore health."),
]

NEGATIVE_EVENT_RULES = [
    ("marr_delay",  "Relationships", "Marriage Delay / Unmarried Stretch",     7,  {1, 6, 10},     3, "Exact 12th-house negation of 2-7-11 marital promise."),
    ("divorce",     "Relationships", "Divorce / Marital Separation",           7,  {1, 6, 10, 12}, 3, "Separation (1-6-10) compounded by 12th (isolation)."),
    ("child_delay", "Family",        "Child Delay / Progeny Concern",          5,  {1, 4, 10},     3, "Exact 12th-house negation of 2-5-11 childbirth promise."),
    ("job_loss",    "Career",        "Job Loss / Layoff / Sudden Exit",       10,  {1, 5, 9, 12},  3, "5th ends 6th (service); 9th ends 10th (status); 12th = exit."),
    ("fin_loss",    "Wealth",        "Major Financial Loss / Cash Crunch",     2,  {5, 8, 12},     3, "8th (sudden loss) + 12th (outflow) straining reserves."),
    ("debt_trap",   "Wealth",        "Heavy Debt / Loan Burden",               6,  {6, 8, 12},     3, "Liabilities rising with delayed returns."),
    ("prop_dispute","Assets",        "Property Dispute / Sale at Loss",        4,  {3, 5, 8, 12},  3, "3rd (12th from 4th) detaches asset; 8-12 bring friction."),
    ("legal",       "Legal",         "Legal Notice / Litigation / Disputes",   6,  {6, 8, 12},     3, "Classical 6-8-12 dispute, penalty, or court-case triad."),
    ("reputation",  "Status",        "Defamation / Sudden Shock to Status",    8,  {8, 10, 12},    3, "8th (humiliation/shock) hitting 10th (public standing)."),
    ("bad_health",  "Health",        "Health Condition / Hospitalization",     1,  {1, 6, 8, 12},  3, "1st (body) drawn into 6 (illness), 8 (chronic), 12 (hospital)."),
    ("surgery",     "Health",        "Accident / Sudden Injury / Surgery",     8,  {1, 6, 8},      3, "Sudden physical impact or surgical intervention triad."),
    ("bereavement", "Family",        "Family Separation / Major Loss",         2,  {2, 7, 8, 12},  3, "8/12 hits impacting close family houses."),
]


def _check_cusp_promise(cusp_eval: dict | None, cusp_num: int, req_houses: set) -> bool:
    if not cusp_eval or cusp_num not in cusp_eval:
        return True  # fallback if cusp_eval not passed
    sig_houses = set(cusp_eval[cusp_num].get("signifies_houses", []))
    return len(sig_houses & req_houses) >= 1


LEVEL_WEIGHTS = {"A": 6.0, "B": 4.5, "C": 1.5, "D": 1.0}

def _score_rules(active_lords: list, levels: dict, rules: list, cusp_eval: dict | None) -> list:
    hits = []
    for rule_id, domain, label, cusp_num, req_houses, min_hits, rationale in rules:
        # 1. Compute Level-weighted score for each active lord against required houses
        raw_pts = 0.0
        matched = set()
        for h in req_houses:
            h_lvls = levels.get(h, {})
            best_lvl_pt = 0.0
            for lord in active_lords:
                for lvl, wt in LEVEL_WEIGHTS.items():
                    if lord in h_lvls.get(lvl, []) and wt > best_lvl_pt:
                        best_lvl_pt = wt
                        matched.add(h)
            raw_pts += best_lvl_pt

        if len(matched) < min_hits:
            continue

        # 2. Scale against theoretical max (all required houses hit at Level A = 6.0)
        max_pts = len(req_houses) * LEVEL_WEIGHTS["A"]
        pct = (raw_pts / max_pts) * 100.0

        # 3. Gate by Cusp Sub-Lord (CSL) promise
        csl_ok = _check_cusp_promise(cusp_eval, cusp_num, req_houses)
        if not csl_ok:
            pct *= 0.45

        pct = min(99, max(5, round(pct)))
        confidence = "HIGH" if (csl_ok and pct >= 65) else ("MODERATE" if (csl_ok and pct >= 40) else "LOW")

        hits.append({
            "id": rule_id,
            "domain": domain,
            "label": label,
            "matched_houses": sorted(matched),
            "strength_pct": pct,
            "confidence": confidence,
            "detail": rationale,
        })

    conf_rank = {"HIGH": 3, "MODERATE": 2, "LOW": 1}
    hits.sort(key=lambda x: (-conf_rank[x["confidence"]], -x["strength_pct"], x["label"]))
    return hits

def build_past_events_report(
    birth_cfg: dict,
    engine_cfg: dict,
    past_cfg: dict,
    planets: dict,
    planet_houses: dict,
    cusp_eval: dict | None = None,
    levels: dict | None = None,
) -> dict:
    """Builds a year-by-year list of major Positive and Negative KP past events with CSL gating."""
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
            if (eff_e - eff_s).days < 10:
                continue

            active_lords = chain[1:] if len(chain) > 1 else chain
            active_houses = set()
            for lord in active_lords:
                active_houses.update(planet_houses.get(lord, set()))

            chain_str = "-".join(chain)
            if len(dominant_chains) < 3 and chain_str not in dominant_chains:
                dominant_chains.append(chain_str)

            for ev in _score_rules(active_lords, levels or {}, POSITIVE_EVENT_RULES, cusp_eval):
                prev = pos_map.get(ev["id"])
                if not prev or ev["strength_pct"] > prev["strength_pct"]:
                    pos_map[ev["id"]] = {**ev, "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}", "chain": chain_str}

            for ev in _score_rules(active_lords, levels or {}, NEGATIVE_EVENT_RULES, cusp_eval):
                prev = neg_map.get(ev["id"])
                if not prev or ev["strength_pct"] > prev["strength_pct"]:
                    neg_map[ev["id"]] = {**ev, "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}", "chain": chain_str}

        positives = sorted(pos_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))[:5]
        negatives = sorted(neg_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))[:5]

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