"""
kp_astro/outlook_builder.py
Multi-Year Multi-Topic Outlook Analyzer and Multi-Angle Compositional
Year-by-Year Summary Builder (V2).
"""

from datetime import datetime, timedelta

from .chart_math import (
    build_combined_summary,
    evaluate_cusps_for_preset,
    get_negative_planet_alerts,
)
from .constants import DEPTH_NAMES, TOPIC_LABELS
from .dasha_timing import generate_dasha_periods
from .topic_addons import analyze_health_body_vulnerabilities
from .past_events import build_past_events_report

# =====================================================================
# MULTI-YEAR MULTI-TOPIC OUTLOOK ANALYZER (POSITIVES & NEGATIVES)
# =====================================================================
def build_multi_year_outlook(
    birth_cfg: dict,
    engine_cfg: dict,
    query_cfg: dict,
    outlook_cfg: dict,
    planets: dict,
    levels: dict,
    planet_houses: dict,
    cusp_eval: dict,
) -> dict:
    years = outlook_cfg["outlook_years"]
    start_raw = outlook_cfg["outlook_start"]
    if not start_raw or start_raw.lower() == "today":
        o_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        o_start = datetime.strptime(start_raw, "%Y-%m-%d")

    o_end = o_start + timedelta(days=round(years * engine_cfg["year_days"]))
    o_depth = outlook_cfg["outlook_dasha_depth"]

    periods = generate_dasha_periods(
        birth_cfg["datetime"],
        planets["Chandra"],
        engine_cfg["year_days"],
        o_start,
        o_end,
        max_depth=o_depth,
    )

    presets = query_cfg["topic_presets"]
    raw_topics = outlook_cfg["outlook_topics"]
    if raw_topics == "all":
        selected_topics = list(presets.keys())
    else:
        selected_topics = [t.strip() for t in raw_topics.split(",") if t.strip() in presets]
        if not selected_topics:
            selected_topics = list(presets.keys())

    total_span_days = max(1, (o_end - o_start).days)
    topic_cards = []

    for t_key in selected_topics:
        preset = presets[t_key]
        target_houses = preset["houses"]
        neg_houses = preset.get("neg_houses", (8, 12))

        combined, pos_scores = build_combined_summary(levels, target_houses)
        _, neg_scores = build_combined_summary(levels, neg_houses)
        neg_alerts = get_negative_planet_alerts(levels, neg_houses)
        cusp_checks = evaluate_cusps_for_preset(cusp_eval, preset, neg_alerts)

        ab_pos = set(combined["A"] + combined["B"])
        cd_pos = set(combined["C"] + combined["D"])
        all_pos = ab_pos | cd_pos

        positives = []
        negatives = []

        yes_cusps = [c for c in cusp_checks if c["status"] == "yes"]
        delay_cusps = [c for c in cusp_checks if c["status"] == "delay"]
        no_cusps = [c for c in cusp_checks if c["status"] == "no"]
        neutral_cusps = [c for c in cusp_checks if c["status"] == "neutral"]

        cusp_bonus = 0.0
        for c in yes_cusps:
            positives.append(
                f"Cusp {c['cusp']} Sub-Lord ({c['sub_lord']}) cleanly promises houses {c['hits']} without negative interference."
            )
            cusp_bonus += 10.0
        for c in delay_cusps:
            positives.append(
                f"Cusp {c['cusp']} Sub-Lord ({c['sub_lord']}) connects to supportive houses {c['hits']}."
            )
            negatives.append(
                f"Cusp {c['cusp']} Sub-Lord ({c['sub_lord']}) also links to obstacle houses {c['neg_hits']} — expect delays or extra effort."
            )
            cusp_bonus += 3.0
        for c in no_cusps:
            negatives.append(
                f"Cusp {c['cusp']} Sub-Lord ({c['sub_lord']}) signifies only negative houses {c['neg_hits']} — natal promise is restricted."
            )
            cusp_bonus -= 12.0
        for c in neutral_cusps:
            negatives.append(
                f"Cusp {c['cusp']} Sub-Lord ({c['sub_lord']}) is neutral ({c['signifies']}) — results depend heavily on strong Dasha periods."
            )

        if combined["A"] or combined["B"]:
            strong_list = list(dict.fromkeys(combined["A"] + combined["B"]))
            positives.append(
                f"Strong Level A/B positive significators for houses {list(target_houses)}: {', '.join(strong_list)}."
            )
        elif combined["C"] or combined["D"]:
            mod_list = list(dict.fromkeys(combined["C"] + combined["D"]))
            positives.append(
                f"Moderate Level C/D support for houses {list(target_houses)} via {', '.join(mod_list)}."
            )
        else:
            negatives.append(f"No direct natal significators found for target houses {list(target_houses)}.")

        if neg_alerts["strong_ab"]:
            neg_list = sorted(neg_alerts["strong_ab"])
            negatives.append(
                f"Planets strongly activating negative houses {list(neg_houses)} (Level A/B): {', '.join(neg_list)}."
            )

        fav_days = 0
        caution_days = 0
        weighted_pos_acc = 0.0
        weighted_neg_acc = 0.0

        best_periods = []
        risk_periods = []

        for chain, p_s, p_e in periods:
            eff_s = max(p_s, o_start)
            eff_e = min(p_e, o_end)
            dur_days = max(0, (eff_e - eff_s).days)
            if dur_days == 0:
                continue

            active_lords = chain[1:] if len(chain) > 1 else chain
            p_val = sum(pos_scores.get(l, 0.0) for l in active_lords) / len(active_lords)
            n_val = sum(neg_scores.get(l, 0.0) for l in active_lords) / len(active_lords)

            weighted_pos_acc += p_val * dur_days
            weighted_neg_acc += n_val * dur_days

            has_pos = any(l in ab_pos for l in active_lords) or all(l in all_pos for l in active_lords)
            has_strong_neg = any(l in neg_alerts["strong_ab"] for l in active_lords)

            span_str = f"{eff_s.strftime('%b %Y')} - {eff_e.strftime('%b %Y')}"
            chain_str = "-".join(chain)

            if has_pos and p_val >= n_val:
                fav_days += dur_days
                best_periods.append({
                    "chain": chain_str,
                    "span": span_str,
                    "days": dur_days,
                    "net": round(p_val - n_val, 1),
                    "warn": has_strong_neg,
                })
            if has_strong_neg and n_val > p_val:
                caution_days += dur_days
                risk_periods.append({
                    "chain": chain_str,
                    "span": span_str,
                    "days": dur_days,
                    "net": round(n_val - p_val, 1),
                })

        best_periods.sort(key=lambda x: (-x["net"], -x["days"]))
        risk_periods.sort(key=lambda x: (-x["net"], -x["days"]))

        fav_pct = min(100, round((fav_days / total_span_days) * 100))
        caution_pct = min(100, round((caution_days / total_span_days) * 100))

        if best_periods:
            top_b = best_periods[:3]
            b_summary = "; ".join(f"{b['chain']} ({b['span']})" for b in top_b)
            positives.append(
                f"Favorable Dasha coverage across {fav_pct}% of the {years}-year window. Top periods: {b_summary}."
            )
        else:
            negatives.append(
                f"No uninterrupted positive Dasha chains activate houses {list(target_houses)} during this {years}-year span."
            )

        if risk_periods:
            top_r = risk_periods[:3]
            r_summary = "; ".join(f"{r['chain']} ({r['span']})" for r in top_r)
            negatives.append(
                f"Caution periods ({caution_pct}% of span) where negative houses {list(neg_houses)} dominate: {r_summary}."
            )
        elif not negatives:
            negatives.append("No major Dasha-level negative house dominations detected in this timeframe.")

        body_vulnerabilities = None
        if t_key == "health":
            body_vulnerabilities = analyze_health_body_vulnerabilities(
                levels=levels,
                planet_houses=planet_houses,
                neg_alerts=neg_alerts,
                risk_periods=risk_periods,
            )

        avg_pos = weighted_pos_acc / total_span_days
        avg_neg = weighted_neg_acc / total_span_days
        raw_net = 50.0 + (avg_pos - avg_neg) * 3.5 + (fav_pct - caution_pct) * 0.25 + cusp_bonus
        outlook_score = max(5, min(98, round(raw_net)))

        if outlook_score >= 65 and not no_cusps:
            verdict = "FAVORABLE"
            verdict_tone = "positive"
        elif outlook_score >= 45:
            verdict = "MIXED / MODERATE"
            verdict_tone = "mixed"
        else:
            verdict = "CHALLENGING / CAUTIOUS"
            verdict_tone = "negative"

        card_payload = {
            "topic_key": t_key,
            "topic_label": TOPIC_LABELS.get(t_key, t_key.replace("_", " ").title()),
            "cusps": list(preset["cusps"]),
            "target_houses": list(target_houses),
            "neg_houses": list(neg_houses),
            "verdict": verdict,
            "verdict_tone": verdict_tone,
            "outlook_score": outlook_score,
            "favorable_pct": fav_pct,
            "caution_pct": caution_pct,
            "positives": positives,
            "negatives": negatives,
            "best_periods": best_periods[:3],
            "risk_periods": risk_periods[:3],
        }
        if body_vulnerabilities:
            card_payload["body_vulnerabilities"] = body_vulnerabilities

        topic_cards.append(card_payload)

    return {
        "years": years,
        "start_date": o_start.strftime("%Y-%m-%d"),
        "end_date": o_end.strftime("%Y-%m-%d"),
        "depth_name": DEPTH_NAMES[o_depth],
        "topics": topic_cards,
    }


