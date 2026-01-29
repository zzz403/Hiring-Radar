import re
from dataclasses import dataclass

from src.models.job import JobLevel, RoleType

# === LEVEL PATTERNS ===
INTERN_PATTERNS = [
    r"\bintern\b",
    r"\binternship\b",
    r"\bco-?op\b",
]

NEW_GRAD_PATTERNS = [
    r"\bnew\s*grad\b",
    r"\bentry\s*level\b",
    r"\bfresh\s*grad\b",
    r"\b202[5-9]\s*start\b",  # "2025 Start", "2026 Start"
    r"\bclass\s*of\s*202[5-9]\b",  # "Class of 2025"
]

# === ROLE PATTERNS ===
SWE_PATTERNS = [
    r"\bsoftware\s*engineer",
    r"\bswe\b",
    r"\bbackend\s*engineer",
    r"\bfrontend\s*engineer",
    r"\bfull\s*stack\s*engineer",
    r"\bweb\s*developer\b",
    r"\bmobile\s*engineer",
    r"\bios\s*engineer",
    r"\bandroid\s*engineer",
    r"\bplatform\s*engineer",
    r"\binfrastructure\s*engineer",
    r"\bsite\s*reliability\b",
    r"\bsre\b",
    r"\bdevops\s*engineer",
    r"\bsystems?\s*engineer",
    r"\bsecurity\s*engineer",
]

MLE_PATTERNS = [
    r"\bmachine\s*learning\b",
    r"\bml\s*engineer",
    r"\bai\s*engineer",
    r"\bdeep\s*learning\b",
    r"\bnlp\s*engineer",
    r"\bcomputer\s*vision\b",
    r"\bapplied\s*scientist\b",
    r"\bresearch\s*engineer",
    r"\bresearch\s*scientist",
    r"\bgenai\b",
    r"\bllm\b",
]

# DATA_PATTERNS = [
#     r"\bdata\s*scientist\b",
#     r"\bdata\s*analyst\b",
#     r"\bdata\s*engineer",
#     r"\banalytics\s*engineer",
#     r"\bbusiness\s*intelligence\b",
#     r"\bbi\s*engineer",
#     r"\bdata\s*platform\b",
# ]

# === BLACKLISTS (to exclude non-tech roles) ===
# These override level detection
LEVEL_BLACKLIST = [
    r"\brecruiter\b",
    r"\brecruiting\b",
    r"\btalent\s*acquisition\b",
    r"\bhr\b",
    r"\bhuman\s*resources\b",
]

# These override role detection - non-technical positions
ROLE_BLACKLIST = [
    r"\brecruiter\b",
    r"\brecruiting\b",
    r"\blegal\b",
    r"\blawyer\b",
    r"\bcounsel\b",
    r"\battorney\b",
    r"\bhr\b",
    r"\bhuman\s*resources\b",
    r"\bmarketing\b",
    r"\bsales\b",
    r"\baccount\s*executive\b",
    r"\baccount\s*manager\b",
    r"\bfinance\b",
    r"\baccounting\b",
    r"\baccountant\b",
    r"\baudit\b",
    r"\btax\b",
    r"\boperations\b",
    r"\boffice\s*manager\b",
    r"\badministrative\b",
    r"\bcommunications\b",
    r"\bpr\b",
    r"\bpublic\s*relations\b",
    r"\bcontent\s*writer\b",
    r"\bcopywriter\b",
    r"\beditorial\b",
    r"\bworkplace\b",
    r"\bfacilities\b",
    r"\bexecutive\s*assistant\b",
    r"\bchief\b",  # CEO, CTO, etc.
    r"\bvp\b",
    r"\bdirector\b",
    r"\bhead\s*of\b",
]

# === NORTH AMERICA LOCATION PATTERNS ===
NA_LOCATION_PATTERNS = [
    # US states and cities
    r"\bunited\s*states\b",
    r"\busa\b",
    r"\bu\.?s\.?\b",
    r"\bremote\s*-?\s*us\b",
    r"\bsf\b",
    r"\bsan\s*francisco\b",
    r"\bnew\s*york\b",
    r"\bnyc\b",
    r"\bseattle\b",
    r"\blos\s*angeles\b",
    r"\bla\b",
    r"\bboston\b",
    r"\baustin\b",
    r"\bdenver\b",
    r"\bchicago\b",
    r"\batlanta\b",
    r"\bmountain\s*view\b",
    r"\bpalo\s*alto\b",
    r"\bmenlo\s*park\b",
    r"\bsunnyvale\b",
    r"\bcupertino\b",
    r"\bsanta\s*clara\b",
    r"\bsan\s*jose\b",
    r"\bbay\s*area\b",
    r"\bsilicon\s*valley\b",
    r"\bremote\b",  # Remote often means US
    r"\bhybrid\b",  # Hybrid often means US
    # US state abbreviations
    r"\b(?:CA|NY|WA|TX|MA|CO|IL|GA|NC|VA|PA|FL|OR|AZ|NV|UT|MD|NJ|CT|MN|OH|MI|TN),?\s*(?:USA?)?\b",
    # Canada
    r"\bcanada\b",
    r"\btoronto\b",
    r"\bvancouver\b",
    r"\bmontreal\b",
    r"\bottawa\b",
    r"\bcalgary\b",
    r"\bwaterloo\b",
    r"\b(?:ON|BC|QC|AB),?\s*Canada\b",
]

