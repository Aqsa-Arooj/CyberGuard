"""Fixed values shared by the API. They mirror the frontend content (src/data)."""

LESSON_IDS = (
    "network-security",
    "web-security",
    "malware",
    "ransomware",
    "social-engineering",
    "authentication",
    "encryption",
    "firewalls",
    "data-privacy",
    "digital-forensics",
    "ethical-hacking",
)

# The server decides titles and totals, so a client cannot invent quiz sets.
QUIZ_SETS = {
    "phishing": {"title": "Phishing Awareness Quiz", "total": 6},
    "general": {"title": "Cybersecurity Basics Quiz", "total": 7},
}

RISK_LEVELS = ("Low", "Medium", "High")
FILE_RESULTS = ("Hashed", "Match", "Mismatch")
PASSWORD_LABELS = ("Very weak", "Weak", "Fair", "Strong", "Very strong")

MAX_HISTORY_PER_TABLE = 100  # keep only the newest rows per user and table
