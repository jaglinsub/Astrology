"""
kp_astro/topic_addons.py
Topic-specific KP analyzers:
  1. Health Caution Watchlist (KP Anatomical Vulnerability & Emphasis Tiers)
  2. Marriage Partner Origin & Career Profile (7th Cusp Rotation)
"""

from kp_astro.constants import (
    HOUSE_BODY_PARTS,
    LEVEL_WEIGHTS,
    PLANET_BODY_PARTS,
    PLANET_INDUSTRIES,
    SIGN_ELEMENT_DIRECTION,
)


def get_emphasis_tier(points: float) -> str:
    if points >= 6.0:
        return "High"
    if points >= 3.0:
        return "Moderate"
    return "Mild"


def analyze_health_body_vulnerabilities(
    levels: dict,
    planet_houses: dict,
    neg_alerts: dict,
    risk_periods: list,
) -> dict:
    """Returns Caution Watchlist entries with KP Emphasis Tiers (High/Moderate/Mild) and KP points."""
    disease_houses = (6, 8, 12)
    watchlist = []

    for rp in risk_periods:
        active_lords = rp["chain"].split("-")[1:] if "-" in rp["chain"] else [rp["chain"]]
        neg_lords = [l for l in dict.fromkeys(active_lords) if l in neg_alerts["strong_ab"]]
        if not neg_lords:
            neg_lords = list(dict.fromkeys(active_lords))

        part_scores = {}

        for lord in neg_lords:
            lord_disease_pts = 0.0
            for h in disease_houses:
                h_pts = 0.0
                for lvl, wt in LEVEL_WEIGHTS.items():
                    if lord in levels[h][lvl]:
                        h_pts += wt
                if h_pts > 0:
                    lord_disease_pts += h_pts
                    h_part = HOUSE_BODY_PARTS[h]
                    part_scores[h_part] = round(part_scores.get(h_part, 0.0) + h_pts, 1)

            p_part = PLANET_BODY_PARTS.get(lord, "")
            if p_part and lord_disease_pts > 0:
                part_scores[p_part] = round(max(part_scores.get(p_part, 0.0), lord_disease_pts * 0.75), 1)

        ranked_parts = sorted(part_scores.items(), key=lambda x: (-x[1], x[0]))[:3]
        parts_detail = [
            {
                "part": part_name,
                "points": pts,
                "tier": get_emphasis_tier(pts),
            }
            for part_name, pts in ranked_parts
        ]

        summary_str = ", ".join(
            f"{item['part']} [{item['tier']} — {item['points']:.1f} pts]"
            for item in parts_detail
        )

        watchlist.append({
            "span": rp["span"],
            "parts": parts_detail,
            "body_parts": summary_str,
        })

    return {
        "watchlist": watchlist,
        "disclaimer": "KP astrological significator emphasis (High >= 6.0 pts, Moderate >= 3.0 pts, Mild < 3.0 pts); not a medical diagnosis.",
    }