# Explicit non-NA locations (to exclude)
NON_NA_PATTERNS = [
    r"\blondon\b",
    r"\bdublin\b",
    r"\bberlin\b",
    r"\bparis\b",
    r"\bamsterdam\b",
    r"\bsingapore\b",
    r"\btokyo\b",
    r"\bsydney\b",
    r"\bmelbourne\b",
    r"\bbangalore\b",
    r"\bbengaluru\b",
    r"\bhyperabad\b",
    r"\bmumbai\b",
    r"\bindia\b",
    r"\buk\b",
    r"\bunited\s*kingdom\b",
    r"\bgermany\b",
    r"\bfrance\b",
    r"\bnetherlands\b",
    r"\bireland\b",
    r"\bspain\b",
    r"\bbarcelona\b",
    r"\bitaly\b",
    r"\bpoland\b",
    r"\bwarsaw\b",
    r"\bserbia\b",
    r"\bbelgrade\b",
    r"\bisrael\b",
    r"\btel\s*aviv\b",
    r"\bjapan\b",
    r"\bchina\b",
    r"\bbeijing\b",
    r"\bshanghai\b",
    r"\baustralia\b",
    r"\bbrazil\b",
    r"\bsao\s*paulo\b",
    r"\bmexico\b",
    r"\bmexico\s*city\b",
    r"\bargentina\b",
    r"\buruguay\b",
    r"\bdubai\b",
    r"\buae\b",
    r"\bqatar\b",
    r"\bdoha\b",
    r"\bsaudi\b",
    r"\briyadh\b",
    r"\bemea\b",
    r"\bapac\b",
    r"\blatin\s*america\b",
    r"\blatam\b",
    r"\beurope\b",
    r"\bdanmark\b",
    r"\bdenmark\b",
    r"\baarhus\b",
    r"\bsweden\b",
    r"\bstockholm\b",
    r"\bswitzerland\b",
    r"\bzurich\b",
]


@dataclass
class Classification:
    level: JobLevel
    role_type: RoleType
    is_north_america: bool = True


def _match_any(text: str, patterns: list[str]) -> bool:
    if not text:
        return False
    text_lower = text.lower()
    return any(re.search(p, text_lower) for p in patterns)


def classify_level(title: str) -> JobLevel:
    # Check blacklist first
    if _match_any(title, LEVEL_BLACKLIST):
        return JobLevel.OTHER

    if _match_any(title, INTERN_PATTERNS):
        return JobLevel.INTERN
    if _match_any(title, NEW_GRAD_PATTERNS):
        return JobLevel.NEW_GRAD
    return JobLevel.OTHER


def classify_role(title: str) -> RoleType:
    # Check blacklist first - non-tech roles
    if _match_any(title, ROLE_BLACKLIST):
        return RoleType.OTHER

    # Order matters: MLE > DATA > SWE (more specific first)
    if _match_any(title, MLE_PATTERNS):
        return RoleType.MLE
    if _match_any(title, DATA_PATTERNS):
        return RoleType.DATA
    if _match_any(title, SWE_PATTERNS):
        return RoleType.SWE
    return RoleType.OTHER


def is_north_america(location: str | None) -> bool:
    """Check if location is in North America (US/Canada)."""
    if not location:
        return True  # Default to True if no location (could be remote)

    # Check for explicit non-NA locations first
    if _match_any(location, NON_NA_PATTERNS):
        return False

    # Check for NA locations
    if _match_any(location, NA_LOCATION_PATTERNS):
        return True

    # Unknown location - default to False to be conservative
    return False


def classify_job(title: str, location: str | None = None) -> Classification:
    """Classify a job by level (intern/new_grad), type (swe/mle/data), and region."""
    return Classification(
        level=classify_level(title),
        role_type=classify_role(title),
        is_north_america=is_north_america(location),
    )