# =====================================================================
# MULTI-ANGLE COMPOSITIONAL YEAR-BY-YEAR SUMMARY BUILDER (V2)
# =====================================================================
DOMAIN_LABELS = {
    (10, 11): "Career Authority & Executive Growth",
    (6, 10):  "Professional Advancement & Execution",
    (2, 11):  "Wealth Expansion & Income Gains",
    (2, 6):   "Cash Flow & Financial Consolidation",
    (9, 12):  "Global Opportunities & Overseas Reach",
    (3, 9):   "Strategic Travel & Skill Mastery",
    (4, 11):  "Property, Home & Family Prosperity",
    (4, 9):   "Higher Learning & Knowledge Depth",
    (5, 9):   "Mentorship & Strategic Breakthroughs",
    (7, 11):  "Partnerships & Collaborative Wins",
    (1, 5):   "Personal Vitality & Creative Momentum",
}

POS_INTENSITY_PREFIXES = {
    "high": [
        "Strong surge in",
        "High-momentum window for",
        "Peak alignment supporting",
        "Standout phase for",
    ],
    "moderate": [
        "Steady progress toward",
        "Constructive backing for",
        "Favorable alignment for",
        "Productive stretch for",
    ],
    "mild": [
        "Gradual traction in",
        "Balanced support for",
        "Measured headway with",
        "Consistent backing for",
    ],
}

