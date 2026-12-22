"""
kp_astro/constants.py
Universal KP Astrology constants, default configuration, built-in profiles,
topic presets, anatomical mappings, and marriage partner industry tables.
"""

from datetime import datetime
import swisseph as swe

# =====================================================================
# 1. DEFAULT CONFIGURATION & MULTI-PROFILE PRESETS
# =====================================================================
DEFAULT_CONFIG = {
    "birth": {
        "name": "Sample Chart",
        "datetime": datetime(1963, 10, 30, 22, 5, 0),
        "tz_offset_hours": 5.5,
        "lat": 11.2195,
        "lon": 78.1678,
    },
    "engine": {
        "ayanamsa": "LAHIRI",
        "node_type": "MEAN",
        "year_days": 365.2425,
    },
    "query": {
        "topic": "debt_recovery",
        "topic_presets": {
            "debt_recovery":  {"cusps": (6, 11), "houses": (2, 6, 11),     "neg_houses": (5, 8, 12)},
            "finance":        {"cusps": (2, 11), "houses": (2, 6, 10, 11), "neg_houses": (6, 8, 12)},
            "job":            {"cusps": (6, 10), "houses": (2, 6, 10, 11), "neg_houses": (5, 8)},
            "marriage":       {"cusps": (7,),    "houses": (2, 7, 11),     "neg_houses": (1, 6, 10)},
            "relocation":     {"cusps": (3, 4),  "houses": (3, 4, 11),     "neg_houses": (2, 8, 12)},
            "foreign_travel": {"cusps": (9, 12), "houses": (3, 9, 12),     "neg_houses": (2, 4, 11)},
            "property":       {"cusps": (4,),    "houses": (4, 11, 12),    "neg_houses": (3, 5, 8)},
            "education":      {"cusps": (4, 9),  "houses": (4, 5, 9, 11),  "neg_houses": (3, 6, 8)},
            "health":         {"cusps": (1, 6),  "houses": (1, 5, 11),     "neg_houses": (6, 8, 12)},
        },
        "window_start": datetime(2027, 1, 1),
        "window_end": datetime(2030, 7, 31),
        "dasha_depth": 4,
        "top_n_dates": 10,
        "enable_transit_match": True,
        "filter_favorable_only": True,
    },
    "outlook": {
        "outlook_years": 3,
        "outlook_start": "today",
        "outlook_dasha_depth": 3,
        "outlook_topics": "all",
        "yearly_summary_years": 5,
        "yearly_summary_start": "",
    },
    "past_events": {
        "years": 10,
        "end_year": 0,      # 0 = current year (or set e.g. 2025)
        "dasha_depth": 3,   # 3 = Antardasha (recommended for yearly scan)
    },
}

# Built-in fallback dictionary if profile sections are not yet in kp_config.properties
BUILT_IN_PROFILES = {
    "mitra": {
        "name": "Mitra",
        "datetime": datetime(1998, 5, 15, 10, 30, 0),
        "tz_offset_hours": 5.5,
        "lat": 13.0827,
        "lon": 80.2707,
    },
    "pavii": {
        "name": "Pavii",
        "datetime": datetime(1996, 8, 22, 14, 15, 0),
        "tz_offset_hours": 5.5,
        "lat": 13.0827,
        "lon": 80.2707,
    },
    "dhanya": {
        "name": "Dhanya",
        "datetime": datetime(2001, 2, 10, 8, 45, 0),
        "tz_offset_hours": 5.5,
        "lat": 13.0827,
        "lon": 80.2707,
    },
    "jag": {
        "name": "Jag",
        "datetime": datetime(1963, 10, 30, 22, 5, 0),
        "tz_offset_hours": 5.5,
        "lat": 11.2195,
        "lon": 78.1678,
    },
}

# =====================================================================
# 2. UNIVERSAL ASTROLOGICAL CONSTANTS
# =====================================================================
AYANAMSA_MAP = {
    "KP": swe.SIDM_KRISHNAMURTI,
    "LAHIRI": swe.SIDM_LAHIRI,
}

