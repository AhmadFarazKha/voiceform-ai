"""Transparent multilingual lexicons for VoiceForm AI extraction.

Everything the extractor knows is listed here, in the open: English and
Roman Urdu number words, status / issue / severity phrases, negation
phrases, known locations and reporter names. No hidden model weights.
Speech-to-text is upstream and out of scope: input is a transcript.
"""
from __future__ import annotations

# --- number words (English + Roman Urdu) -----------------------------------
NUMBER_WORDS: dict[str, int] = {
    # English
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    # Roman Urdu
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5,
    "panch": 5, "chhe": 6, "cheh": 6, "saat": 7, "aath": 8, "nau": 9,
    "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18,
    "unnees": 19, "bees": 20, "ikkees": 21, "baees": 22, "teees": 23,
    "chaubees": 24, "pachees": 25, "chhabbees": 26, "sattaees": 27,
    "athaeis": 28, "untees": 29, "tees": 30, "iktees": 31, "battees": 32,
    "taintees": 33, "chauntees": 34, "paintees": 35, "chhattees": 36,
    "saintees": 37, "artees": 38, "untaalees": 39, "chalees": 40,
    "iktaalees": 41, "byaalees": 42, "taintaalees": 43, "chavalees": 44,
    "paintalees": 45, "chhiyaalees": 46, "saintalees": 47, "artaalees": 48,
    "unchaas": 49, "pachaas": 50, "ikyaavan": 51, "baavan": 52,
    "tirpan": 53, "chauvan": 54, "pachpan": 55, "chhappan": 56,
    "sattaavan": 57, "athavan": 58, "unsath": 59, "saath": 60,
    "iksath": 61, "baasath": 62, "tirsath": 63, "chausath": 64,
    "painsath": 65, "chhiyaasath": 66, "sarsath": 67, "arsath": 68,
    "unhattar": 69, "sattar": 70, "ikhattar": 71, "bahattar": 72,
    "tihattar": 73, "chauhattar": 74, "pachhattar": 75, "chhihattar": 76,
    "sathattar": 77, "athhattar": 78, "unaasi": 79, "assi": 80,
    "ikyaasi": 81, "bayaasi": 82, "tiraasi": 83, "chauraasi": 84,
    "pachaasi": 85, "chhiyaasi": 86, "sataasi": 87, "athaasi": 88,
    "navaasi": 89, "nabbay": 90, "ikyaanvay": 91, "baanvay": 92,
    "tiraanvay": 93, "chauraanvay": 94, "pachaanvay": 95,
    "chhiyaanvay": 96, "sataanvay": 97, "athaanvay": 98, "ninyaanvay": 99,
}
MULTIPLIERS: dict[str, int] = {
    "hundred": 100, "sau": 100, "thousand": 1000, "hazaar": 1000,
    "hazar": 1000,
}

# Units that mark a nearby number as the form quantity.
QUANTITY_UNITS = [
    "boxes", "box", "dabbe", "dabba", "units", "unit", "items", "item",
    "pieces", "piece", "cartons", "carton", "meters checked",
    "meter check", "checked", "check kiye", "check ki", "inspected",
    "parts", "part", "purze", "bags", "bag", "boriyan", "bori",
    "deliveries", "readings", "reading",
]

# --- status phrases ---------------------------------------------------------
# Order matters inside a category only for evidence reporting; conflict
# detection compares categories (positive vs faulty vs pending).
STATUS_PHRASES: dict[str, list[str]] = {
    "ok": ["working fine", "all ok", "is ok", "status ok", "theek hai",
           "theek chal raha", "chal raha hai", "sahi chal raha",
           "koi kharabi nahi", "bilkul theek"],
    "faulty": ["faulty", "not working", "broken down", "kharab hai",
               "kharab ho gaya", "band para hai", "band hai",
               "kaam nahi kar raha", "chal nahi raha"],
    "pending": ["still pending", "pending hai", "baaki hai", "baqi hai",
                "abhi baaki", "not done yet", "reh gaya hai"],
    "completed": ["completed", "work done", "mukammal ho gaya",
                  "kaam ho gaya", "ho gaya hai", "done hai"],
    "delivered": ["delivered", "pohcha diya", "pohanch gaya",
                  "deliver ho gaya", "de diya hai"],
}
POSITIVE_STATUSES = {"ok", "completed", "delivered"}

