"""
kp_astro/console_printer.py
Formats and prints the complete KP Astrology report to the terminal.
"""

from .topic_addons import (
    print_education_profile_console,
    print_job_profile_console,
    print_marriage_partner_console,
)


def print_console_report(data: dict) -> None:
    m = data["meta"]
    print(f"=== KP REPORT: {m['name']} (Active Profile: {m['active_profile']}) | Topic: {m['topic']} ===")
    print(f"Birth: {m['birth_datetime']} | Lat: {m['lat']}, Lon: {m['lon']}")
    print(f"Engine: Ayanamsa={m['ayanamsa']}, Node={m['node_type']}, YearDays={m['year_days']}\n")

    print(f"=== 1. CUSP SUB-LORD (KP YES/NO CHECK | Negative Houses: {tuple(m['neg_houses'])}) ===")
    for c in data["cusp_checks"]:
        warn_str = " [WARN: 12th/Neg Strong in Sub-Lord]" if c["warn"] else ""
        print(
            f"Cusp {c['cusp']:2d} ({c['sign']:9s}) | Sub-Lord: {c['sub_lord']:8s} "
            f"-> Signifies: {c['signifies']} | {c['verdict']}{warn_str}"
        )

    print_marriage_partner_console(data)
    print_job_profile_console(data)
    print_education_profile_console(data)

    print(f"\n=== 2. KP LEVELS A-D BREAKDOWN BY HOUSE {tuple(m['target_houses'])} ===")
    for h_str, lvls in data["house_levels"].items():
        print(f"House {int(h_str):2d}: {lvls}")

    cs = data["combined_summary"]
    print(f"\n=== 3. COMBINED MASTER SUMMARY (HOUSES {tuple(m['target_houses'])}) ===")
    print(f"Level A (Strongest - Star of Occupant) : {cs['A']}")
    print(f"Level B (Strong    - Occupant)         : {cs['B']}")
    print(f"Level C (Moderate  - Star of Owner)    : {cs['C']}")
    print(f"Level D (Mild      - House Owner)      : {cs['D']}")
    print(f"Negative Houses {tuple(m['neg_houses'])} Strong (A/B)   : {cs['neg_strong_ab']}")

    print(f"\n=== 4. {m['depth_name']} TIMELINE ({m['window_start']} to {m['window_end']}) ===")
    for item in data["timeline"]:
        chain_str = " - ".join(f"{p:8s}" for p in item["chain"])
        neg_tag = f" [WARN: {','.join(item['warn_lords'])} in Neg A/B]" if item["warn_lords"] else ""
        print(f"{chain_str} : {item['start']} to {item['end']}  [{item['tag']}]{neg_tag}")
    if not data["timeline"]:
        print("No Dasha periods matched filter_favorable_only = true in this window.")

    print(f"\n=== 5. TOP GROUPED PEAK WINDOWS FOR '{m['topic']}' ===")
    for rank, win in enumerate(data["peak_windows"], start=1):
        print(
            f"#{rank:2d} | {win['window']:20s} ({win['days_count']}d) | "
            f"Peak: {win['peak_score']:5.1f} pts ({win['peak_strength_pct']:3d}%) | {win['reasons']}"
        )

    print(f"\n=== 6. TOP {len(data['exact_dates'])} EXACT TRIGGER DATES FOR '{m['topic']}' ===")
    for rank, item in enumerate(data["exact_dates"], start=1):
        print(
            f"#{rank:2d} | {item['date']} ({item['weekday']}) | "
            f"Score: {item['score']:5.1f} pts ({item['strength_pct']:3d}%) | {item['reasons']}"
        )

    myo = data.get("multi_year_outlook")
    if myo:
        print(f"\n=== 7. {myo['years']}-YEAR MULTI-TOPIC OUTLOOK ({myo['start_date']} to {myo['end_date']}) ===")
        for t in myo["topics"]:
            print(f"\n[{t['topic_label'].upper()}] -> {t['verdict']} (Score: {t['outlook_score']}/100 | Fav: {t['favorable_pct']}% | Caution: {t['caution_pct']}%)")
            for pos in t["positives"]:
                print(f"  + POSITIVE: {pos}")
            for neg in t["negatives"]:
                print(f"  - NEGATIVE: {neg}")
            bv = t.get("body_vulnerabilities")
            if bv and bv.get("watchlist"):
                print("  * BODY-PART SENSITIVITY (CAUTION WATCHLIST):")
                for w in bv["watchlist"]:
                    print(f"    - {w['span']}: {w['body_parts']}")


    pe = data.get("past_events")
    if pe and pe.get("entries"):
        print(f"\n=== 8. MAJOR PAST EVENTS ({pe['start_year']}–{pe['end_year']}) ===")
        for row in pe["entries"]:
            print(f"\n[{row['year']}] Active: {', '.join(row['chains'])}")
            for ev in row["positives"]:
                print(f"  + {ev['label']} ({ev['period']}, {ev['strength_pct']}%) | H{ev['matched_houses']}")
            for ev in row["negatives"]:
                print(f"  - {ev['label']} ({ev['period']}, {ev['strength_pct']}%) | H{ev['matched_houses']}")