POS_PAIR_OUTCOME_POOLS = {
    (10, 11): [
        "career authority, promotion opportunities, and senior-level recognition",
        "stepping into broader leadership scope and high-visibility milestones",
        "achieving major professional targets and organizational backing",
    ],
    (6, 10): [
        "clearing key workplace deliverables and outperforming benchmarks",
        "strong competitive edge, operational mastery, and peer recognition",
        "favorable momentum for role expansion, interviews, or new responsibilities",
        "rewarding execution on demanding projects and steady career traction",
    ],
    (2, 11): [
        "notable financial inflow, bonus realization, and personal savings",
        "expanding earning capacity and profitable return on prior efforts",
        "stronger wealth accumulation and timely closure of financial goals",
    ],
    (2, 6): [
        "improved liquidity, closing pending receivables, and streamlined budgets",
        "paying down liabilities and building predictable cash flow",
        "disciplined financial management and steady resource growth",
    ],
    (9, 12): [
        "international travel, cross-border projects, and global assignments",
        "overseas connections, remote collaboration, and broader horizons",
        "productive long-distance relocation planning or international outreach",
    ],
    (3, 9): [
        "productive long-distance journeys, networking, and executive certifications",
        "strategic outreach, publishing ideas, and skill upgrades",
        "expanding professional circles and favorable travel logistics",
    ],
    (4, 11): [
        "home upgrades, property investments, vehicles, and domestic comfort",
        "long-term asset building and harmonious family celebrations",
        "foundational stability and rewarding improvements to living spaces",
    ],
    (4, 9): [
        "completing specialized certifications, licensing, or formal training",
        "deep-dive research, technical mastery, and structured knowledge building",
        "publishing insights, advisory work, and alignment with senior mentors",
    ],
    (5, 9): [
        "strategic breakthroughs, innovative problem-solving, and clear judgment",
        "mentoring others, sharing domain expertise, and intellectual recognition",
        "mastering complex subjects and rewarding creative initiatives",
    ],
    (7, 11): [
        "harmonious partnerships, client wins, and mutually beneficial agreements",
        "strengthening key alliances and productive joint ventures",
        "cooperative teamwork and smooth interpersonal milestones",
    ],
    (1, 5): [
        "personal vitality, creative clarity, and self-initiated milestones",
        "renewed confidence, sharp focus, and independent project launches",
        "high personal energy and recognition for individual talent",
    ],
    (1, 11): [
        "personal initiative, confidence, and timely realization of plans",
        "self-directed breakthroughs and strong backing from your network",
    ],
    (5, 11): [
        "skill mastery, advisory wins, and rewarding personal projects",
        "turning creative ideas into tangible gains and recognition",
    ],
}