def analyze_marriage_partner_profile(
    planets: dict,
    cusps: list,
    p_info: dict,
    p_houses: dict,
    cusp_eval: dict,
) -> dict:
    """
    Evaluates the 7th Cusp (Partner's 1st House) using KP rotation:
      - House 7  = Partner's personality & appearance
      - House 1  = 7th from 7th (Partner's business/partnerships)
      - House 4  = 10th from 7th (Partner's career & status)
      - House 3/9/12 = Origin, travel, domestic vs. international ties
    """
    c7 = cusp_eval[7]
    c7_sign = c7["sign"]
    c7_star = c7["star_lord"]
    c7_sub = c7["sub_lord"]

    element, direction = SIGN_ELEMENT_DIRECTION.get(c7_sign, ("Earth", "South"))

    sub_houses = set(c7["signifies_houses"])
    star_houses = set(p_houses.get(c7_star, set()))
    combined_houses = sorted(sub_houses | star_houses)

    # 1. Domestic vs. International
    foreign_hits = sub_houses & {9, 12}
    domestic_hits = sub_houses & {2, 3, 4}

    if foreign_hits and not domestic_hits:
        origin_scope = "International / Distant Relocation"
        origin_detail = (
            f"7th Sub-Lord ({c7_sub}) strongly activates Houses {sorted(foreign_hits)} "
            f"without local 3rd/4th anchors—indicating a partner from abroad, another state, or met via overseas/long-distance travel."
        )
    elif foreign_hits and domestic_hits:
        origin_scope = "Domestic Roots with MNC / Cross-Regional Link"
        origin_detail = (
            f"7th Sub-Lord ({c7_sub}) blends local houses {sorted(domestic_hits)} with {sorted(foreign_hits)}—"
            f"indicating shared cultural/domestic roots combined with metro, MNC, or interstate mobility."
        )
    else:
        origin_scope = "Domestic / Same Cultural & Regional Roots"
        origin_detail = (
            f"7th Sub-Lord ({c7_sub}) and Star Lord ({c7_star}) anchor in Houses {combined_houses} "
            f"(strong 3rd/4th family & local network links, zero 9th/12th isolation)—indicating same country/state origins."
        )

    # 2. Meeting Channel
    if 4 in sub_houses or 2 in sub_houses:
        meeting_channel = "Family Network, Relatives, or Semi-Arranged Community Introduction"
    elif 6 in sub_houses or 10 in sub_houses:
        meeting_channel = "Workplace, Professional Network, or Industry Conference"
    elif 5 in sub_houses or 11 in sub_houses:
        meeting_channel = "Mutual Friends, Social Circle, or Shared Interest Group"
    elif 3 in sub_houses or 9 in sub_houses:
        meeting_channel = "Travel, Seminar, Online Platform, or Educational/Training Circle"
    else:
        meeting_channel = "Extended Social & Family Introductions"

    # 3. Career: Job vs. Business (Rotated: House 4 = 10th from 7th, House 1 = 7th from 7th)
    partner_career_hits = sub_houses & {1, 4, 7, 10}
    service_hits = sub_houses & {6, 10}
    business_hits = sub_houses & {1, 4, 7, 8, 11}

    if len(business_hits) > len(service_hits):
        work_mode = "Independent Business, Family Enterprise, or Senior Executive Leadership"
    elif len(service_hits) > len(business_hits):
        work_mode = "Structured Corporate / Salaried Career or Public Sector Leadership"
    else:
        work_mode = "Hybrid: Senior Salaried Leadership with Entrepreneurial / Advisory Scope"

    career_rationale = (
        f"7th Sub-Lord ({c7_sub}) signifies Houses {sorted(sub_houses)} "
        f"(Rotated Partner Career Houses hit: {sorted(partner_career_hits) or ['General']}) "
        f"backed by 7th Star Lord ({c7_star})."
    )

    # 4. Industries
    primary_industry = PLANET_INDUSTRIES.get(c7_sub, "Management & Consulting")
    secondary_industry = PLANET_INDUSTRIES.get(c7_star, "Commerce & Administration")

    return {
        "cusp7_deg": c7["cusp_deg"],
        "cusp7_sign": c7_sign,
        "element": element,
        "direction": f"{direction} ({c7_sign} - {element} Sign)",
        "star_lord": c7_star,
        "sub_lord": c7_sub,
        "signifies_houses": combined_houses,
        "origin_scope": origin_scope,
        "origin_detail": origin_detail,
        "meeting_channel": meeting_channel,
        "work_mode": work_mode,
        "career_rationale": career_rationale,
        "primary_industry": f"{c7_sub}: {primary_industry}",
        "secondary_industry": f"{c7_star}: {secondary_industry}",
    }

def print_marriage_partner_console(report_data: dict) -> None:
    """Prints the Partner Origin & Career section to console if topic == marriage."""
    pp = report_data.get("partner_profile") or (report_data.get("addons") or {}).get("marriage_partner")
    if not pp:
        return
    print(f"\n=== 1B. MARRIAGE PARTNER ORIGIN & CAREER PROFILE (7TH CUSP: {pp['cusp7_sign']} | Sub: {pp['sub_lord']}) ===")
    print(f"Origin Scope : {pp['origin_scope']}")
    print(f"Direction    : {pp['direction']}")
    print(f"Meeting Mode : {pp['meeting_channel']}")
    print(f"Career Mode  : {pp['work_mode']}")
    print(f"Industries   : {pp['primary_industry']} | {pp['secondary_industry']}")
