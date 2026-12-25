"""
kp_astro/dasha_timing.py
Recursive Vimshottari Dasha period generator and exact transit event date scorer.
"""

from datetime import datetime, timedelta
import swisseph as swe

from kp_astro.constants import (
    DASHA_YEARS,
    NAK_SPAN,
    PLANET_CYCLE,
)
from kp_astro.chart_math import get_kp_lords


def generate_dasha_periods(
    birth_dt_local: datetime,
    moon_deg: float,
    year_days: float,
    window_start: datetime,
    window_end: datetime,
    max_depth: int = 4,
) -> list:
    nak_idx = int(moon_deg / NAK_SPAN)
    start_lord = PLANET_CYCLE[nak_idx % 9]
    elapsed_fraction = (moon_deg - (nak_idx * NAK_SPAN)) / NAK_SPAN
    balance_years = DASHA_YEARS[start_lord] * (1.0 - elapsed_fraction)

    md_start = birth_dt_local - timedelta(days=(DASHA_YEARS[start_lord] - balance_years) * year_days)
    start_idx = PLANET_CYCLE.index(start_lord)

    results = []

    def expand_level(chain: list, p_start: datetime, p_years: float, depth: int):
        p_end = p_start + timedelta(days=p_years * year_days)
        if p_end < window_start or p_start > window_end:
            return
        if depth == max_depth:
            results.append((chain, p_start, p_end))
            return

        parent_lord = chain[-1]
        parent_idx = PLANET_CYCLE.index(parent_lord)
        curr_start = p_start
        for i in range(9):
            sub_lord = PLANET_CYCLE[(parent_idx + i) % 9]
            sub_years = (p_years * DASHA_YEARS[sub_lord]) / 120.0
            expand_level(chain + [sub_lord], curr_start, sub_years, depth + 1)
            curr_start = curr_start + timedelta(days=sub_years * year_days)

    curr_md_start = md_start
    for i in range(9):
        md_lord = PLANET_CYCLE[(start_idx + i) % 9]
        md_years = float(DASHA_YEARS[md_lord])
        expand_level([md_lord], curr_md_start, md_years, 1)
        curr_md_start = curr_md_start + timedelta(days=md_years * year_days)

    return results