POS_SINGLE_OUTCOMES = {
    1: "personal confidence and self-directed initiatives",
    2: "financial stability and family resource building",
    3: "productive communication, writing, and short-distance logistics",
    4: "domestic peace, property upkeep, and foundational security",
    5: "creative expression, learning, and analytical clarity",
    6: "consistent daily output and overcoming routine competition",
    7: "cooperative alliances and smooth interpersonal dynamics",
    9: "long-range planning, travel, and supportive guidance",
    10: "professional accountability and visible status gains",
    11: "fulfillment of key objectives and supportive network backing",
    12: "behind-the-scenes preparation, research, and restful recovery",
}

NEG_INTENSITY_PREFIXES = {
    "high": [
        "Heightened caution around",
        "Pronounced pressure involving",
        "Elevated friction from",
    ],
    "moderate": [
        "Noticeable headwinds with",
        "Periodic strain around",
        "Added vigilance needed for",
    ],
    "mild": [
        "Mild pacing window marked by",
        "Lower-momentum stretch with",
        "Routine consolidation phase involving",
    ],
}

NEG_PAIR_OUTCOME_POOLS = {
    (8, 12): [
        "unpredictable schedule shifts and unplanned out-of-pocket expenses",
        "last-minute itinerary changes, audit/tax reviews, and lower energy",
        "hidden bottlenecks and sudden adjustments to ongoing plans",
    ],
    (6, 8): [
        "heavy operational workload and sudden administrative bottlenecks",
        "intense deadline pressure and unexpected troubleshooting at work",
        "elevated stress levels requiring strict pacing and rest",
    ],
    (5, 8): [
        "temporary role uncertainty and fluctuating project priorities",
        "hesitation around speculative decisions and shifting timelines",
    ],
    (3, 6): [
        "communication overload and minor delays in routine logistics",
        "dense administrative follow-ups and short-term scheduling friction",
    ],
    (6, 12): [
        "elevated recurring expenses and physical fatigue from overwork",
        "high routine output paired with delayed reimbursements or rest needs",
    ],
    (1, 8): [
        "lower energy reserves and sudden changes in personal priorities",
        "physical fatigue requiring better sleep and stress management",
    ],
    (4, 8): [
        "unexpected home or vehicle maintenance and domestic schedule shifts",
        "added household responsibilities disrupting personal routines",
    ],
    (7, 12): [
        "travel-related separation or misaligned expectations in partnerships",
        "extra effort required to keep communication clear with key allies",
    ],
}

NEG_SINGLE_OUTCOMES = {
    6:  "demanding day-to-day obligations and routine workplace friction",
    8:  "sudden delays, compliance checks, and abrupt plan adjustments",
    12: "higher cash outflow, travel or paperwork lags, and need for extra rest",
    5:  "hesitation in decision-making and shifting short-term priorities",
    3:  "scattered focus and administrative follow-up delays",
}

NEG_ADVICE_TAILS = [
    "pace commitments and keep buffer timelines.",
    "double-check agreements and avoid impulsive leaps.",
    "prioritize rest and disciplined resource tracking.",
    "focus on steady maintenance rather than rushed launches.",
]


def _format_plain_date_span(s_dt: datetime, e_dt: datetime) -> str:
    if s_dt.date() == e_dt.date():
        return s_dt.strftime("%b %d, %Y")
    if s_dt.year == e_dt.year and s_dt.month == e_dt.month:
        return f"{s_dt.strftime('%b')} {s_dt.day} – {e_dt.day}, {e_dt.year}"
    if s_dt.year == e_dt.year:
        return f"{s_dt.strftime('%b')} {s_dt.day} – {e_dt.strftime('%b')} {e_dt.day}, {e_dt.year}"
    return f"{s_dt.strftime('%b')} {s_dt.day}, {s_dt.year} – {e_dt.strftime('%b')} {e_dt.day}, {e_dt.year}"


