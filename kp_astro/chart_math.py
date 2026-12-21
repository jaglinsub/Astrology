"""
kp_astro/chart_math.py
Core KP Astrological calculations: Swiss Ephemeris positions, Placidus cusps,
Sign/Star/Sub-Lords, House Significators (Levels A-D), and Cusp Yes/No checks.
"""

from datetime import timedelta
import swisseph as swe
from .constants import (
    AYANAMSA_MAP,
    NODE_MAP,
    SIGN_NAMES,
    SIGN_LORDS,
    PLANET_CYCLE,
    DASHA_YEARS,
    NAKSHATRA_NAMES,
    NAK_SPAN,
    LEVEL_WEIGHTS,
)


def get_kp_lords(deg: float) -> dict:
    deg = deg % 360.0
    sign_idx = int(deg / 30.0)
    sign_lord = SIGN_LORDS[sign_idx]

    nak_idx = int(deg / NAK_SPAN)
    star_lord = PLANET_CYCLE[nak_idx % 9]
    nak_start = nak_idx * NAK_SPAN
    offset_in_nak = deg - nak_start

    start_planet_idx = PLANET_CYCLE.index(star_lord)
    accumulated = 0.0
    sub_lord = star_lord
    for i in range(9):
        p = PLANET_CYCLE[(start_planet_idx + i) % 9]
        sub_span = (DASHA_YEARS[p] / 120.0) * NAK_SPAN
        if accumulated <= offset_in_nak < accumulated + sub_span + 1e-12:
            sub_lord = p
            break
        accumulated += sub_span

    return {
        "sign": SIGN_NAMES[sign_idx],
        "nakshatra": NAKSHATRA_NAMES[nak_idx],
        "sign_lord": sign_lord,
        "star_lord": star_lord,
        "sub_lord": sub_lord,
    }


def compute_kp_chart(birth_cfg: dict, engine_cfg: dict):
    swe.set_sid_mode(AYANAMSA_MAP[engine_cfg["ayanamsa"]], 0, 0)

    utc_dt = birth_cfg["datetime"] - timedelta(hours=birth_cfg["tz_offset_hours"])
    ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)

    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    planet_ids = {
        "Sooriyan": swe.SUN,
        "Chandra": swe.MOON,
        "Sevvai": swe.MARS,
        "Budhan": swe.MERCURY,
        "Guru": swe.JUPITER,
        "Sukran": swe.VENUS,
        "Shani": swe.SATURN,
        "Rahu": NODE_MAP[engine_cfg["node_type"]],
    }

    planets = {}
    for name, pid in planet_ids.items():
        pos, _ = swe.calc_ut(jd_ut, pid, flags)
        planets[name] = pos[0] % 360.0
    planets["Ketu"] = (planets["Rahu"] + 180.0) % 360.0

    cusps_raw, _ = swe.houses_ex(jd_ut, birth_cfg["lat"], birth_cfg["lon"], b'P', flags)
    cusps = [c % 360.0 for c in cusps_raw[:12]]

    return planets, cusps


def get_bhava(deg: float, cusps: list) -> int:
    for i in range(12):
        start = cusps[i]
        end = cusps[(i + 1) % 12]
        if start < end:
            if start <= deg < end:
                return i + 1
        else:
            if deg >= start or deg < end:
                return i + 1
    return 1


