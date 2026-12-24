"""
kp_astro/dashboard_builder.py
Assembles the full KP report dictionary and compiles modular HTML/CSS templates
into a single standalone dashboard HTML file (kp_report_out.html).
"""

import json
import re
from html import escape
import webbrowser
from pathlib import Path

from datetime import timedelta
import swisseph as swe

from kp_astro.enhancements import (
    build_chart_svg_data,
    compute_ayanamsa_diff,
    compute_current_transit_planets,
    compute_transits_and_rp,
)
from kp_astro.constants import (
    AYANAMSA_MAP,
    DEPTH_NAMES,
)
from kp_astro.chart_math import (
    analyze_kp_significators,
    build_combined_summary,
    compute_birth_panchangam,
    compute_kp_chart,
    evaluate_cusps_for_preset,
    get_negative_planet_alerts,
)
from kp_astro.dasha_timing import (
    find_exact_event_dates,
    generate_dasha_periods,
)
from kp_astro.outlook_builder import (
    build_multi_year_outlook,
    build_yearly_summary,
)
from kp_astro.topic_addons import (
    analyze_education_profile,
    analyze_job_profile,
    analyze_marriage_partner_profile,
)
from kp_astro.past_events import build_past_events_report

def get_kp_report_data(cfg: dict) -> dict:
    """Runs the KP analysis and returns a clean JSON-serializable report dictionary."""
    birth_cfg = cfg["birth"]
    engine_cfg = cfg["engine"]
    query_cfg = cfg["query"]
    outlook_cfg = cfg["outlook"]

    topic_key = query_cfg["topic"]
    if topic_key not in query_cfg["topic_presets"]:
        raise ValueError(f"Unknown topic '{topic_key}'. Available: {list(query_cfg['topic_presets'].keys())}")

    preset = query_cfg["topic_presets"][topic_key]
    target_houses = preset["houses"]
    neg_houses = preset.get("neg_houses", (8, 12))

    planets, cusps = compute_kp_chart(birth_cfg, engine_cfg)
    planet_info, levels, planet_houses, cusp_eval = analyze_kp_significators(planets, cusps)
    combined, planet_scores = build_combined_summary(levels, target_houses)
    neg_alerts = get_negative_planet_alerts(levels, neg_houses)

    ab_planets = set(combined["A"] + combined["B"])
    cd_planets = set(combined["C"] + combined["D"])
    all_favorable_planets = ab_planets | cd_planets
    is_cd_fallback = len(ab_planets) == 0
    effective_primary_planets = cd_planets if is_cd_fallback else ab_planets

    cusp_checks = evaluate_cusps_for_preset(cusp_eval, preset, neg_alerts)

    utc_dt = birth_cfg["datetime"] - timedelta(hours=birth_cfg["tz_offset_hours"])
    ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)

    panchangam = compute_birth_panchangam(
        birth_cfg=birth_cfg,
        sun_deg=planets["Sooriyan"],
        moon_deg=planets["Chandra"],
        jd_ut=jd_ut,
    )

    t_planets, t_as_of = compute_current_transit_planets(engine_cfg)
    chart_svg = build_chart_svg_data(
        planets, cusps, planet_info, planet_houses,
        transit_planets=t_planets,
        transit_as_of=t_as_of,
    )

    w_start = query_cfg["window_start"]
    w_end = query_cfg["window_end"]
    depth = max(1, min(5, query_cfg["dasha_depth"]))
    enable_transit = query_cfg["enable_transit_match"]
    filter_fav = query_cfg["filter_favorable_only"]
    top_n = query_cfg["top_n_dates"]

    periods = generate_dasha_periods(
        birth_cfg["datetime"],
        planets["Chandra"],
        engine_cfg["year_days"],
        w_start,
        w_end,
        max_depth=depth,
    )

    fmt = "%Y-%m-%d %H:%M" if depth == 5 else "%Y-%m-%d"
    timeline = []
    for chain, p_s, p_e in periods:
        active_lords = chain[1:] if len(chain) > 1 else chain
        is_aligned = all(lord in all_favorable_planets for lord in active_lords)
        has_primary = any(lord in effective_primary_planets for lord in active_lords)
        if filter_fav and not (is_aligned and has_primary):
            continue

        neg_lords = [p for p in dict.fromkeys(active_lords) if p in neg_alerts["strong_ab"]]
        timeline.append({
            "chain": chain,
            "chain_label": " - ".join(chain),
            "start": p_s.strftime(fmt),
            "end": p_e.strftime(fmt),
            "days": max(1, (p_e.date() - p_s.date()).days),
            "tag": "FALLBACK C/D" if is_cd_fallback else "PRIMARY A/B",
            "warn_lords": neg_lords,
        })

    ayanamsa_code = AYANAMSA_MAP[engine_cfg["ayanamsa"]]
    grouped_windows, ranked_days = find_exact_event_dates(
        periods=periods,
        w_start=w_start,
        w_end=w_end,
        tz_offset_hours=birth_cfg["tz_offset_hours"],
        ayanamsa_code=ayanamsa_code,
        primary_planets=effective_primary_planets,
        all_favorable_planets=all_favorable_planets,
        planet_scores=planet_scores,
        neg_alerts=neg_alerts,
        is_cd_fallback=is_cd_fallback,
        dasha_depth=depth,
        enable_transit=enable_transit,
    )

    clean_ranked_days = [
        {k: v for k, v in d.items() if k != "dt"} for d in ranked_days[:top_n]
    ]

    multi_year_outlook = build_multi_year_outlook(
        birth_cfg=birth_cfg,
        engine_cfg=engine_cfg,
        query_cfg=query_cfg,
        outlook_cfg=outlook_cfg,
        planets=planets,
        levels=levels,
        planet_houses=planet_houses,
        cusp_eval=cusp_eval,
    )

    # Extract Health Caution Watchlist from multi-year outlook and group by year
    body_watchlist_yearly = None
    if multi_year_outlook and multi_year_outlook.get("topics"):
        for t in multi_year_outlook["topics"]:
            if t.get("topic_key") == "health":
                bv = t.get("body_vulnerabilities") or {}
                wl = bv.get("watchlist") or []
                if wl:
                    from kp_astro.topic_addons import group_body_watchlist_by_year
                    body_watchlist_yearly = group_body_watchlist_by_year(wl)
                break

    yearly_summary = build_yearly_summary(
        birth_cfg=birth_cfg,
        engine_cfg=engine_cfg,
        query_cfg=query_cfg,
        outlook_cfg=outlook_cfg,
        planets=planets,
        planet_houses=planet_houses,
        cusp_eval=cusp_eval,
        peak_dates=clean_ranked_days,
        levels=levels,                  # <-- add
        past_cfg=cfg["past_events"],    # <-- add
    )

    past_events = build_past_events_report(
        birth_cfg=birth_cfg,
        engine_cfg=engine_cfg,
        past_cfg=cfg["past_events"],
        planets=planets,
        planet_houses=planet_houses,
        cusp_eval=cusp_eval,
        levels=levels,
    )

    partner_profile = None
    job_profile = None
    education_profile = None
    if topic_key == "marriage":
        partner_profile = analyze_marriage_partner_profile(
            planets=planets,
            cusps=cusps,
            p_info=planet_info,
            p_houses=planet_houses,
            cusp_eval=cusp_eval,
        )
    elif topic_key == "job":
        job_profile = analyze_job_profile(
            planets=planets,
            cusps=cusps,
            p_info=planet_info,
            p_houses=planet_houses,
            cusp_eval=cusp_eval,
            neg_alerts=neg_alerts,
        )
    elif topic_key == "education":
        education_profile = analyze_education_profile(
            planets=planets,
            cusps=cusps,
            p_info=planet_info,
            p_houses=planet_houses,
            cusp_eval=cusp_eval,
        )

    _enh_data = {
        "chart_svg": chart_svg,
        "transits_rp": compute_transits_and_rp(birth_cfg, engine_cfg, cusps),
        "ayanamsa_diff": compute_ayanamsa_diff(birth_cfg, engine_cfg),
    }
    return {
        **_enh_data,

        "meta": {
            "active_profile": birth_cfg.get("active_profile", birth_cfg["name"]),
            "name": birth_cfg["name"],
            "topic": topic_key.upper(),
            "birth_datetime": birth_cfg["datetime"].strftime("%Y-%m-%d %H:%M:%S"),
            "lat": birth_cfg["lat"],
            "lon": birth_cfg["lon"],
            "ayanamsa": engine_cfg["ayanamsa"],
            "node_type": engine_cfg["node_type"],
            "year_days": engine_cfg["year_days"],
            "window_start": w_start.strftime("%Y-%m-%d"),
            "window_end": w_end.strftime("%Y-%m-%d"),
            "depth_name": DEPTH_NAMES[depth],
            "target_houses": list(target_houses),
            "neg_houses": list(neg_houses),
            "is_cd_fallback": is_cd_fallback,
        },
        "cusp_checks": cusp_checks,
        "house_levels": {str(h): levels[h] for h in target_houses},
        "combined_summary": {
            "A": combined["A"],
            "B": combined["B"],
            "C": combined["C"],
            "D": combined["D"],
            "neg_strong_ab": sorted(neg_alerts["strong_ab"]),
            "planet_scores": {p: round(s, 1) for p, s in planet_scores.items() if s > 0},
        },
        "timeline": timeline,
        "peak_windows": grouped_windows[:top_n],
        "exact_dates": clean_ranked_days,
        "multi_year_outlook": multi_year_outlook,
        "yearly_summary": yearly_summary,
        "partner_profile": partner_profile,
        "job_profile": job_profile,
        "education_profile": education_profile,
        "body_watchlist_yearly": body_watchlist_yearly,
        "panchangam": panchangam,
        "past_events": past_events,
    }


