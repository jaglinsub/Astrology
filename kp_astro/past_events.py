"""
kp_astro/past_events.py
Precision KP Major Past Events analyzer:
- Stage 1: 2-stage Cusp Sub-Lord (CSL) promise gating (target vs. 12th-house negation)
- Stage 2: Full-year Dasha sub-period scanning with Level A-D weighting
- Star-Lord delivery bonus + configurable conviction, life-stage & repeat filters
"""
import swisseph as swe
from .constants import AYANAMSA_MAP
from datetime import datetime
from .constants import LEVEL_WEIGHTS
from .dasha_timing import generate_dasha_periods

# Format: (id, domain, label, primary_cusp, required_houses, neg_houses, min_hits, rationale)
POSITIVE_EVENT_RULES = [
    ("edu_peak",    "Education",     "Academic Peak / Degree / Distinction",   9,  {4, 9, 11},     {3, 8, 10},    3, "4-9-11 alignment brings graduation, honors, or higher-ed milestones."),
    ("edu_exam",    "Education",     "Competitive Exam / Scholarship Win",     6,  {4, 6, 9, 11},  {3, 5, 8, 12}, 3, "6th house overcomes competition; 4-9-11 delivers the seat/rank."),
    ("first_job",   "Career",        "First-Time Job / Career Entry",          6,  {2, 6, 10, 11}, {1, 5, 9, 12}, 3, "Service (6), profession (10), and income (2, 11) align."),
    ("promotion",   "Career",        "Promotion / Authority & Status Rise",   10,  {6, 10, 11},    {5, 9, 12},    3, "Pure 6-10-11 elevation triad with minimal breaks."),
    ("job_change",  "Career",        "Job Change / Better Opportunity",       10,  {5, 9, 10, 11}, {4, 8, 12},    3, "5th ends prior role; 9-10-11 transitions to higher scope."),
    ("business",    "Career",        "Independent Business / Trade Launch",    7,  {2, 7, 10, 11}, {1, 6, 9, 12}, 3, "7th brings clients/trade; 2-10-11 generates profit."),
    ("windfall",    "Wealth",        "Bonus / Windfall / Speculative Gain",   11,  {2, 5, 6, 11},  {1, 4, 8, 12}, 3, "5th (speculation/skill) + 6th (others' money) flowing into 2-11."),
    ("debt_clear",  "Wealth",        "Debt Clearance / Loan Recovery",         6,  {2, 6, 11},     {5, 8, 12},    3, "6th house loan/debt converts into 2-11 recovery."),
    ("property",    "Assets",        "Property / Home / Vehicle Purchase",     4,  {4, 11, 12},    {3, 8, 10},    3, "4th (asset) + 11th (gain) + 12th (capital investment)."),
    ("marriage",    "Relationships", "Marriage / Permanent Union",             7,  {2, 7, 11},     {1, 6, 10},    3, "Classical 2-7-11 marital promise fully activated."),
    ("romance",     "Relationships", "Love / Deep Romantic Relationship",      5,  {5, 7, 11},     {4, 6, 10},    3, "5th (romance/attraction) backed by 7-11 partnership."),
    ("child_birth", "Family",        "Child Birth / Family Addition",          5,  {2, 5, 11},     {1, 4, 10},    3, "Classical 2-5-11 childbirth triad activated."),
    ("foreign",     "Travel",        "Foreign Travel / Overseas Relocation",  12,  {3, 9, 12},     {2, 4, 11},    3, "3rd (leaving home) + 9th (long travel) + 12th (abroad)."),
    ("relocation",  "Travel",        "Domestic Relocation / City Shift",       3,  {3, 4, 11},     {2, 8, 12},    3, "3rd (change of base) + 4th (new residence)."),
    ("recovery",    "Health",        "Recovery from Illness / Vitality Surge", 1,  {1, 5, 11},     {6, 8, 12},    3, "5th (12th from 6th) clears disease; 1-11 restore health."),
]

