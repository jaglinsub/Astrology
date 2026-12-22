"""
Modular enhancements for the KP Astrology Engine:
  - #2 Visual Birth Chart data (South Indian Rasi & Placidus Bhava Chalit)
  - #3 Current Transits & Ruling Planets (RP) Snapshot
  - #5 KP vs. Lahiri Ayanamsa Cusp Sub-Lord Diff
"""

from datetime import datetime, timedelta, timezone
import swisseph as swe

from .constants import AYANAMSA_MAP, NODE_MAP, SIGN_NAMES
from .chart_math import get_kp_lords, get_bhava

def compute_current_transit_planets(engine_cfg: dict) -> tuple[dict, str]:
    """Computes current UTC sidereal planet longitudes for Gochara overlay."""
    swe.set_sid_mode(AYANAMSA_MAP[engine_cfg["ayanamsa"]], 0, 0)
    now_utc = datetime.now(timezone.utc)
    ut_hour = now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0
    jd_ut = swe.julday(now_utc.year, now_utc.month, now_utc.day, ut_hour)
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
    t_planets = {}
    for name, pid in planet_ids.items():
        pos, _ = swe.calc_ut(jd_ut, pid, flags)
        t_planets[name] = pos[0] % 360.0
    t_planets["Ketu"] = (t_planets["Rahu"] + 180.0) % 360.0

    # Format timestamp in IST (UTC+5:30) or UTC label
    ist_dt = now_utc + timedelta(hours=5, minutes=30)
    return t_planets, ist_dt.strftime("%Y-%m-%d %H:%M IST")

def _get_navamsa_sign_idx(deg: float) -> int:
    """Returns 0-11 Rasi index for the D9 Navamsa division (each pada = 3°20')."""
    return int((deg % 360.0) / (10.0 / 3.0)) % 12


def build_chart_svg_data(planets: dict, cusps: list, planet_info: dict, planet_houses: dict, transit_planets: dict | None = None,
    transit_as_of: str = "",) -> dict:
    """Prepares structured sign-, navamsa-, and bhava-grouped data for South Indian SVG rendering."""
    rasi_boxes = {i: [] for i in range(12)}
    navamsa_boxes = {i: [] for i in range(12)}
    bhava_boxes = {i: [] for i in range(1, 13)}

    for p, deg in planets.items():
        info = planet_info[p]
        sign_idx = int((deg % 360.0) / 30.0)
        d9_sign_idx = _get_navamsa_sign_idx(deg)
        bhava_num = get_bhava(deg, cusps)
        houses = sorted(planet_houses.get(p, set()))
        entry = {
            "name": p,
            "short": p[:2].upper() if p != "Sooriyan" else "Su",
            "deg": round(deg % 30.0, 2),
            "abs_deg": round(deg % 360.0, 4),
            "sign": info["sign"],
            "d9_sign": SIGN_NAMES[d9_sign_idx],
            "nakshatra": info["nakshatra"],
            "star_lord": info["star_lord"],
            "sub_lord": info["sub_lord"],
            "houses": houses,
            "bhava": bhava_num,
        }
        rasi_boxes[sign_idx].append(entry)
        navamsa_boxes[d9_sign_idx].append(entry)
        bhava_boxes[bhava_num].append(entry)

    transit_rasi_boxes = {i: [] for i in range(12)}
    if transit_planets:
        for p, deg in transit_planets.items():
            t_info = get_kp_lords(deg)
            t_sign_idx = int((deg % 360.0) / 30.0)
            transit_rasi_boxes[t_sign_idx].append({
                "name": p,
                "short": p[:2].upper() if p != "Sooriyan" else "Su",
                "deg": round(deg % 30.0, 2),
                "sign": t_info["sign"],
                "nakshatra": t_info["nakshatra"],
                "star_lord": t_info["star_lord"],
                "sub_lord": t_info["sub_lord"],
            })

    # Mark Lagna (Ascendant / Cusp 1)
    lagna_deg = cusps[0] % 360.0
    lagna_sign = int(lagna_deg / 30.0)
    lagna_d9_sign = _get_navamsa_sign_idx(lagna_deg)
    lagna_lords = get_kp_lords(lagna_deg)

    return {
        "lagna": {
            "deg": round(lagna_deg % 30.0, 2),
            "sign_idx": lagna_sign,
            "sign": lagna_lords["sign"],
            "d9_sign_idx": lagna_d9_sign,
            "d9_sign": SIGN_NAMES[lagna_d9_sign],
            "star_lord": lagna_lords["star_lord"],
            "sub_lord": lagna_lords["sub_lord"],
        },
        "rasi_boxes": {str(k): v for k, v in rasi_boxes.items()},
        "navamsa_boxes": {str(k): v for k, v in navamsa_boxes.items()},
        "bhava_boxes": {str(k): v for k, v in bhava_boxes.items()},
        "transit_rasi_boxes": {str(k): v for k, v in transit_rasi_boxes.items()},
        "transit_as_of": transit_as_of,
        "cusps": [
            {
                "cusp": i + 1,
                "deg": round(cusps[i] % 30.0, 2),
                "sign_idx": int((cusps[i] % 360.0) / 30.0),
                "sign": SIGN_NAMES[int((cusps[i] % 360.0) / 30.0)],
            }
            for i in range(12)
        ],
    }


