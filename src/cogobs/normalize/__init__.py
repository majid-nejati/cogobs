from .common import NORMALIZER_VERSION
from .fa import PersianNormalizer
from .ar import ArabicNormalizer
from .en import EnglishNormalizer


__all__ = [
    "NORMALIZER_VERSION",
    "PersianNormalizer",
    "ArabicNormalizer",
    "EnglishNormalizer",
    "get",
    "search",
    "display",
]

_REGISTRY = {c.lang: c() for c in
             (PersianNormalizer, ArabicNormalizer, EnglishNormalizer)}


def get(lang: str):
    try:
        return _REGISTRY[lang]
    except KeyError:
        raise ValueError(f"زبان پشتیبانی نمی‌شود: {lang}") from None


def search(lang: str, s: str) -> str:
    return get(lang).search(s)


def display(lang: str, s: str) -> str:
    return get(lang).display(s)