NEGATIVE_EVENT_RULES = [
    ("marr_delay",  "Relationships", "Marriage Delay / Unmarried Stretch",     7,  {1, 6, 10},     {2, 7, 11},    3, "Exact 12th-house negation of 2-7-11 marital promise."),
    ("divorce",     "Relationships", "Divorce / Marital Separation",           7,  {1, 6, 10, 12}, {2, 7, 11},    3, "Separation (1-6-10) compounded by 12th (isolation)."),
    ("child_delay", "Family",        "Child Delay / Progeny Concern",          5,  {1, 4, 10},     {2, 5, 11},    3, "Exact 12th-house negation of 2-5-11 childbirth promise."),
    ("job_loss",    "Career",        "Job Loss / Layoff / Sudden Exit",       10,  {1, 5, 9, 12},  {2, 6, 10, 11},3, "5th ends 6th (service); 9th ends 10th (status); 12th = exit."),
    ("fin_loss",    "Wealth",        "Major Financial Loss / Cash Crunch",     2,  {5, 8, 12},     {2, 6, 11},    3, "8th (sudden loss) + 12th (outflow) straining reserves."),
    ("debt_trap",   "Wealth",        "Heavy Debt / Loan Burden",               6,  {6, 8, 12},     {2, 5, 11},    3, "Liabilities rising with delayed returns."),
    ("prop_dispute","Assets",        "Property Dispute / Sale at Loss",        4,  {3, 5, 8, 12},  {4, 11},       3, "3rd (12th from 4th) detaches asset; 8-12 bring friction."),
    ("legal",       "Legal",         "Legal Notice / Litigation / Disputes",   6,  {6, 8, 12},     {5, 9, 11},    3, "Classical 6-8-12 dispute, penalty, or court-case triad."),
    ("reputation",  "Status",        "Defamation / Sudden Shock to Status",    8,  {8, 10, 12},    {2, 6, 11},    3, "8th (humiliation/shock) hitting 10th (public standing)."),
    ("bad_health",  "Health",        "Health Condition / Hospitalization",     1,  {1, 6, 8, 12},  {5, 9, 11},    3, "1st (body) drawn into 6 (illness), 8 (chronic), 12 (hospital)."),
    ("surgery",     "Health",        "Accident / Sudden Injury / Surgery",     8,  {1, 6, 8},      {5, 9, 11},    3, "Sudden physical impact or surgical intervention triad."),
    ("bereavement", "Family",        "Family Separation / Major Loss",         2,  {2, 7, 8, 12},  {1, 5, 11},    3, "8/12 hits impacting close family houses."),
]

EARLY_LIFE_RULE_IDS = {"edu_peak", "edu_exam", "first_job"}
CONF_RANK = {"HIGH": 3, "MODERATE": 2, "LOW": 1}

TROUBLE_QUALIFIERS = {
    "legal": [
        ({10, 8},  "Workplace / Authority Friction or Reputational Hit"),
        ({6, 12},  "Formal Complaint, Tax/Audit Notice, or Compliance Fine"),
        ({7, 6},   "Contractual, Partner, or Client Dispute"),
        ({4, 8},   "Property, Vehicle, or Domestic Legal Issue"),
        ({2, 8},   "Financial Claim, Recovery Notice, or Penalty"),
        ({3, 6},   "Documentation, Written Notice, or Filing Dispute"),
    ],
    "reputation": [
        ({10, 8},  "Public / Career Reputation Shock"),
        ({6, 8},   "Workplace Allegation or Peer Conflict"),
        ({11, 8},  "Social Circle / Network Fallout"),
        ({1, 8},   "Personal Criticism or Sudden Stress"),
    ],
}


