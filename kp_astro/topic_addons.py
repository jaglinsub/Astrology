import re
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


def group_body_watchlist_by_year(watchlist: list) -> dict:
    """
    Groups Body-Part Sensitivity Caution Watchlist entries by calendar year
    for the standalone year-wise horizontal UI card.
    """
    by_year = {}
    tier_rank = {"High": 3, "Moderate": 2, "Mild": 1}

    for item in watchlist:
        span = item.get("span", "")
        years = sorted(set(re.findall(r"\b(20\d{2})\b", span)))
        if not years:
            years = ["General"]

        # Determine highest emphasis tier in this row
        row_parts = item.get("parts", [])
        top_tier = max((p.get("tier", "Mild") for p in row_parts), key=lambda t: tier_rank.get(t, 0), default="Mild")

        for yr in years:
            bucket = by_year.setdefault(yr, {"year": yr, "highest_tier": "Mild", "entries": []})
            if tier_rank.get(top_tier, 0) > tier_rank.get(bucket["highest_tier"], 0):
                bucket["highest_tier"] = top_tier
            bucket["entries"].append(item)

    sorted_years = sorted(by_year.values(), key=lambda x: x["year"])
    return {
        "years": len(sorted_years),
        "start_year": sorted_years[0]["year"] if sorted_years else "",
        "end_year": sorted_years[-1]["year"] if sorted_years else "",
        "entries": sorted_years,
        "disclaimer": (
            "KP astrological significator emphasis (High >= 6.0 pts, Moderate >= 3.0 pts, "
            "Mild < 3.0 pts); not a medical diagnosis."
        ),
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

# Add at the top of topic_addons.py if not already in constants.py
PLANET_JOB_ROLES = {
    "Sooriyan": "Executive, Director, Public Sector Lead, Dept. Head",
    "Chandra":  "Operations Lead, Client Relations, Healthcare/HR Specialist",
    "Sevvai":   "Engineer (Mech/Civil/Ops), Site Lead, Technical Manager",
    "Budhan":   "Software Engineer, Analyst, Consultant, Accountant",
    "Guru":     "Principal Advisor, Educator, Legal/Finance Counsel, Architect",
    "Sukran":   "Product/UX Designer, Brand Lead, Creative/Hospitality Manager",
    "Shani":    "Systems Architect, Program Manager, Supply Chain/Infra Lead",
    "Rahu":     "AI/Data Specialist, Global MNC Lead, Cross-Border Consultant",
    "Ketu":     "R&D Specialist, Security Auditor, Niche Technical Architect",
}

PLANET_EDU_DOMAINS = {
    "Sooriyan": "Public Admin, Political Science, Medicine, Executive MBA",
    "Chandra":  "Medicine, Nursing, Psychology, Hospitality, Life Sciences",
    "Sevvai":   "Mechanical/Civil/Electrical Engineering, Robotics, Surgery",
    "Budhan":   "Computer Science, Data Science, Commerce, Economics, Finance",
    "Guru":     "Law, Teaching/PhD, Finance, Economics, Management (MBA)",
    "Sukran":   "Architecture, UI/UX Design, Media, Fine Arts, Hospitality",
    "Shani":    "Core Engineering, Geology, Industrial Mgmt, Infrastructure",
    "Rahu":     "AI/ML, Software Eng, Aerospace, Biotech, Intl. Business",
    "Ketu":     "Research (PhD), Cybersecurity, Electronics, Niche Sciences",
}


def analyze_job_profile(
    planets: dict,
    cusps: list,
    p_info: dict,
    p_houses: dict,
    cusp_eval: dict,
    neg_alerts: dict | None = None,
) -> dict:
    """
    Evaluates the 10th Cusp (Career/Role) & 6th Cusp (Service/Job):
      - Houses 2, 6, 10, 11 = Salary, Role Growth, Gains
      - Houses 3, 9, 12     = Relocation, City/Country, Abroad links
    """
    c10 = cusp_eval[10]
    c6 = cusp_eval[6]

    c10_sign = c10["sign"]
    c10_star = c10["star_lord"]
    c10_sub = c10["sub_lord"]

    element, direction = SIGN_ELEMENT_DIRECTION.get(c10_sign, ("Earth", "South"))

    sub_houses = set(c10["signifies_houses"]) | set(c6["signifies_houses"])
    star_houses = set(p_houses.get(c10_star, set()))
    combined_houses = sorted(sub_houses | star_houses)

    # 1. Location Scope (City / Country)
    foreign_hits = sub_houses & {9, 12}
    domestic_hits = sub_houses & {2, 3, 4}

    if foreign_hits and not domestic_hits:
        location_scope = "International / Overseas (Abroad)"
        location_detail = (
            f"10th/6th Sub-Lords ({c10_sub}, {c6['sub_lord']}) activate Houses {sorted(foreign_hits)} "
            f"without strong 3rd/4th home anchors—favoring foreign countries or global hubs."
        )
    elif foreign_hits and domestic_hits:
        location_scope = "Major Metro / MNC / Interstate Mobility"
        location_detail = (
            f"Combines domestic anchors {sorted(domestic_hits)} with {sorted(foreign_hits)}—"
            f"favoring Tier-1 cities, MNC offices, or hybrid/cross-border roles."
        )
    else:
        location_scope = "Home City / Regional Base"
        location_detail = (
            f"Anchored in Houses {combined_houses} with local 2nd/3rd/4th links and no 9th/12th isolation—"
            f"favoring current city/country or remote work from home."
        )

    # 2. Type of Job & Role
    primary_industry = PLANET_INDUSTRIES.get(c10_sub, "Management & Consulting")
    secondary_industry = PLANET_INDUSTRIES.get(c10_star, "Commerce & Administration")
    role_profile = PLANET_JOB_ROLES.get(c10_sub, "Specialist / Analyst / Manager")

    # 3. Salary Tier & Indicative Range (Houses 2, 6, 10, 11)
    strong_neg = set(neg_alerts.get("strong_ab", set())) if neg_alerts else set()
    wealth_hits = sorted(sub_houses & {2, 6, 10, 11})
    score = 0
    if 11 in wealth_hits: score += 2
    if 2 in wealth_hits:  score += 2
    if 10 in wealth_hits: score += 1
    if 6 in wealth_hits:  score += 1
    if c10_sub in strong_neg:
        score -= 1

    if score >= 5:
        salary_tier = "Tier 1 — High Earning Band"
        salary_range = "Top Quartile for Role (High MNC / Senior / Leadership Comp)"
    elif score >= 3:
        salary_tier = "Tier 2 — Above-Average Growth Band"
        salary_range = "Solid Mid-to-Upper Market Band with Steady Increments"
    else:
        salary_tier = "Tier 3 — Stable / Gradual Progression"
        salary_range = "Market-Standard Band; Stronger Hikes in Favorable Dasha"

    return {
        "cusp10_deg": c10["cusp_deg"],
        "cusp10_sign": c10_sign,
        "element": element,
        "direction": f"{direction} ({c10_sign} - {element} Sign)",
        "star_lord": c10_star,
        "sub_lord": c10_sub,
        "cusp6_sub_lord": c6["sub_lord"],
        "signifies_houses": combined_houses,
        "job_type": f"{c10_sub}: {primary_industry}",
        "secondary_type": f"{c10_star}: {secondary_industry}",
        "role": role_profile,
        "location_scope": location_scope,
        "location_detail": location_detail,
        "salary_tier": salary_tier,
        "salary_range": salary_range,
        "wealth_houses": wealth_hits,
    }


def analyze_education_profile(
    planets: dict,
    cusps: list,
    p_info: dict,
    p_houses: dict,
    cusp_eval: dict,
) -> dict:
    """
    Evaluates the 4th Cusp (Core Education) & 9th Cusp (Higher Education / Specialization):
      - Houses 4, 5, 9, 11 = Academic Domain & Success
      - Houses 3, 9, 12    = Study Location (Local vs. Out-of-State vs. Abroad)
    """
    c4 = cusp_eval[4]
    c9 = cusp_eval[9]

    c9_sign = c9["sign"]
    c9_star = c9["star_lord"]
    c9_sub = c9["sub_lord"]
    c4_sub = c4["sub_lord"]

    element, direction = SIGN_ELEMENT_DIRECTION.get(c9_sign, ("Earth", "South"))

    sub_houses = set(c4["signifies_houses"]) | set(c9["signifies_houses"])
    star_houses = set(p_houses.get(c9_star, set()))
    combined_houses = sorted(sub_houses | star_houses)

    # 1. Domain of Education
    primary_domain = PLANET_EDU_DOMAINS.get(c9_sub, "Multidisciplinary Studies")
    secondary_domain = PLANET_EDU_DOMAINS.get(c4_sub, "Foundational Academics")

    # 2. Study Location (City / Country)
    foreign_hits = sub_houses & {9, 12}
    domestic_hits = sub_houses & {2, 3, 4}

    if foreign_hits and not domestic_hits:
        location_scope = "International / Study Abroad"
        location_detail = (
            f"9th/4th Sub-Lords ({c9_sub}, {c4_sub}) strongly link to Houses {sorted(foreign_hits)} "
            f"without domestic 3rd/4th locks—favoring overseas universities."
        )
    elif foreign_hits and domestic_hits:
        location_scope = "Out-of-State Metro / Global Program"
        location_detail = (
            f"Blends local houses {sorted(domestic_hits)} with {sorted(foreign_hits)}—"
            f"favoring reputed out-of-state institutions or dual/exchange programs."
        )
    else:
        location_scope = "Home City / Domestic Institution"
        location_detail = (
            f"Anchored in Houses {combined_houses} (strong local 3rd/4th ties)—"
            f"favoring universities in the home city, state, or country."
        )

    return {
        "cusp9_deg": c9["cusp_deg"],
        "cusp9_sign": c9_sign,
        "cusp4_sign": c4["sign"],
        "element": element,
        "direction": f"{direction} ({c9_sign} - {element} Sign)",
        "star_lord": c9_star,
        "sub_lord": c9_sub,
        "cusp4_sub_lord": c4_sub,
        "signifies_houses": combined_houses,
        "primary_domain": f"{c9_sub}: {primary_domain}",
        "secondary_domain": f"{c4_sub}: {secondary_domain}",
        "location_scope": location_scope,
        "location_detail": location_detail,
    }


def print_job_profile_console(report_data: dict) -> None:
    jp = report_data.get("job_profile") or (report_data.get("addons") or {}).get("job_profile")
    if not jp:
        return
    print(f"\n=== 1B. JOB & CAREER PROFILE (10TH CUSP: {jp['cusp10_sign']} | Sub: {jp['sub_lord']}) ===")
    print(f"Type of Job  : {jp['job_type']}")
    print(f"Role         : {jp['role']}")
    print(f"Location     : {jp['location_scope']} | {jp['direction']}")
    print(f"Salary Band  : {jp['salary_tier']} — {jp['salary_range']}")


def print_education_profile_console(report_data: dict) -> None:
    ep = report_data.get("education_profile") or (report_data.get("addons") or {}).get("education_profile")
    if not ep:
        return
    print(f"\n=== 1B. EDUCATION PROFILE (9TH CUSP: {ep['cusp9_sign']} | Sub: {ep['sub_lord']}) ===")
    print(f"Domain       : {ep['primary_domain']}")
    print(f"Supporting   : {ep['secondary_domain']}")
    print(f"Location     : {ep['location_scope']} | {ep['direction']}")