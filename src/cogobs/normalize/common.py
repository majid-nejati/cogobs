import re


NORMALIZER_VERSION = "1"

_BIDI = dict.fromkeys(
    map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
             "\u2066\u2067\u2068\u2069\u00ad"), None)
_WS = re.compile(r"[ \t\r\n\u00a0]+")


def strip_bidi(s: str) -> str:
    return s.translate(_BIDI)


def collapse_ws(s: str) -> str:
    return _WS.sub(" ", s).strip()


class BaseNormalizer:
    lang = ""

    def display(self, _s: str) -> str:
        if not isinstance(_s, str):
            raise TypeError("display input must be a string")
        raise NotImplementedError

    def search(self, _s: str) -> str:
        if not isinstance(_s, str):
            raise TypeError("search input must be a string")
        raise NotImplementedError