NODE_MAP = {
    "MEAN": swe.MEAN_NODE,
    "TRUE": swe.TRUE_NODE,
}

SIGN_NAMES = [
    "Mesham", "Rishabam", "Mithunam", "Kadakam", "Simham", "Kanni",
    "Thulam", "Vrichikam", "Dhanusu", "Makaram", "Kumbham", "Meenam"
]

SIGN_LORDS = [
    "Sevvai", "Sukran", "Budhan", "Chandra", "Sooriyan", "Budhan",
    "Sukran", "Sevvai", "Guru", "Shani", "Shani", "Guru"
]

PLANET_CYCLE = [
    "Ketu", "Sukran", "Sooriyan", "Chandra", "Sevvai",
    "Rahu", "Guru", "Shani", "Budhan"
]

DASHA_YEARS = {
    "Ketu": 7, "Sukran": 20, "Sooriyan": 6, "Chandra": 10, "Sevvai": 7,
    "Rahu": 18, "Guru": 16, "Shani": 19, "Budhan": 17
}

NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Karthigai", "Rohini", "Mrigashira", "Thiruvathirai",
    "Punarpoosam", "Poosam", "Ayilyam", "Magam", "Pooram", "Uthiram",
    "Hastham", "Chithirai", "Swathi", "Visakam", "Anusham", "Kettai",
    "Moolam", "Pooradam", "Uthiradam", "Thiruvonam", "Avittam", "Sathayam",
    "Poorattadhi", "Uthirattadhi", "Revathi"
]

NAK_SPAN = 40.0 / 3.0  # 13° 20' in decimal degrees

LEVEL_WEIGHTS = {
    "A": 6.0,
    "B": 4.5,
    "C": 1.5,
    "D": 1.0,
}

DEPTH_NAMES = {
    1: "MAHA DASHA",
    2: "BHUKTI",
    3: "ANTARDASHA",
    4: "SOOKSHMA",
    5: "PRANA",
}

TOPIC_LABELS = {
    "debt_recovery": "Debt Recovery",
    "finance": "Finance & Wealth",
    "job": "Job & Career",
    "marriage": "Marriage & Relationships",
    "relocation": "Domestic Relocation",
    "foreign_travel": "Foreign Travel & Overseas",
    "property": "Property & Assets",
    "education": "Education & Learning",
    "health": "Health & Vitality",
}

# Classical KP Medical Astrology Anatomical Mappings
HOUSE_BODY_PARTS = {
    1: "Head & Brain",
    2: "Right Eye, Throat & Teeth",
    3: "Right Ear, Neck & Shoulders",
    4: "Chest, Lungs & Heart",
    5: "Upper Abdomen, Stomach & Liver",
    6: "Intestines, Lower Abdomen & Kidneys",
    7: "Lower Back & Pelvic Region",
    8: "Excretory & Groin Region",
    9: "Hips, Thighs & Sciatic Nerves",
    10: "Knees & Joints",
    11: "Left Ear, Calves & Ankles",
    12: "Left Eye & Feet",
}

PLANET_BODY_PARTS = {
    "Sooriyan": "Heart, Right Eye, Spine & Bones",
    "Chandra": "Left Eye, Lungs, Stomach & Fluids",
    "Sevvai": "Blood, Muscles, Head & Inflammation",
    "Budhan": "Nerves, Skin, ENT & Airways",
    "Guru": "Liver, Pancreas & Ears",
    "Sukran": "Throat, Kidneys & Eyes",
    "Shani": "Bones, Teeth, Knees & Joints",
    "Rahu": "Nerves, Breathing & Allergies",
    "Ketu": "Spine, Nerves & Feet",
}