def _render_partner_partial(partials_dir: Path, report_data: dict) -> str:
    pp = report_data.get("partner_profile")
    if not pp:
        return ""

    p_file = partials_dir / "partner_profile.html"
    if not p_file.exists():
        return ""

    tpl = p_file.read_text(encoding="utf-8")
    replacements = {
        "{{CUSP7_SIGN}}": escape(str(pp.get("cusp7_sign", ""))),
        "{{CUSP7_DEG}}": escape(str(pp.get("cusp7_deg", ""))),
        "{{STAR_LORD}}": escape(str(pp.get("star_lord", ""))),
        "{{SUB_LORD}}": escape(str(pp.get("sub_lord", ""))),
        "{{ORIGIN_SCOPE}}": escape(str(pp.get("origin_scope", ""))),
        "{{ORIGIN_DETAIL}}": escape(str(pp.get("origin_detail", ""))),
        "{{DIRECTION}}": escape(str(pp.get("direction", ""))),
        "{{MEETING_CHANNEL}}": escape(str(pp.get("meeting_channel", ""))),
        "{{SIGNIFIES_HOUSES}}": escape(", ".join(str(h) for h in pp.get("signifies_houses", []))),
        "{{WORK_MODE}}": escape(str(pp.get("work_mode", ""))),
        "{{CAREER_RATIONALE}}": escape(str(pp.get("career_rationale", ""))),
        "{{PRIMARY_INDUSTRY}}": escape(str(pp.get("primary_industry", "")).split(": ", 1)[-1]),
        "{{SECONDARY_INDUSTRY}}": escape(str(pp.get("secondary_industry", "")).split(": ", 1)[-1]),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl

def _render_job_partial(partials_dir: Path, report_data: dict) -> str:
    jp = report_data.get("job_profile")
    if not jp:
        return ""

    j_file = partials_dir / "job_profile.html"
    if not j_file.exists():
        return ""

    tpl = j_file.read_text(encoding="utf-8")
    replacements = {
        "{{CUSP10_SIGN}}": escape(str(jp.get("cusp10_sign", ""))),
        "{{CUSP10_SUB_LORD}}": escape(str(jp.get("sub_lord", ""))),
        "{{CUSP6_SUB_LORD}}": escape(str(jp.get("cusp6_sub_lord", ""))),
        "{{JOB_TYPE}}": escape(str(jp.get("job_type", ""))),
        "{{JOB_SECONDARY_TYPE}}": escape(str(jp.get("secondary_type", ""))),
        "{{JOB_ROLE}}": escape(str(jp.get("role", ""))),
        "{{JOB_LOCATION_SCOPE}}": escape(str(jp.get("location_scope", ""))),
        "{{JOB_LOCATION_DETAIL}}": escape(str(jp.get("location_detail", ""))),
        "{{JOB_DIRECTION}}": escape(str(jp.get("direction", ""))),
        "{{JOB_SALARY_TIER}}": escape(str(jp.get("salary_tier", ""))),
        "{{JOB_SALARY_RANGE}}": escape(str(jp.get("salary_range", ""))),
        "{{JOB_HOUSES}}": escape(", ".join(str(h) for h in jp.get("signifies_houses", []))),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def _render_education_partial(partials_dir: Path, report_data: dict) -> str:
    ep = report_data.get("education_profile")
    if not ep:
        return ""

    e_file = partials_dir / "education_profile.html"
    if not e_file.exists():
        return ""

    tpl = e_file.read_text(encoding="utf-8")
    replacements = {
        "{{CUSP9_SIGN}}": escape(str(ep.get("cusp9_sign", ""))),
        "{{CUSP9_SUB_LORD}}": escape(str(ep.get("sub_lord", ""))),
        "{{CUSP4_SUB_LORD}}": escape(str(ep.get("cusp4_sub_lord", ""))),
        "{{EDU_PRIMARY_DOMAIN}}": escape(str(ep.get("primary_domain", ""))),
        "{{EDU_SECONDARY_DOMAIN}}": escape(str(ep.get("secondary_domain", ""))),
        "{{EDU_LOCATION_SCOPE}}": escape(str(ep.get("location_scope", ""))),
        "{{EDU_LOCATION_DETAIL}}": escape(str(ep.get("location_detail", ""))),
        "{{EDU_DIRECTION}}": escape(str(ep.get("direction", ""))),
        "{{EDU_HOUSES}}": escape(", ".join(str(h) for h in ep.get("signifies_houses", []))),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl

def _compile_modular_templates(templates_dir: Path, report_data: dict) -> str:
    base_file = templates_dir / "base.html"
    css_file = templates_dir / "theme.css"
    partials_dir = templates_dir / "partials"

    if not base_file.exists():
        raise FileNotFoundError(f"Base template not found: {base_file}")

    html = base_file.read_text(encoding="utf-8")
    css_text = css_file.read_text(encoding="utf-8") if css_file.exists() else ""
    html = html.replace("/*__THEME_CSS__*/", css_text)

    for placeholder, filename in [
        ("{{PARTIAL_SIDEBAR}}", "sidebar.html"),
        ("{{PARTIAL_KPI_SUMMARY}}", "kpi_summary.html"),
        ("{{PARTIAL_CHARTS_AND_PEAKS}}", "charts_and_peaks.html"),
        ("{{PARTIAL_DASHA_AND_HOUSES}}", "dasha_and_houses.html"),
        ("{{PARTIAL_OUTLOOK_AND_YEARLY}}", "outlook_and_yearly.html"),
        ("{{PARTIAL_SCRIPTS}}", "scripts.html"),
    ]:
        p_path = partials_dir / filename
        p_content = p_path.read_text(encoding="utf-8") if p_path.exists() else ""
        html = html.replace(placeholder, p_content)

    partner_html = _render_partner_partial(partials_dir, report_data)
    job_html = _render_job_partial(partials_dir, report_data)
    edu_html = _render_education_partial(partials_dir, report_data)

    html = html.replace("{{PARTIAL_PARTNER_PROFILE}}", partner_html)
    html = html.replace("{{PARTIAL_JOB_PROFILE}}", job_html)
    html = html.replace("{{PARTIAL_EDUCATION_PROFILE}}", edu_html)

    # Dynamically inject the active topic's sidebar nav link right below Dashboard
    active_nav = None
    if partner_html:
        active_nav = ("#partner-profile-section", "Partner Profile", "nav-badge-partner", "7th")
    elif job_html:
        active_nav = ("#job-profile-section", "Job Profile", "nav-badge-job", "10th")
    elif edu_html:
        active_nav = ("#education-profile-section", "Education Profile", "nav-badge-education", "9th")

    if active_nav:
        href, label, badge_id, badge_txt = active_nav
        ys_m = re.search(r'<a[^>]*href="#sec-yearly-summary"[^>]*>.*?</a>', html, flags=re.DOTALL)
        dash_m = re.search(r'<a[^>]*href="#sec-dashboard"[^>]*>.*?</a>', html, flags=re.DOTALL)
        if ys_m:
            nav_item = (
                ys_m.group(0)
                .replace('href="#sec-yearly-summary"', f'href="{href}"')
                .replace("Yearly Summary", label)
                .replace('id="nav-badge-yearly"', f'id="{badge_id}"')
            )
            nav_item = re.sub(r'>\s*\d+Y\s*<', f'>{badge_txt}<', nav_item)
            if dash_m:
                html = html.replace(dash_m.group(0), dash_m.group(0) + "\n      " + nav_item, 1)
            else:
                html = html.replace(ys_m.group(0), nav_item + "\n      " + ys_m.group(0), 1)

    return html


def export_dashboard(
    report_data: dict,
    templates_dir: str = "templates",
    output_path: str = "kp_report_out.html",
    open_browser: bool = True,
):
    root_dir = Path(__file__).resolve().parent.parent
    tpl_path = Path(templates_dir) if Path(templates_dir).is_absolute() else root_dir / templates_dir
    out_file = Path(output_path) if Path(output_path).is_absolute() else root_dir / output_path

    html = _compile_modular_templates(tpl_path, report_data)
    payload = json.dumps(report_data, indent=2)
    marker = "/*__KP_DATA__*/ null"
    if marker not in html:
        raise ValueError(f"Placeholder '{marker}' not found in compiled templates")

    rendered = html.replace(marker, payload)
    out_file.write_text(rendered, encoding="utf-8")
    has_partner = 'id="partner-profile-section"' in rendered
    has_job = 'id="job-profile-section"' in rendered
    has_edu = 'id="education-profile-section"' in rendered
    print(
        f"[OK] Modular dashboard generated: {out_file} "
        f"(partner={has_partner}, job={has_job}, education={has_edu})"
    )
    if open_browser:
        webbrowser.open(out_file.resolve().as_uri())
