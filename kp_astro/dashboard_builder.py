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

from kp_astro.constants import (
    AYANAMSA_MAP,
    DEPTH_NAMES,
)
from kp_astro.chart_math import (
    analyze_kp_significators,
    build_combined_summary,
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
    analyze_marriage_partner_profile,
)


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

    yearly_summary = build_yearly_summary(
        birth_cfg=birth_cfg,
        engine_cfg=engine_cfg,
        query_cfg=query_cfg,
        outlook_cfg=outlook_cfg,
        planets=planets,
        planet_houses=planet_houses,
        cusp_eval=cusp_eval,
        peak_dates=clean_ranked_days,
    )

    partner_profile = None
    if topic_key == "marriage":
        partner_profile = analyze_marriage_partner_profile(
            planets=planets,
            cusps=cusps,
            p_info=planet_info,
            p_houses=planet_houses,
            cusp_eval=cusp_eval,
        )

    return {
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
    if "{{PARTIAL_PARTNER_PROFILE}}" in html:
        html = html.replace("{{PARTIAL_PARTNER_PROFILE}}", partner_html)
    elif partner_html:
        kpi_end = html.find("Target vs Negative Houses")
        if kpi_end != -1:
            div1 = html.find("</div>", kpi_end)
            div2 = html.find("</div>", div1 + 6) if div1 != -1 else -1
            if div2 != -1:
                html = html[:div2 + 6] + chr(10) + partner_html + chr(10) + html[div2 + 6:]

    if partner_html:
        ys_m = re.search(r'<a[^>]*href="#sec-yearly-summary"[^>]*>.*?</a>', html, flags=re.DOTALL)
        dash_m = re.search(r'<a[^>]*href="#sec-dashboard"[^>]*>.*?</a>', html, flags=re.DOTALL)
        if ys_m:
            p_nav = (
                ys_m.group(0)
                .replace('href="#sec-yearly-summary"', 'href="#partner-profile-section"')
                .replace("Yearly Summary", "Partner Profile")
                .replace('id="nav-badge-yearly"', 'id="nav-badge-partner"')
            )
            p_nav = re.sub(r'>\s*\d+Y\s*<', '>7th<', p_nav)
            if dash_m:
                html = html.replace(dash_m.group(0), dash_m.group(0) + chr(10) + "      " + p_nav, 1)
            else:
                html = html.replace(ys_m.group(0), p_nav + chr(10) + "      " + ys_m.group(0), 1)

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
    has_card = 'id="partner-profile-section"' in rendered
    print(f"[OK] Modular dashboard generated: {out_file} (partner_card_injected={has_card})")
    if open_browser:
        webbrowser.open(out_file.resolve().as_uri())