def _derive_dynamic_year_theme(
    year_house_weights: dict,
    has_md_shift: bool,
    has_bhukti_shift: bool,
    net_balance: float,
) -> str:
    ranked_domains = []
    for pair, label in DOMAIN_LABELS.items():
        score = (year_house_weights.get(pair[0], 0.0) + year_house_weights.get(pair[1], 0.0)) / 2.0
        if score > 0:
            ranked_domains.append((score, label))
    ranked_domains.sort(key=lambda x: -x[0])

    if ranked_domains:
        primary_label = ranked_domains[0][1]
        if len(ranked_domains) > 1 and (ranked_domains[0][0] - ranked_domains[1][0]) < 1.5:
            secondary_short = ranked_domains[1][1].split("&")[0].strip()
            if secondary_short.lower() not in primary_label.lower():
                primary_label = f"{primary_label} & {secondary_short}"
    else:
        primary_label = "Strategic Consolidation & Steady Execution"

    if net_balance < -0.6:
        primary_label = "Restructuring, Caution & Disciplined Pacing"

    if has_md_shift:
        return f"Major Cycle Reset • {primary_label}"
    return primary_label


def _pick_from_pool(pool: list, used_angles: set, seed_idx: int) -> str:
    for offset in range(len(pool)):
        candidate = pool[(seed_idx + offset) % len(pool)]
        if candidate not in used_angles:
            used_angles.add(candidate)
            return candidate
    return pool[seed_idx % len(pool)]


def _compose_positive_text(
    win: dict,
    topic_target: set,
    cusp_sub_lords: set,
    peak_dates_dt: list,
    used_angles: set,
    global_used: set,
    variant_idx: int,
) -> str:
    houses = win["houses"]
    net = win["net"]
    tier = "high" if net >= 3.5 else ("moderate" if net >= 1.5 else "mild")
    prefixes = POS_INTENSITY_PREFIXES[tier]

    matched_pairs = [
        (len(set(pair) & topic_target), pair, pool)
        for pair, pool in POS_PAIR_OUTCOME_POOLS.items()
        if set(pair).issubset(houses)
    ]
    matched_pairs.sort(key=lambda x: (-x[0], x[1]))

    if matched_pairs:
        core_phrase = _pick_from_pool(matched_pairs[0][2], used_angles, variant_idx)
        if len(matched_pairs) > 1 and matched_pairs[1][1] != matched_pairs[0][1]:
            sec_angle = _pick_from_pool(matched_pairs[1][2], used_angles, variant_idx + 1)
            secondary_short = sec_angle.split(",")[0]
            if secondary_short not in core_phrase:
                core_phrase = f"{core_phrase}, alongside {secondary_short}"
    else:
        singles = [POS_SINGLE_OUTCOMES[h] for h in sorted(houses) if h in POS_SINGLE_OUTCOMES][:2]
        core_phrase = " and ".join(singles) if singles else "constructive momentum across ongoing priorities"

    has_peak_overlap = any(win["start"].date() <= d.date() <= win["end"].date() for d in peak_dates_dt)
    has_cusp_backing = bool(win["active_lords"] & cusp_sub_lords)

    if has_peak_overlap and has_cusp_backing:
        anchor = ", backed by strong natal promise and peak timing alignment."
    elif has_peak_overlap:
        anchor = ", coinciding with high-confluence peak trigger dates."
    elif has_cusp_backing:
        anchor = ", reinforced by direct natal cusp promise."
    else:
        anchor = "."

    for offset in range(len(prefixes)):
        prefix = prefixes[(variant_idx + offset) % len(prefixes)]
        candidate = f"{prefix} {core_phrase}{anchor}"
        if candidate not in global_used:
            global_used.add(candidate)
            return candidate

    cap_phrase = core_phrase[0].upper() + core_phrase[1:]
    alt_candidate = f"{cap_phrase} come into strong focus during this stretch{anchor}"
    global_used.add(alt_candidate)
    return alt_candidate