def compute_transits_and_rp(birth_cfg: dict, engine_cfg: dict, natal_cusps: list) -> dict:
    """Computes current slow-mover transits and KP Ruling Planets (RP) at generation time."""
    ayanamsa_code = AYANAMSA_MAP.get(engine_cfg["ayanamsa"], swe.SIDM_KRISHNAMURTI)
    swe.set_sid_mode(ayanamsa_code, 0, 0)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    now_local = datetime.now()
    tz_off = birth_cfg.get("tz_offset_hours", 5.5)
    utc_now = now_local - timedelta(hours=tz_off)
    ut_hour = utc_now.hour + utc_now.minute / 60.0 + utc_now.second / 3600.0
    jd_now = swe.julday(utc_now.year, utc_now.month, utc_now.day, ut_hour)

    # Day Lord (sunrise-independent standard weekday mapping)
    weekday_lords = {
        0: "Chandra",   # Mon
        1: "Sevvai",    # Tue
        2: "Budhan",    # Wed
        3: "Guru",      # Thu
        4: "Sukran",    # Fri
        5: "Shani",     # Sat
        6: "Sooriyan",  # Sun
    }
    day_lord = weekday_lords[now_local.weekday()]

    moon_pos, _ = swe.calc_ut(jd_now, swe.MOON, flags)
    moon_lords = get_kp_lords(moon_pos[0] % 360.0)

    cusps_now, _ = swe.houses_ex(jd_now, birth_cfg["lat"], birth_cfg["lon"], b"P", flags)
    lagna_now_lords = get_kp_lords(cusps_now[0] % 360.0)

    slow_movers = [
        ("Shani", swe.SATURN),
        ("Guru", swe.JUPITER),
        ("Rahu", NODE_MAP.get(engine_cfg["node_type"], swe.MEAN_NODE)),
    ]

    transits = []
    rahu_deg = None
    for name, pid in slow_movers:
        pos, _ = swe.calc_ut(jd_now, pid, flags)
        deg = pos[0] % 360.0
        if name == "Rahu":
            rahu_deg = deg
        lords = get_kp_lords(deg)
        transits.append({
            "planet": name,
            "deg": round(deg % 30.0, 2),
            "sign": lords["sign"],
            "natal_bhava": get_bhava(deg, natal_cusps),
            "star_lord": lords["star_lord"],
            "sub_lord": lords["sub_lord"],
            "nakshatra": lords["nakshatra"],
        })

    if rahu_deg is not None:
        ketu_deg = (rahu_deg + 180.0) % 360.0
        k_lords = get_kp_lords(ketu_deg)
        transits.append({
            "planet": "Ketu",
            "deg": round(ketu_deg % 30.0, 2),
            "sign": k_lords["sign"],
            "natal_bhava": get_bhava(ketu_deg, natal_cusps),
            "star_lord": k_lords["star_lord"],
            "sub_lord": k_lords["sub_lord"],
            "nakshatra": k_lords["nakshatra"],
        })

    return {
        "timestamp": now_local.strftime("%Y-%m-%d %H:%M"),
        "ruling_planets": {
            "day_lord": day_lord,
            "moon_sign_lord": moon_lords["sign_lord"],
            "moon_star_lord": moon_lords["star_lord"],
            "moon_sub_lord": moon_lords["sub_lord"],
            "lagna_sign_lord": lagna_now_lords["sign_lord"],
            "lagna_star_lord": lagna_now_lords["star_lord"],
            "lagna_sub_lord": lagna_now_lords["sub_lord"],
        },
        "transits": transits,
    }


def compute_ayanamsa_diff(birth_cfg: dict, engine_cfg: dict) -> list:
    """Compares Cusp Sub-Lords across all 12 cusps between KP and LAHIRI ayanamsas."""
    utc_dt = birth_cfg["datetime"] - timedelta(hours=birth_cfg["tz_offset_hours"])
    ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI, 0, 0)
    kp_cusps, _ = swe.houses_ex(jd_ut, birth_cfg["lat"], birth_cfg["lon"], b"P", flags)

    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    lah_cusps, _ = swe.houses_ex(jd_ut, birth_cfg["lat"], birth_cfg["lon"], b"P", flags)

    # Restore configured ayanamsa
    swe.set_sid_mode(AYANAMSA_MAP.get(engine_cfg["ayanamsa"], swe.SIDM_KRISHNAMURTI), 0, 0)

    diffs = []
    for i in range(12):
        kp_l = get_kp_lords(kp_cusps[i] % 360.0)
        la_l = get_kp_lords(lah_cusps[i] % 360.0)
        diffs.append({
            "cusp": i + 1,
            "kp_sign": kp_l["sign"],
            "kp_deg": round(kp_cusps[i] % 30.0, 2),
            "kp_sub": kp_l["sub_lord"],
            "lahiri_sign": la_l["sign"],
            "lahiri_deg": round(lah_cusps[i] % 30.0, 2),
            "lahiri_sub": la_l["sub_lord"],
            "flipped": kp_l["sub_lord"] != la_l["sub_lord"],
        })
    return diffs