"""Three-dimension labels (docs/annotation_guide_v2.md): polarity x time x completion, seven expected states.

Final since gate G1 (24 December 2026). The midterm's four states stay in schema.py, unchanged.
"""
from __future__ import annotations

POLARITY = {"want": 1, "not_want": -1}
TIME = {"past": -1, "now": 0, "later": 1}
COMPLETION = {"refused": -1, "open": 0, "done": 1}

STATES = {
    "ACTIVE": ("want", "now", "open"),
    "DEFERRED": ("want", "later", "open"),
    "FULFILLED": ("want", "past", "done"),
    "CONTESTED": ("want", "now", "refused"),
    "REFUSED_CLOSED": ("want", "past", "refused"),
    "UNWANTED": ("not_want", "now", "open"),
    "REVERSAL": ("not_want", "now", "done"),
}
STATE_OF = {v: k for k, v in STATES.items()}

INTENTS = {
    "action": ("activate_my_card", "change_pin", "cancel_transfer", "request_refund", "terminate_account",
               "edit_personal_details"),
    "problem": ("declined_card_payment", "transaction_charged_twice", "wrong_amount_of_cash_received"),
    "info": ("exchange_rate", "top_up_limits", "country_support"),
}
TYPE_OF = {name: kind for kind, names in INTENTS.items() for name in names}
ALLOWED = {
    "action": tuple(STATES),
    "problem": ("ACTIVE", "DEFERRED", "FULFILLED", "CONTESTED", "REFUSED_CLOSED"),
    "info": ("ACTIVE", "DEFERRED", "FULFILLED"),
}

UNCLEAR, OUTSIDE = "unclear", "OUTSIDE"


def state_of(label: str, polarity: str, time: str, completion: str) -> str:
    """State name, 'unclear' if any value is unclear, or 'OUTSIDE' for a combination we do not expect."""
    if UNCLEAR in (label, polarity, time, completion):
        return UNCLEAR
    state = STATE_OF.get((polarity, time, completion))
    return state if state and state in ALLOWED[TYPE_OF[label]] else OUTSIDE


# What the bank would do for each intent (docs/post_midterm/02_task_and_labels.md); used in prompts instead of the names.
ACTION = {
    "activate_my_card": "activate the new card",
    "change_pin": "change the card PIN",
    "cancel_transfer": "cancel a transfer that was already sent",
    "request_refund": "refund a purchase or payment",
    "terminate_account": "close the account",
    "edit_personal_details": "change the customer's name, address or other personal details",
    "declined_card_payment": "investigate or fix a declined card payment",
    "transaction_charged_twice": "investigate or fix a double charge",
    "wrong_amount_of_cash_received": "investigate or fix a cash machine paying out the wrong amount",
    "exchange_rate": "answer a question about the exchange rate the bank uses",
    "top_up_limits": "answer a question about how much or how often the account can be topped up",
    "country_support": "answer a question about which countries the bank or card supports",
}
# States that ask nothing of the bank. A message needs at least one matter outside CLOSED to have a reason to be sent.
CLOSED = ("FULFILLED", "REFUSED_CLOSED")
QUIET = ("UNWANTED", *CLOSED)
# One-state edits used for CF children and contrast pairs (undirected).
TRANSITIONS = [("ACTIVE", "DEFERRED"), ("ACTIVE", "UNWANTED"), ("ACTIVE", "CONTESTED"), ("UNWANTED", "REVERSAL"),
               ("CONTESTED", "REFUSED_CLOSED"), ("FULFILLED", "REFUSED_CLOSED"), ("ACTIVE", "FULFILLED"),
               ("FULFILLED", "REVERSAL")]
