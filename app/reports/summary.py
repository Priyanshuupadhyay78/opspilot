import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.llm.client import complete
from app.reports.metrics import DORMANT_DAYS

PROMPT_DIR = Path(__file__).parent / "prompts"
PROMPT_FILE = "weekly_summary_v1.txt"
MAX_ATTEMPTS = 2
NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
REVENUE_RE = re.compile(r"\b(revenue|growth|sales)\b", re.IGNORECASE)
UP_RE = re.compile(
    r"\b(rose|rises?|rising|grew|increas\w*|higher|gain\w*)\b"
    r"|\bup\s+(by\s+)?\d|\bwent up\b",
    re.IGNORECASE,
)
DOWN_RE = re.compile(
    r"\b(down|fell|falls?|falling|declin\w*|dip\w*|drop\w*|decreas\w*|lower|lost|lose|slid\w*)\b"
    r"|\bdown\s+(by\s+)?\d",
    re.IGNORECASE,
)
MINUS_RE = re.compile(r"(?<!\w)-\s?\d")  # a signed number such as -28.4
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


@dataclass
class SummaryResult:
    text: str
    passed_check: bool
    violations: list[str] = field(default_factory=list)
    attempts: int = 1
    input_tokens: int = 0
    output_tokens: int = 0


def _collect_numbers(obj) -> list[float]:
    """Every numeric value in the facts we gave the model, as absolute values.
    The number check reads unsigned digits, so signs are checked separately
    by direction_ok()."""
    if isinstance(obj, bool):
        return []
    if isinstance(obj, (int, float)):
        return [abs(float(obj))]
    if isinstance(obj, dict):
        return [n for v in obj.values() for n in _collect_numbers(v)]
    if isinstance(obj, list):
        return [n for v in obj for n in _collect_numbers(v)]
    return []


def find_ungrounded_numbers(text: str, allowed: list[float]) -> list[str]:
    """Return numbers in the text that match no allowed value.
    A small tolerance absorbs rounding: 12.34 may be written as 12.3."""
    violations = []
    for raw in NUMBER_RE.findall(text):
        value = float(raw.replace(",", ""))
        if not any(abs(value - a) <= max(0.5, 0.005 * abs(a)) for a in allowed):
            violations.append(raw)
    return violations


def direction_ok(text: str, growth_pct: float | None) -> bool:
    """Fail only when a revenue sentence contradicts the data: it has a
    wrong-direction cue and no right-direction cue. Sentences that don't
    mention revenue, growth, or sales are not checked."""
    if growth_pct is None or growth_pct == 0:
        return True

    if growth_pct < 0:
        right, wrong = [DOWN_RE, MINUS_RE], [UP_RE]
    else:
        right, wrong = [UP_RE], [DOWN_RE, MINUS_RE]

    for sentence in SENTENCE_SPLIT.split(text):
        if not REVENUE_RE.search(sentence):
            continue
        has_right = any(p.search(sentence) for p in right)
        has_wrong = any(p.search(sentence) for p in wrong)
        if has_wrong and not has_right:
            return False
    return True


# Typographic characters the model sometimes writes. Plain ASCII is safer for
# Windows consoles, Excel, and email.
REPLACEMENTS = {
    "\u2010": "-",  # hyphen
    "\u2011": "-",  # non-breaking hyphen
    "\u2013": "-",  # en dash
    "\u2014": "-",  # em dash
    "\u00a0": " ",  # non-breaking space
    "\u202f": " ",  # narrow no-break space
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
}


def normalize_text(text: str) -> str:
    for src, dst in REPLACEMENTS.items():
        text = text.replace(src, dst)
    return text


def generate_summary(kpis: dict) -> SummaryResult:
    facts = {
        "kpis": kpis,
        "constants": {
            "current_week_days": 7,
            "previous_week_days": 7,
            "dormant_threshold_days": DORMANT_DAYS,
        },
    }
    allowed = _collect_numbers(facts)
    growth = kpis.get("revenue_growth_pct")
    system = (PROMPT_DIR / PROMPT_FILE).read_text(encoding="utf-8")
    user = "Weekly metrics (JSON):\n" + json.dumps(facts, indent=2)

    total_in = total_out = 0
    text = ""
    violations: list[str] = []
    wrong_direction = False

    for attempt in range(1, MAX_ATTEMPTS + 1):
        result = complete(system, user)
        total_in += result.input_tokens
        total_out += result.output_tokens
        text = normalize_text(result.text)
        violations = find_ungrounded_numbers(text, allowed)
        wrong_direction = not direction_ok(text, growth)

        if not violations and not wrong_direction:
            return SummaryResult(text, True, [], attempt, total_in, total_out)

        # Retry and tell the model exactly what was wrong
        problems = []
        if violations:
            problems.append(
                f"it used numbers that are not in the metrics: {violations}"
            )
        if wrong_direction:
            problems.append("it described the revenue change in the wrong direction")
        user += (
            "\n\nYour previous draft had problems: "
            + "; ".join(problems)
            + ". Rewrite it using only the metrics above."
        )

    # Still failing after retries: return it flagged. The caller must not publish it.
    failed_checks = list(violations)
    if wrong_direction:
        failed_checks.append("direction")
    return SummaryResult(text, False, failed_checks, MAX_ATTEMPTS, total_in, total_out)


if __name__ == "__main__":
    from app.db.session import SessionLocal
    from app.reports.metrics import compute_weekly_kpis, load_transactions

    with SessionLocal() as session:
        df = load_transactions(session)

    kpis = compute_weekly_kpis(df)
    result = generate_summary(kpis)

    print(result.text)
    print()
    print("passed_check:", result.passed_check)
    print("violations:", result.violations)
    print("attempts:", result.attempts)
    print("tokens in/out:", result.input_tokens, result.output_tokens)