def _qualify_trouble_label(rule_id: str, base_label: str, active_lords: list, levels: dict) -> str:
    rules = TROUBLE_QUALIFIERS.get(rule_id)
    if not rules:
        return base_label
    # Collect all houses signified by the active Dasha lords (Level A-D)
    active_houses = set()
    for h, h_lvls in levels.items():
        for lord in active_lords:
            if any(lord in h_lvls.get(lvl, []) for lvl in ("A", "B", "C", "D")):
                active_houses.add(h)
    for req_houses, detail in rules:
        if req_houses.issubset(active_houses):
            return f"{base_label} — {detail}"
    return base_label

def _check_double_transit(
    mid_dt: datetime,
    tz_offset_hours: float,
    ayanamsa_code: int,
    lagna_sign_idx: int,
    target_houses: set,
) -> tuple[bool, list[int]]:
    """Checks if both Shani (Saturn) and Guru (Jupiter) transit or aspect the same target house(s)."""
    swe.set_sid_mode(ayanamsa_code, 0, 0)
    utc_hour = (mid_dt.hour + mid_dt.minute / 60.0) - tz_offset_hours
    jd_ut = swe.julday(mid_dt.year, mid_dt.month, mid_dt.day, utc_hour)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    sat_lon = swe.calc_ut(jd_ut, swe.SATURN, flags)[0][0] % 360.0
    jup_lon = swe.calc_ut(jd_ut, swe.JUPITER, flags)[0][0] % 360.0

    sat_sign = int(sat_lon / 30.0)
    jup_sign = int(jup_lon / 30.0)

    # Whole-sign bhava index (1..12) from natal Lagna
    sat_bhava = ((sat_sign - lagna_sign_idx) % 12) + 1
    jup_bhava = ((jup_sign - lagna_sign_idx) % 12) + 1

    # Standard Vedic aspects (1st = occupied house)
    sat_houses = {((sat_bhava + offset - 1) % 12) + 1 for offset in (0, 2, 6, 9)}
    jup_houses = {((jup_bhava + offset - 1) % 12) + 1 for offset in (0, 4, 6, 8)}

    locked_houses = sorted((sat_houses & jup_houses) & target_houses)
    return (len(locked_houses) > 0, locked_houses)

def _evaluate_csl_promise(cusp_eval: dict | None, cusp_num: int, req_houses: set, neg_houses: set) -> str:
    """2-stage KP Cusp Sub-Lord verdict: PROMISED, DELAYED, NEUTRAL, or DENIED."""
    if not cusp_eval or cusp_num not in cusp_eval:
        return "PROMISED"
    sig_houses = set(cusp_eval[cusp_num].get("signifies_houses", []))
    pos_hits = sig_houses & req_houses
    neg_hits = sig_houses & neg_houses
    if pos_hits and not neg_hits:
        return "PROMISED"
    if pos_hits and neg_hits:
        return "DELAYED"
    if neg_hits and not pos_hits:
        return "DENIED"
    return "NEUTRAL"


