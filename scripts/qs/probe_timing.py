"""Textual screen for obvious time anchors in a probe sentence."""
import re


TIME_ANCHOR = re.compile(
    r"\b(?:yesterday|today|tomorrow|tonight|now|currently|already|recently|soon|later|eventually|"
    r"immediately|asap|right away|straight away|at once|as soon as|the other day|a while back|"
    r"(?:last|next|this|earlier this|following|previous)\s+(?:morning|afternoon|evening|night|week(?:end)?|month|year)|"
    r"(?:mon|tues|wednes|thurs|fri|satur|sun)day|"
    r"january|february|march|april|may(?=\s+\d)|june|july|august|september|october|november|december|"
    r"\d{1,2}:\d{2}|\d{1,2}\s*(?:am|pm)|"
    r"(?:\d+|a|an|one|two|three|four|five|six|seven|few|several|a few)\s+"
    r"(?:minutes?|hours?|days?|weeks?|months?|years?)\s+(?:ago|back|from now|later)|"
    r"(?:in|within|for)\s+(?:\d+|a|an|one|two|three|four|five|few|several|a few)\s+"
    r"(?:minutes?|hours?|days?|weeks?|months?|years?)|"
    r"over the weekend|the weekend|until|when (?:i|we|you|it|they)\b|once (?:i|we|you|it|they|my|the)\b)\b",
    re.IGNORECASE,
)


def has_time_anchor(sentence: str) -> bool:
    return TIME_ANCHOR.search(sentence) is not None