def _compose_negative_text(
    win: dict,
    topic_neg: set,
    used_angles: set,
    global_used: set,
    variant_idx: int,
    is_mild_fallback: bool = False,
) -> str:
    houses = win["houses"]
    severity = win["neg_score"] - win["pos_score"]
    tier = "mild" if is_mild_fallback else ("high" if severity >= 2.5 else "moderate")
    prefixes = NEG_INTENSITY_PREFIXES[tier]

    matched_pairs = [
        (len(set(pair) & topic_neg), pair, pool)
        for pair, pool in NEG_PAIR_OUTCOME_POOLS.items()
        if set(pair).issubset(houses)
    ]
    matched_pairs.sort(key=lambda x: (-x[0], x[1]))

    if matched_pairs:
        core_phrase = _pick_from_pool(matched_pairs[0][2], used_angles, variant_idx)
    else:
        singles = [NEG_SINGLE_OUTCOMES[h] for h in sorted(houses) if h in NEG_SINGLE_OUTCOMES][:2]
        core_phrase = " and ".join(singles) if singles else "elevated routine workload and schedule friction"

    for offset in range(len(prefixes)):
        prefix = prefixes[(variant_idx + offset) % len(prefixes)]
        tail = NEG_ADVICE_TAILS[(variant_idx + offset) % len(NEG_ADVICE_TAILS)]
        candidate = f"{prefix} {core_phrase}; {tail}"
        if candidate not in global_used:
            global_used.add(candidate)
            return candidate

    fallback = f"Watch for {core_phrase}; {NEG_ADVICE_TAILS[variant_idx % len(NEG_ADVICE_TAILS)]}"
    global_used.add(fallback)
    return fallback