def _score_rules(
    active_lords: list,
    levels: dict,
    rules: list,
    cusp_eval: dict | None,
    *,
    strict_triad: bool = False,
    require_csl_promise: bool = True,
    min_strength_pct: int = 60,
    min_confidence: str = "MODERATE",
    star_lord_bonus: float = 10.0,
    native_age: int | None = None,
    life_stage_filter: bool = True,
    max_early_life_age: int = 30,
) -> list:
    min_conf_rank = CONF_RANK.get(min_confidence.upper(), 2)
    hits = []

    for rule_id, domain, label, cusp_num, req_houses, neg_houses, min_hits, rationale in rules:
        # 1. Life-stage filter
        if life_stage_filter and native_age is not None and native_age > max_early_life_age:
            if rule_id in EARLY_LIFE_RULE_IDS:
                continue

        # 2. Stage-1 Cusp Sub-Lord promise gate
        verdict = _evaluate_csl_promise(cusp_eval, cusp_num, req_houses, neg_houses)
        if require_csl_promise and verdict == "DENIED":
            continue

        # 3. Stage-2 Level-weighted Dasha score across active lords
        raw_pts = 0.0
        matched = set()
        ab_hit = False
        for h in req_houses:
            h_lvls = levels.get(h, {})
            best_lvl_pt = 0.0
            for lord in active_lords:
                for lvl, wt in LEVEL_WEIGHTS.items():
                    if lord in h_lvls.get(lvl, []) and wt > best_lvl_pt:
                        best_lvl_pt = wt
                        matched.add(h)
                        if lvl in ("A", "B"):
                            ab_hit = True
            raw_pts += best_lvl_pt

        needed = len(req_houses) if strict_triad else min_hits
        if len(matched) < needed:
            continue

        # 4. Normalize + apply CSL multiplier + Star-Lord (Level A/B) delivery bonus
        max_pts = len(req_houses) * LEVEL_WEIGHTS["A"]
        pct = (raw_pts / max_pts) * 100.0
        if ab_hit:
            pct += star_lord_bonus

        if verdict == "DELAYED":
            pct *= 0.88
        elif verdict == "NEUTRAL":
            pct *= 0.72
        elif verdict == "DENIED":
            pct *= 0.45

        pct = min(99, max(5, round(pct)))

        if verdict in ("PROMISED", "DELAYED") and pct >= 68:
            confidence = "HIGH"
        elif verdict != "DENIED" and pct >= 48:
            confidence = "MODERATE"
        else:
            confidence = "LOW"

        if pct < min_strength_pct or CONF_RANK[confidence] < min_conf_rank:
            continue

        hits.append({
            "id": rule_id,
            "domain": domain,
            "label": _qualify_trouble_label(rule_id, label, active_lords, levels),
            "matched_houses": sorted(matched),
            "strength_pct": pct,
            "confidence": confidence,
            "csl_verdict": verdict,
            "detail": rationale,
        })

    hits.sort(key=lambda x: (-CONF_RANK[x["confidence"]], -x["strength_pct"], x["label"]))
    return hits


def _filter_repeats(
    candidates: list,
    prev_year_scores: dict,
    max_items: int,
    suppress_repeats: bool,
    repeat_score_delta: int,
) -> list:
    if not suppress_repeats:
        return candidates[:max_items]

    filtered = []
    for ev in candidates:
        prev_pct = prev_year_scores.get(ev["id"])
        if prev_pct is None or ev["strength_pct"] >= prev_pct + repeat_score_delta:
            filtered.append(ev)
        if len(filtered) >= max_items:
            break
    return filtered


