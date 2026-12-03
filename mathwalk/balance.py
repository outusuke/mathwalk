"""'Do the same to both sides': the sentence and its exact check both come from the same op and k."""
from __future__ import annotations

from . import verify as V
from .models import fmt

_TEXT = {"+": "Add {k} to both sides", "-": "Subtract {k} from both sides",
         "*": "Multiply both sides by {k}", "/": "Divide both sides by {k}"}


def balance(before, after, op, k):
    """(sentence without a final full stop, True if after is before with op k applied to both sides)."""
    return _TEXT[op].format(k=fmt(k)), V.balanced(before, after, op, k)