# --- issue phrases ----------------------------------------------------------
ISSUE_PHRASES: dict[str, list[str]] = {
    "leakage": ["leakage", "leak hai", "leak ho raha", "paani leak"],
    "wiring": ["wiring fault", "wiring ka masla", "bijli ka masla",
               "short circuit", "wire jali"],
    "damage": ["damaged", "toota hua", "toot gaya", "damage hai",
               "crack hai"],
    "missing_items": ["items missing", "missing items", "samaan kam hai",
                      "dabbe kam", "gum ho gaya", "kam nikle"],
    "delay": ["delayed", "delay hai", "der ho gayi", "late ho gaya",
              "der se pohancha"],
    "overheating": ["overheating", "bohat garam", "garam ho raha",
                    "heat zyada"],
    "noise": ["loud noise", "awaaz aa rahi", "shor kar raha",
              "noise hai"],
}

# Negation: explicitly "no problem" -> issue none, severity none.
NEGATION_PHRASES = [
    "koi masla nahi", "koi kharabi nahi", "koi issue nahi",
    "no issue", "no problem", "no fault", "sab theek hai",
    "sab kuch theek",
]

# --- severity phrases (checked strongest first) -----------------------------
SEVERITY_PHRASES: dict[str, list[str]] = {
    "critical": ["critical", "khatarnak", "bohat zyada sangeen",
                 "sangeen hai", "emergency hai", "fori action"],
    "high": ["high severity", "severity high", "bohat zyada hai",
             "zyada masla", "serious hai", "bara masla"],
    "medium": ["medium severity", "darmiyana", "moderate hai",
               " darmiyani "],
    "low": ["low severity", "halka sa", "mamuli", "chhota masla",
            "minor hai", "kam hai"],
}

# --- locations (gazetteer; longest match wins) ------------------------------
LOCATIONS = [
    "DHA Phase 6", "North Nazimabad", "Johar Town", "Bahria Town",
    "Bani Gala", "G-11 Markaz", "G-11", "F-7", "I-8", "Saddar",
    "Clifton", "Gulberg", "Korangi", "Rawalpindi", "Islamabad",
    "Lahore", "Karachi", "Peshawar", "Multan", "Faisalabad",
    "Hyderabad", "Quetta", "Gujranwala", "Sialkot",
]

REPORTER_NAMES = [
    "Ahmed Raza", "Fatima Noor", "Bilal Hussain", "Ayesha Khan",
    "Usman Tariq", "Maryam Aslam", "Hassan Ali", "Zainab Iqbal",
    "Omar Farooq", "Hira Shahid", "Ali Hamza", "Noor Fatima",
]

ASSET_PREFIXES = {"SITE", "DLV", "MTR", "AST", "GEN", "PMP"}
# Keyword -> implied prefix when the speaker gives only the number.
ASSET_KEYWORDS = {
    "meter": "MTR", "site": "SITE", "delivery": "DLV",
    "asset": "AST", "generator": "GEN", "pump": "PMP",
}

ROMAN_URDU_MARKERS = {
    "hai", "hain", "ka", "ki", "ke", "mein", "nahi", "gaya", "gayi",
    "kiya", "kiye", "raha", "rahi", "aur", "bhi", "kal", "aaj",
    "masla", "theek", "kharab", "baaki", "wala", "wali", "mera",
    "meri", "main", "bol", "check", "wala", "pohcha", "diya",
}
ENGLISH_MARKERS = {
    "the", "is", "at", "checked", "reported", "status", "follow",
    "quantity", "boxes", "delivered", "completed", "pending",
    "severity", "issue", "location", "tomorrow", "next", "week",
}
