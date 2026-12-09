"""Arabic text normalisation for report triage (design section 3)."""

import re

_ALEF_FORMS = {"\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627", "\u0671": "\u0627"}

_DIACRITICS_RE = re.compile("[\u064b-\u065f\u0670\u0640]")
_SPACES_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Fold alef/taa/yaa variants, strip tatweel and diacritics, lowercase, collapse spaces."""
    out = []
    for ch in text:
        if ch in _ALEF_FORMS:
            out.append(_ALEF_FORMS[ch])
        elif ch == "\u0629":
            out.append("\u0647")
        elif ch == "\u0649":
            out.append("\u064a")
        else:
            out.append(ch)
    folded = "".join(out)
    folded = _DIACRITICS_RE.sub("", folded)
    folded = folded.lower()
    return _SPACES_RE.sub(" ", folded).strip()