def build_past_events_report(
    birth_cfg: dict,
    engine_cfg: dict,
    past_cfg: dict,
    planets: dict,
    planet_houses: dict,
    cusp_eval: dict | None = None,
    levels: dict | None = None,
) -> dict:
    """Builds a precision year-by-year list of major KP past events."""
    years_count = max(1, int(past_cfg.get("years", 10)))
    end_year = int(past_cfg.get("end_year") or 0)
    if end_year <= 0:
        end_year = datetime.now().year
    start_year = end_year - years_count + 1
    depth = max(2, min(4, int(past_cfg.get("dasha_depth", 3))))

    max_pos = max(1, int(past_cfg.get("max_pos_per_year", 2)))
    max_neg = max(1, int(past_cfg.get("max_neg_per_year", 2)))
    min_strength_pct = int(past_cfg.get("min_strength_pct", 60))
    min_confidence = str(past_cfg.get("min_confidence", "MODERATE"))
    strict_triad = bool(past_cfg.get("strict_triad", False))
    require_csl_promise = bool(past_cfg.get("require_csl_promise", True))
    suppress_repeats = bool(past_cfg.get("suppress_repeat_years", False))
    repeat_score_delta = int(past_cfg.get("repeat_score_delta", 10))
    star_lord_bonus = float(past_cfg.get("star_lord_bonus", 10.0))
    life_stage_filter = bool(past_cfg.get("life_stage_filter", True))
    max_early_life_age = int(past_cfg.get("max_early_life_age", 30))

    birth_year = birth_cfg["datetime"].year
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
    prev_pos_scores = {}
    prev_neg_scores = {}

    ayanamsa_code = AYANAMSA_MAP.get(engine_cfg.get("ayanamsa", "KP"), swe.SIDM_KRISHNAMURTI)
    tz_offset = birth_cfg.get("tz_offset_hours", 5.5)
    # Derive natal Lagna sign index from cusp_eval[1] if available
    lagna_sign_idx = 0
    if cusp_eval and 1 in cusp_eval and "sign_idx" in cusp_eval[1]:
        lagna_sign_idx = int(cusp_eval[1]["sign_idx"])
    elif "Ascendant" in planets:
        lagna_sign_idx = int((planets["Ascendant"] % 360.0) / 30.0)

    for yr in range(start_year, end_year + 1):
        yr_start = datetime(yr, 1, 1)
        yr_end = datetime(yr, 12, 31)
        native_age = yr - birth_year

        pos_map = {}
        neg_map = {}
        dominant_chains = []

        for chain, p_s, p_e in periods:
            eff_s = max(yr_start, p_s)
            eff_e = min(yr_end, p_e)
            mid_dt = eff_s + (eff_e - eff_s) / 2
            if (eff_e - eff_s).days < 10:
                continue

            active_lords = chain[1:] if len(chain) > 1 else chain
            chain_str = "-".join(chain)
            if len(dominant_chains) < 3 and chain_str not in dominant_chains:
                dominant_chains.append(chain_str)

            score_kwargs = dict(
                strict_triad=strict_triad,
                require_csl_promise=require_csl_promise,
                min_strength_pct=min_strength_pct,
                min_confidence=min_confidence,
                star_lord_bonus=star_lord_bonus,
                native_age=native_age,
                life_stage_filter=life_stage_filter,
                max_early_life_age=max_early_life_age,
            )

            for ev in _score_rules(active_lords, levels or {}, POSITIVE_EVENT_RULES, cusp_eval, **score_kwargs):
                is_dt, dt_houses = _check_double_transit(
                    mid_dt, tz_offset, ayanamsa_code, lagna_sign_idx, set(ev["matched_houses"])
                )
                boosted_pct = min(99, ev["strength_pct"] + (8 if is_dt else 0))
                prev = pos_map.get(ev["id"])
                if not prev or boosted_pct > prev["strength_pct"]:
                    pos_map[ev["id"]] = {
                        **ev,
                        "strength_pct": boosted_pct,
                        "double_transit": is_dt,
                        "dt_houses": dt_houses,
                        "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}",
                        "chain": chain_str,
                    }

            for ev in _score_rules(active_lords, levels or {}, NEGATIVE_EVENT_RULES, cusp_eval, **score_kwargs):
                is_dt, dt_houses = _check_double_transit(
                    mid_dt, tz_offset, ayanamsa_code, lagna_sign_idx, set(ev["matched_houses"])
                )
                boosted_pct = min(99, ev["strength_pct"] + (8 if is_dt else 0))
                prev = neg_map.get(ev["id"])
                if not prev or boosted_pct > prev["strength_pct"]:
                    neg_map[ev["id"]] = {
                        **ev,
                        "strength_pct": boosted_pct,
                        "double_transit": is_dt,
                        "dt_houses": dt_houses,
                        "period": f"{eff_s.strftime('%b')}–{eff_e.strftime('%b')}",
                        "chain": chain_str,
                    }

        pos_sorted = sorted(pos_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))
        neg_sorted = sorted(neg_map.values(), key=lambda x: (-x["strength_pct"], x["label"]))

        positives = _filter_repeats(pos_sorted, prev_pos_scores, max_pos, suppress_repeats, repeat_score_delta)
        negatives = _filter_repeats(neg_sorted, prev_neg_scores, max_neg, suppress_repeats, repeat_score_delta)

        prev_pos_scores = {ev["id"]: ev["strength_pct"] for ev in positives}
        prev_neg_scores = {ev["id"]: ev["strength_pct"] for ev in negatives}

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