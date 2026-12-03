import re
import unicodedata
from .common import BaseNormalizer, collapse_ws, strip_bidi


_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
_DASHES = re.compile(r"[\u2010-\u2015\u2212]")


class EnglishNormalizer(BaseNormalizer):
    lang = "en"

    def display(self, s: str) -> str:
        s = unicodedata.normalize("NFKC", s)
        s = strip_bidi(s)
        s = s.translate(_QUOTES)
        s = _DASHES.sub("-", s)
        return collapse_ws(s)

    def search(self, s: str) -> str:
        return self.display(s).lower()