# Marriage Partner Origin & Career Mappings
SIGN_ELEMENT_DIRECTION = {
    "Mesham":    ("Fire",  "East"),
    "Simham":    ("Fire",  "East"),
    "Dhanusu":   ("Fire",  "East"),
    "Rishabam":  ("Earth", "South"),
    "Kanni":     ("Earth", "South"),
    "Makaram":   ("Earth", "South"),
    "Mithunam":  ("Air",   "West"),
    "Thulam":    ("Air",   "West"),
    "Kumbham":   ("Air",   "West"),
    "Kadakam":   ("Water", "North"),
    "Vrichikam": ("Water", "North"),
    "Meenam":    ("Water", "North"),
}

PLANET_INDUSTRIES = {
    "Sooriyan": "Government/Public Sector, Executive Leadership, Administration, Healthcare",
    "Chandra":  "Hospitality, HR/People Operations, Public Relations, FMCG, Retail",
    "Sevvai":   "Engineering, Defense/Security, Real Estate Construction, Manufacturing, Surgery",
    "Budhan":   "IT/Software, Data Analytics, Media, Communications, Finance/Accounting, Trading",
    "Guru":     "Banking/Wealth Management, Education/Academia, Legal, Consulting, Advisory",
    "Sukran":   "Design/Architecture, Luxury/Lifestyle Retail, Real Estate, Media/Arts, Hospitality",
    "Shani":    "Infrastructure, Heavy Industry, Supply Chain/Logistics, Law, Operations",
    "Rahu":     "Multinational Tech/AI, Foreign Trade, Aviation, Research, Unconventional Startups",
    "Ketu":     "Specialized Research, Medicine/Pharma, Spiritual/Wellness, Niche Consulting",
}

TAMIL_WEEKDAYS = [
    "Thingal (திங்கள்)",     # Monday
    "Sevvai (செவ்வாய்)",    # Tuesday
    "Budhan (புதன்)",        # Wednesday
    "Viyazhan (வியாழன்)",   # Thursday
    "Velli (வெள்ளி)",        # Friday
    "Sani (சனி)",            # Saturday
    "Gnayiru (ஞாயிறு)",      # Sunday
]

THITHI_NAMES = [
    "Prathamai (பிரதமை)", "Dwitiyai (துவிதியை)", "Tritiyai (திருதியை)",
    "Chaturthi (சதுர்த்தி)", "Panchami (பஞ்சமி)", "Shashti (சஷ்டி)",
    "Saptami (சப்தமி)", "Ashtami (அஷ்டமி)", "Navami (நவமி)",
    "Dashami (தசமி)", "Ekadashi (ஏகாதசி)", "Dwadashi (துவாதசி)",
    "Trayodashi (திரயோதசி)", "Chaturdashi (சதுர்தசி)",
]

YOGAM_NAMES = [
    "Vishkambam (விஷ்கம்பம்)", "Preethi (ப்ரீதி)", "Ayushman (ஆயுஷ்மான்)",
    "Sowbhagyam (சௌபாக்யம்)", "Sobhanam (சோபனம்)", "Athigandam (அதிகண்டம்)",
    "Sukarmam (சுகர்மம்)", "Dhrithi (திருதி)", "Soolam (சூலம்)",
    "Kandam (கண்டம்)", "Virutthi (விருத்தி)", "Dhruvam (துருவம்)",
    "Vyagatham (வியாகாதம்)", "Harshanam (ஹர்ஷணம்)", "Vajram (வஜ்ரம்)",
    "Siddhi (சித்தி)", "Vyatipatham (வியதிபாதம்)", "Variyan (வரியான்)",
    "Parigam (பரிகம்)", "Sivam (சிவம்)", "Siddham (சித்தம்)",
    "Sadhyam (சாத்தியம்)", "Subham (சுபம்)", "Suklam (சுக்லம்)",
    "Brahma (பிரம்மா)", "Mahendram (மகேந்திரம்)", "Vaidhrithi (வைதிருதி)",
]

KARANAM_MOVABLE = [
    "Bavam (பவம்)", "Balavam (பாலவம்)", "Kaulavam (கௌலவம்)",
    "Taitilam (தைதுலம்)", "Karajai (கரசை)", "Vanijai (வணிசை)",
    "Bhadra / Vishti (பத்திரை)",
]
