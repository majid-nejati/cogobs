import re
import unicodedata
from .common import BaseNormalizer, collapse_ws, strip_bidi


_HARAKAT = re.compile(r"[\u064b-\u0652\u0670\u0640\u06d6-\u06ed]")
_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_SEARCH_ONLY = str.maketrans({"ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


class ArabicNormalizer(BaseNormalizer):
    lang = "ar"

    def display(self, s: str) -> str:
        s = unicodedata.normalize("NFC", s)
        s = strip_bidi(s)
        s = _HARAKAT.sub("", s)
        return collapse_ws(s)

    def search(self, s: str) -> str:
        s = self.display(s)
        s = s.translate(_ALEF).translate(_SEARCH_ONLY).translate(_DIGITS)
        return collapse_ws(s)