def build_yearly_summary(
    birth_cfg: dict,
    engine_cfg: dict,
    query_cfg: dict,
    outlook_cfg: dict,
    planets: dict,
    planet_houses: dict,
    cusp_eval: dict = None,
    peak_dates: list = None,
    levels: dict = None,
    past_cfg: dict = None,
) -> dict:
    """
    Generates a compositional, non-repetitive N-year plain-language Year-by-Year Summary
    (Positives & Negatives) with multi-angle phrase rotation, authentic lowest-score
    caution fallback (zero synthetic dates), clean year titles, and peak-date anchors.
    """
    years_count = max(1, int(outlook_cfg.get("yearly_summary_years") or outlook_cfg.get("outlook_years", 5)))
    start_raw = (outlook_cfg.get("yearly_summary_start") or outlook_cfg.get("outlook_start", "today")).strip()
    if not start_raw or start_raw.lower() == "today":
        base_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        base_start = datetime.strptime(start_raw, "%Y-%m-%d")

    start_year = base_start.year
    end_year = start_year + years_count - 1
    span_start = datetime(start_year, 1, 1)
    span_end = datetime(end_year, 12, 31)

    periods = generate_dasha_periods(
        birth_cfg["datetime"],
        planets["Chandra"],
        engine_cfg["year_days"],
        span_start,
        span_end,
        max_depth=3,
    )

    topic_key = query_cfg["topic"]
    preset = query_cfg["topic_presets"][topic_key]
    topic_target = set(preset["houses"])
    topic_neg = set(preset.get("neg_houses", (8, 12)))

    cusp_sub_lords = set()
    if cusp_eval:
        for h in preset.get("cusps", ()):
            if h in cusp_eval:
                cusp_sub_lords.add(cusp_eval[h]["sub_lord"])

    peak_dates_dt = []
    if peak_dates:
        for item in peak_dates:
            d_str = item.get("date") or item.get("peak_date")
            if d_str:
                try:
                    peak_dates_dt.append(datetime.strptime(d_str[:10], "%Y-%m-%d"))
                except ValueError:
                    pass

    broad_pos = topic_target | {2, 4, 5, 6, 7, 9, 10, 11}
    broad_neg = topic_neg | {6, 8, 12}

    used_pos_angles = set()
    used_neg_angles = set()
    global_used_pos = set()
    global_used_neg = set()

    # Compute precision event indicators across the Yearly Summary span
    precision_by_year = {}
    if levels and past_cfg:
        yr_past_cfg = dict(past_cfg)
        yr_past_cfg["years"] = years_count
        yr_past_cfg["end_year"] = end_year
        pe_report = build_past_events_report(
            birth_cfg=birth_cfg,
            engine_cfg=engine_cfg,
            past_cfg=yr_past_cfg,
            planets=planets,
            planet_houses=planet_houses,
            cusp_eval=cusp_eval,
            levels=levels,
        )
        for row in pe_report.get("entries", []):
            precision_by_year[row["year"]] = {
                "positives": row.get("positives", []),
                "negatives": row.get("negatives", []),
            }

    entries = []

    for idx in range(years_count):
        yr = start_year + idx
        yr_start = datetime(yr, 1, 1)
        yr_end = datetime(yr, 12, 31)

        year_house_weights = {h: 0.0 for h in range(1, 13)}
        yr_mds = set()
        yr_bhuktis = set()
        scored_windows = []

        for chain, p_s, p_e in periods:
            eff_s = max(yr_start, p_s)
            eff_e = min(yr_end, p_e)
            dur_days = (eff_e - eff_s).days
            if dur_days < 12:
                continue

            if len(chain) >= 1:
                yr_mds.add(chain[0])
            if len(chain) >= 2:
                yr_bhuktis.add((chain[0], chain[1]))

            active_lords = set(chain[1:]) if len(chain) > 1 else set(chain)
            active_houses = set()
            for lord in active_lords:
                h_set = planet_houses.get(lord, set())
                active_houses.update(h_set)
                for h in h_set:
                    year_house_weights[h] += dur_days / 30.0

            pos_score = len(active_houses & broad_pos) + 1.5 * len(active_houses & topic_target)
            neg_score = len(active_houses & broad_neg) + 1.5 * len(active_houses & topic_neg)

            scored_windows.append({
                "start": eff_s,
                "end": eff_e,
                "days": dur_days,
                "active_lords": active_lords,
                "houses": active_houses,
                "pos_score": pos_score,
                "neg_score": neg_score,
                "net": pos_score - neg_score,
            })

        has_md_shift = len(yr_mds) > 1
        has_bhukti_shift = len(yr_bhuktis) > 1

        total_net = sum(w["net"] * w["days"] for w in scored_windows) / 365.0 if scored_windows else 0.0
        theme = _derive_dynamic_year_theme(year_house_weights, has_md_shift, has_bhukti_shift, total_net)

        pos_pool = [w for w in scored_windows if w["net"] >= 0.5]
        neg_pool = [w for w in scored_windows if w["net"] < 0.5]

        pos_candidates = sorted(
            pos_pool,
            key=lambda x: (-x["net"], -x["pos_score"], -x["days"]),
        )[:3]
        pos_candidates.sort(key=lambda x: x["start"])

        is_mild_caution = False
        if neg_pool:
            neg_candidates = sorted(
                neg_pool,
                key=lambda x: (x["net"], -x["neg_score"], -x["days"]),
            )[:2]
        else:
            is_mild_caution = True
            selected_pos_starts = {w["start"] for w in pos_candidates}
            remaining = [w for w in scored_windows if w["start"] not in selected_pos_starts]
            fallback_pool = remaining if remaining else scored_windows
            neg_candidates = sorted(
                fallback_pool,
                key=lambda x: (x["net"], -x["neg_score"], x["days"]),
            )[:1]

        neg_candidates.sort(key=lambda x: x["start"])

        positives = []
        for w_idx, w in enumerate(pos_candidates):
            desc = _compose_positive_text(
                win=w,
                topic_target=topic_target,
                cusp_sub_lords=cusp_sub_lords,
                peak_dates_dt=peak_dates_dt,
                used_angles=used_pos_angles,
                global_used=global_used_pos,
                variant_idx=idx * 3 + w_idx,
            )
            positives.append({
                "date_range": _format_plain_date_span(w["start"], w["end"]),
                "description": desc,
            })

        negatives = []
        for w_idx, w in enumerate(neg_candidates):
            desc = _compose_negative_text(
                win=w,
                topic_neg=topic_neg,
                used_angles=used_neg_angles,
                global_used=global_used_neg,
                variant_idx=idx * 2 + w_idx,
                is_mild_fallback=is_mild_caution,
            )
            negatives.append({
                "date_range": _format_plain_date_span(w["start"], w["end"]),
                "description": desc,
            })

        if not positives and scored_windows:
            top_w = max(scored_windows, key=lambda x: (x["pos_score"], x["days"]))
            positives.append({
                "date_range": _format_plain_date_span(top_w["start"], top_w["end"]),
                "description": "Steady execution on ongoing responsibilities and structured long-term planning.",
            })

        entries.append({
            "year": yr,
            "theme": theme,
            "positives": positives,
            "negatives": negatives,
            "precision_events": precision_by_year.get(yr, {"positives": [], "negatives": []}),
        })

    return {
        "years": years_count,
        "start_year": start_year,
        "end_year": end_year,
        "entries": entries,
    }
