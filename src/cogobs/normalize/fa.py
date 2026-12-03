import re
import unicodedata
from .common import BaseNormalizer, collapse_ws, strip_bidi


_AR2FA = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"})
_HARAKAT = re.compile(r"[\u064b-\u0652\u0670\u0640]")
_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ZWNJ = "\u200c"


class PersianNormalizer(BaseNormalizer):
    lang = "fa"

    def display(self, s: str) -> str:
        s = unicodedata.normalize("NFC", s)
        s = strip_bidi(s)
        s = _HARAKAT.sub("", s)
        s = s.translate(_AR2FA)
        return collapse_ws(s)

    def search(self, s: str) -> str:
        s = self.display(s)
        s = s.translate(_ALEF).translate(_DIGITS).replace(_ZWNJ, " ")
        return collapse_ws(s)