def find_exact_event_dates(
    periods: list,
    w_start: datetime,
    w_end: datetime,
    tz_offset_hours: float,
    ayanamsa_code: int,
    primary_planets: set,
    all_favorable_planets: set,
    planet_scores: dict,
    neg_alerts: dict,
    is_cd_fallback: bool = False,
    dasha_depth: int = 4,
    enable_transit: bool = True,
) -> tuple:
    swe.set_sid_mode(ayanamsa_code, 0, 0)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    strong_neg_planets = neg_alerts["strong_ab"]
    neg_details = neg_alerts["details"]

    max_planet_pts = max(planet_scores.values()) if planet_scores else 10.0
    active_levels_count = max(1, dasha_depth - 1)
    primary_bonus = 1.5 if is_cd_fallback else 3.0
    max_dasha_pts = active_levels_count * (max_planet_pts + primary_bonus) + 2.5
    # Transit max: Moon (6.0 + star/sub bonus + 0.8*max_pts) + Sun/Mercury (5.0)
    #            + Slow-movers: Guru(2.0) + Shani(2.0) + Rahu(1.5) + Ketu(1.5) + DT bonus(2.0) = 9.0
    max_transit_pts = (
        (6.0 + (4.5 if is_cd_fallback else 9.0) + 0.8 * max_planet_pts + 5.0 + 9.0)
        if enable_transit
        else 0.0
    )
    theoretical_max = max(1.0, max_dasha_pts + max_transit_pts)

    scored_days = []
    curr_day = datetime(w_start.year, w_start.month, w_start.day, 12, 0, 0)
    end_day = datetime(w_end.year, w_end.month, w_end.day, 12, 0, 0)

    while curr_day <= end_day:
        active_chain = None
        is_transition_day = False
        for chain, p_s, p_e in periods:
            if p_s <= curr_day <= p_e:
                active_chain = chain
                if abs((curr_day.date() - p_s.date()).days) <= 1:
                    is_transition_day = True
                break

        if not active_chain:
            curr_day += timedelta(days=1)
            continue

        lower_lords = active_chain[1:] if len(active_chain) > 1 else active_chain
        if not all(lord in all_favorable_planets for lord in lower_lords):
            curr_day += timedelta(days=1)
            continue

        primary_hits = sum(1 for lord in lower_lords if lord in primary_planets)
        if primary_hits == 0:
            curr_day += timedelta(days=1)
            continue

        dasha_score = sum(planet_scores.get(lord, 0.0) for lord in lower_lords) + (primary_hits * primary_bonus)
        reasons = [f"Dasha({'-'.join(active_chain)})"]
        if is_cd_fallback:
            reasons.append("C/D-Fallback")

        neg_hits = [
            f"{lord}:{','.join(neg_details[lord])}"
            for lord in dict.fromkeys(lower_lords)
            if lord in strong_neg_planets
        ]
        warn_flag = ""
        if neg_hits:
            dasha_score -= 1.5 * len(neg_hits)
            warn_flag = f"[WARN: {', '.join(neg_hits)}]"
            reasons.append(warn_flag)

        if is_transition_day:
            dasha_score += 2.5
            reasons.append("Period-Start Trigger")

        transit_score = 0.0
        if enable_transit:
            utc_dt = curr_day - timedelta(hours=tz_offset_hours)
            ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
            jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)

            moon_pos, _ = swe.calc_ut(jd_ut, swe.MOON, flags)
            m_lords = get_kp_lords(moon_pos[0] % 360.0)
            m_star = m_lords["star_lord"]
            m_sub = m_lords["sub_lord"]

            m_star_fav = m_star in all_favorable_planets
            m_sub_fav = m_sub in all_favorable_planets

            if not (m_star_fav and m_sub_fav and (m_star in primary_planets or m_sub in primary_planets)):
                curr_day += timedelta(days=1)
                continue

            star_bonus = (2.0 if is_cd_fallback else 4.0) if m_star in primary_planets else 0.0
            sub_bonus = (2.5 if is_cd_fallback else 5.0) if m_sub in primary_planets else 0.0
            transit_score += 6.0 + star_bonus + sub_bonus + 0.4 * (
                planet_scores.get(m_star, 0.0) + planet_scores.get(m_sub, 0.0)
            )
            reasons.append(f"Moon({m_lords['nakshatra']}: Star={m_star}, Sub={m_sub})")

            for t_name, t_id in (("Sun", swe.SUN), ("Mercury", swe.MERCURY)):
                t_pos, _ = swe.calc_ut(jd_ut, t_id, flags)
                t_lords = get_kp_lords(t_pos[0] % 360.0)
                if t_lords["star_lord"] in primary_planets or t_lords["sub_lord"] in primary_planets:
                    if t_lords["star_lord"] in all_favorable_planets and t_lords["sub_lord"] in all_favorable_planets:
                        transit_score += 2.5
                        reasons.append(f"{t_name}(Star={t_lords['star_lord']}, Sub={t_lords['sub_lord']})")

        # --- Soft Bonus: Slow-moving planets (Guru, Shani, Rahu, Ketu) ---
        # Never skips the day; only boosts score & adds confidence tags.
        rahu_pos, _ = swe.calc_ut(jd_ut, swe.MEAN_NODE, flags)
        rahu_deg = rahu_pos[0] % 360.0
        ketu_deg = (rahu_deg + 180.0) % 360.0

        slow_movers = (
            ("Guru", swe.calc_ut(jd_ut, swe.JUPITER, flags)[0][0] % 360.0, 2.0),
            ("Shani", swe.calc_ut(jd_ut, swe.SATURN, flags)[0][0] % 360.0, 2.0),
            ("Rahu", rahu_deg, 1.5),
            ("Ketu", ketu_deg, 1.5),
        )

        slow_matched = set()
        for s_name, s_deg, s_bonus in slow_movers:
            s_lords = get_kp_lords(s_deg)
            if (
                (s_lords["star_lord"] in primary_planets or s_lords["sub_lord"] in primary_planets)
                and s_lords["star_lord"] in all_favorable_planets
                and s_lords["sub_lord"] in all_favorable_planets
            ):
                transit_score += s_bonus
                slow_matched.add(s_name)
                reasons.append(f"{s_name}(Star={s_lords['star_lord']}, Sub={s_lords['sub_lord']})")

        # Double Transit (Guru + Shani) confluence bonus
        if "Guru" in slow_matched and "Shani" in slow_matched:
            transit_score += 2.0
            reasons.append("[DT]")
            
        raw_score = max(0.0, round(dasha_score + transit_score, 1))
        rel_strength_pct = min(100, round((raw_score / theoretical_max) * 100))

        scored_days.append({
            "dt": curr_day,
            "date": curr_day.strftime("%Y-%m-%d"),
            "weekday": curr_day.strftime("%a"),
            "score": raw_score,
            "strength_pct": rel_strength_pct,
            "warn_flag": warn_flag,
            "chain": " - ".join(active_chain),
            "reasons": " | ".join(reasons),
        })

        curr_day += timedelta(days=1)

    chrono_days = sorted(scored_days, key=lambda x: x["dt"])
    grouped_windows = []
    if chrono_days:
        cluster = [chrono_days[0]]
        for item in chrono_days[1:]:
            if (item["dt"].date() - cluster[-1]["dt"].date()).days <= 1:
                cluster.append(item)
            else:
                grouped_windows.append(cluster)
                cluster = [item]
        grouped_windows.append(cluster)

    formatted_windows = []
    for cluster in grouped_windows:
        s_dt = cluster[0]["dt"]
        e_dt = cluster[-1]["dt"]
        if s_dt.date() == e_dt.date():
            span_label = s_dt.strftime("%b %d, %Y")
        elif s_dt.month == e_dt.month:
            span_label = f"{s_dt.strftime('%b %d')} - {e_dt.strftime('%d, %Y')}"
        else:
            span_label = f"{s_dt.strftime('%b %d')} - {e_dt.strftime('%b %d, %Y')}"

        peak_day = max(cluster, key=lambda x: x["score"])
        formatted_windows.append({
            "window": span_label,
            "days_count": len(cluster),
            "peak_score": peak_day["score"],
            "peak_strength_pct": peak_day["strength_pct"],
            "peak_date": peak_day["date"],
            "chain": peak_day["chain"],
            "warn_flag": peak_day["warn_flag"],
            "reasons": peak_day["reasons"],
        })

    formatted_windows.sort(key=lambda x: (-x["peak_score"], x["peak_date"]))
    ranked_days = sorted(scored_days, key=lambda x: (-x["score"], x["date"]))
    return formatted_windows, ranked_days