def analyze_kp_significators(planets: dict, cusps: list):
    planet_info = {p: {"deg": deg, **get_kp_lords(deg)} for p, deg in planets.items()}
    occupants = {h: [] for h in range(1, 13)}
    for p, deg in planets.items():
        occupants[get_bhava(deg, cusps)].append(p)

    owners = {h: SIGN_LORDS[int(cusps[h - 1] / 30.0)] for h in range(1, 13)}

    levels = {}
    planet_houses = {p: set() for p in planets}

    for h in range(1, 13):
        lvl_b = occupants[h]
        lvl_a = [p for p, info in planet_info.items() if info["star_lord"] in lvl_b]
        lvl_d = [owners[h]]
        lvl_c = [p for p, info in planet_info.items() if info["star_lord"] in lvl_d]
        levels[h] = {"A": lvl_a, "B": lvl_b, "C": lvl_c, "D": lvl_d}

        for p in set(lvl_a + lvl_b + lvl_c + lvl_d):
            planet_houses[p].add(h)

    cusp_analysis = {}
    for h in range(1, 13):
        c_info = get_kp_lords(cusps[h - 1])
        sub_lord = c_info["sub_lord"]
        sub_star_lord = planet_info[sub_lord]["star_lord"]
        delivered_houses = sorted(planet_houses[sub_star_lord] | planet_houses[sub_lord])
        cusp_analysis[h] = {
            "cusp_deg": round(cusps[h - 1], 4),
            "sign": c_info["sign"],
            "star_lord": c_info["star_lord"],
            "sub_lord": sub_lord,
            "sub_lord_star": sub_star_lord,
            "signifies_houses": delivered_houses,
        }

    return planet_info, levels, planet_houses, cusp_analysis


def build_combined_summary(levels: dict, target_houses: tuple) -> tuple:
    combined = {"A": [], "B": [], "C": [], "D": []}
    planet_scores = {p: 0.0 for p in PLANET_CYCLE}

    for lvl in ("A", "B", "C", "D"):
        seen = set()
        for h in target_houses:
            for p in levels[h][lvl]:
                planet_scores[p] += LEVEL_WEIGHTS[lvl]
                if p not in seen:
                    seen.add(p)
                    combined[lvl].append(p)

    return combined, planet_scores


def get_negative_planet_alerts(levels: dict, neg_houses: tuple) -> dict:
    strong_neg_planets = set()
    all_neg_map = {p: [] for p in PLANET_CYCLE}

    for h in neg_houses:
        for lvl in ("A", "B", "C", "D"):
            for p in levels[h][lvl]:
                if lvl in ("A", "B"):
                    strong_neg_planets.add(p)
                entry = f"H{h}({lvl})"
                if entry not in all_neg_map[p]:
                    all_neg_map[p].append(entry)

    return {
        "strong_ab": strong_neg_planets,
        "details": {p: v for p, v in all_neg_map.items() if v},
    }


def evaluate_cusps_for_preset(cusp_eval: dict, preset: dict, neg_alerts: dict) -> list:
    target_cusps = preset["cusps"]
    target_houses = preset["houses"]
    neg_houses = preset.get("neg_houses", (8, 12))

    cusp_checks = []
    for h in target_cusps:
        c = cusp_eval[h]
        hits = [x for x in c["signifies_houses"] if x in target_houses]
        neg_hits = [x for x in c["signifies_houses"] if x in neg_houses]
        sub_strong_neg = c["sub_lord"] in neg_alerts["strong_ab"] or c["sub_lord_star"] in neg_alerts["strong_ab"]

        if hits and not neg_hits:
            verdict = f"YES (Clean Promise {hits})"
            status = "yes"
        elif hits and neg_hits:
            verdict = f"YES WITH DELAY/OBSTACLES (Hits {hits}, Neg {neg_hits})"
            status = "delay"
        elif neg_hits:
            verdict = f"NO / BLOCKED (Only Neg {neg_hits})"
            status = "no"
        else:
            verdict = f"NEUTRAL / WEAK (Neither Target nor Neg; Signifies {c['signifies_houses']})"
            status = "neutral"

        cusp_checks.append({
            "cusp": h,
            "sign": c["sign"],
            "sub_lord": c["sub_lord"],
            "sub_lord_star": c["sub_lord_star"],
            "signifies": c["signifies_houses"],
            "hits": hits,
            "neg_hits": neg_hits,
            "verdict": verdict,
            "status": status,
            "warn": bool(12 in neg_hits or sub_strong_neg),
        })
    return cusp_checks
