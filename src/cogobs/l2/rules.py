"""Versioned lexical rules for the fourteen CPS-G families."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

RULES_VERSION = "3"
DISABLED_PATH = Path(__file__).parents[3] / "data" / "rules_disabled.json"

_RAW = [
    ("V1.1", r"(هر|كل)\s+\d+\s*(دقیقه|ساعت|دقيقة|ساعة)", 0.9),
    ("V1.1", r"\b(every|each)\s+\d+\s*(min|minute|hour)s?\b", 0.9),
    ("V1.1", r"(اعلان|إشعار|notification)", 0.5),
    ("V1.2", r"(\d+\s*(ویدئو|فيديو|video))", 0.8),
    ("V1.2", r"(هم\s*زمان|معا|same\s+time|at\s+once)", 0.4),
    ("V1.3", r"(هر ماه|كل شهر|every month|drifted)", 0.7),
    ("V1.4", r"(نویز|ضجيج|noise|hiss)", 0.7),
    ("V1.5", r"(240p|1080p|کیفیت|جودة|quality)", 0.5),
    ("V2.1", r"(همزمان، همه فوری|كلها عاجلة|all urgent)", 0.8),
    ("V2.2", r"(احتمالا|ربما|possibly|گویا)", 0.7),
    ("V2.3", r"(100٪ مطمئن|متأكداً 100٪|100% certain)", 0.8),
    ("V2.4", r"(تا فردا|قبل الغد|by tomorrow)", 0.8),
    ("V2.5", r"(هم گوش کن|استمع واكتب|listen and type)", 0.7),
    ("V3.1", r"(هر سه روز|كل ثلاثة أيام|every three days)", 0.8),
    ("V3.2", r"(سه‌گانه|ثلاثية|triplet)", 0.7),
    ("V3.3", r"(اول نتیجه|النتيجة قبل|verdict before)", 0.7),
    ("V3.4", r"(خبر تازه روی|فوق خبر الأمس|over yesterday)", 0.7),
    ("V3.5", r"(داستان کامل|القصة كاملة|whole story)", 0.6),
    ("V3.6", r"(هرگز نزد|لم يقل ذلك|never said that)", 0.7),
    ("V4.1", r"(قبلا|سابقا|used to be)", 0.8),
    ("V4.1", r"\b\d+\s*(٪|%)\s*(بود|سابقا|before)", 0.6),
    ("V4.2", r"(دیروز|أمس|yesterday)", 0.5),
    ("V4.3", r"(می دانستیم|كنا نعرفه|we knew)", 0.8),
    ("V4.4", r"(فقط موفق|الناجحين فقط|only the winners)", 0.8),
    ("V4.5", r"(اقتصاددان|اقتصادي|economist)", 0.7),
    ("V4.6", r"(از دست می دهی|تخسر|lose it)", 0.8),
    ("V4.6", r"(اگر امروز|إن لم|miss it)", 0.5),
    ("V5.1", r"(قربانی|الضحية|victim)", 0.9),
    ("V5.2", r"(ظلم|injustice)", 0.9),
    ("V5.3", r"(در خطر|في خطر|at risk|existence)", 0.8),
    ("V5.4", r"(نجات|الخلاص|deliverance|salvation)", 0.8),
    ("V5.5", r"(مثل بچه|كالأطفال|like children|تحقیر)", 0.7),
    ("V5.6", r"(یادش به خیر|أيام زمان|those were the years|nostalg)", 0.8),
    ("V6.1", r"(ما در برابر|نحن مقابل|us versus them|ما و آنها)", 0.85),
    ("V6.2", r"(فقط ما اصل|نحن فقط الأصل|only we are authentic)", 0.8),
    ("V6.3", r"(دیگر از ما نیست|لم يعودوا منا|not us anymore)", 0.85),
    ("V6.4", r"(نخبگان فروختند|النخبة باعت|elite sold out)", 0.9),
    ("V6.5", r"(تنهاست|وحيد كعادته|stands alone|تقدیس)", 0.7),
    ("V7.1", r"(استاد دانشگاه می‌گوید|أستاذ جامعي يقول|a professor says)", 0.85),
    ("V7.2", r"(منابع موثق|مصادر موثوقة|reliable sources|منابع آگاه)", 0.9),
    ("V7.3", r"(آمار نشان|إحصاء يبيّن|stats show)", 0.8),
    ("V7.4", r"(دست‌نشانده|مأجورة|outlet is bought)", 0.85),
    ("V7.5", r"(وزارت تأیید|الوزارة أقرّت|ministry approved)", 0.8),
    ("V8.1", r"(همه می‌گویند|الكل يقول|everyone says)", 0.9),
    ("V8.2", r"(حالا همه این‌طور|الجميع يفعل ذلك|everyone does it now)", 0.85),
    ("V8.3", r"(کسی مخالفت نکرد|لم يعترض أحد|nobody objected)", 0.85),
    ("V8.4", r"(چه کسی هنوز|من لم ير|who hasn't seen)", 0.75),
    ("V8.5", r"(همه ساعت|الجميع التاسعة|everyone at nine)", 0.7),
    ("V9.1", r"(سودش از زیانش|الربح أكبر من الخسارة|upside beats)", 0.85),
    ("V9.2", r"(نه جنگ، بلکه|ليس حرباً بل|not a war, but)", 0.85),
    ("V9.3", r"(تصمیم گرفته شد|تقرّر|it was decided)", 0.8),
    ("V9.4", r"(\d+ بار|\d+ مرة|\d+ times)", 0.7),
    ("V9.5", r"(این یک ویروس|هذا فيروس|this is a virus)", 0.85),
    ("V9.6", r"(نه شرقی|لا شرق ولا غرب|neither east nor west)", 0.9),
    ("V10.1", r"(نسخهٔ جدید|نسخة جديدة|new version, same)", 0.8),
    ("V10.2", r"(نخرید|لا تشتروا|don't buy)", 0.85),
    ("V10.3", r"(دیروز زلزله|أمس زلزال|quake yesterday)", 0.7),
    ("V10.4", r"(حساب جدید|حساب جديد|new account, same)", 0.85),
    ("V10.5", r"(متن را از تصویر|انزع النص|strip the text)", 0.8),
    ("V10.6", r"(بعداً چه می‌گویند|ما سيقولونه|what they'll say)", 0.75),
    ("V11.1", r"(شش ماه قبل|قبل ستة أشهر|six months early)", 0.8),
    ("V11.2", r"(\d+ ساعت|\d+ ساعة|\d+ hours)", 0.6),
    ("V11.3", r"(به‌زودی|قريباً|stay tuned)", 0.7),
    ("V11.4", r"(همان روز|يوم الجلسة|same day as the session)", 0.75),
    ("V11.5", r"(هر سال همین|كل عام في هذا الوقت|same time every year)", 0.8),
    ("V12.1", r"(20٪ تخفیف|خصم 20٪|20% off)", 0.85),
    ("V12.2", r"(تا اینجا آمدی|وصلت إلى هنا|come this far)", 0.85),
    ("V12.3", r"(فقط امروز|اليوم فقط|today only)", 0.8),
    ("V12.4", r"(اسکرول نکن|لا تمرّ|don't scroll)", 0.75),
    ("V12.5", r"(لغو اشتراک|إلغاء الاشتراك|cancelling is hard)", 0.85),
    ("V13.1", r"(\d+ حساب|\d+ حساباً|\d+ accounts)", 0.8),
    ("V13.2", r"(هر 11 دقیقه|كل 11 دقيقة|every 11 minutes)", 0.85),
    ("V13.3", r"(تلگرام.*توییتر|تلغرام.*تويتر|telegram.*(x|twitter))", 0.8),
    ("V13.4", r"(\d+ لایک|\d+ إعجاب|\d+ likes)", 0.75),
    ("V13.5", r"(فالو دارند|يتابعون بعضهم|follow each other)", 0.7),
    ("V14.1", r"(دادهٔ ما آموزش|على بياناتنا|trained on our data)", 0.8),
    ("V14.2", r"(متن روان|نص سلس|flawless fluent)", 0.75),
    ("V14.3", r"(حافظهٔ دستیار|ذاكرة المساعد|assistant's memory)", 0.85),
    ("V14.4", r"(با اطمینان کامل|ثقة تامة|confident and wrong)", 0.8),
    ("V14.5", r"(1000 نسخه|1000 نسخة|1000 distinct)", 0.8),
    ("V14.6", r"(همه یک چیز می‌گویند|النماذج تقول الشيء نفسه|models all agree)", 0.8),
]

_LOOSE = re.compile(r"[\u064b-\u0652\u0640\u200c]")


def _compile(pattern: str) -> re.Pattern[str]:
    return re.compile(_LOOSE.sub(" ", pattern), re.IGNORECASE)


def _disabled() -> set[str]:
    if not DISABLED_PATH.exists():
        return set()
    value = json.loads(DISABLED_PATH.read_text(encoding="utf-8"))
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"Disabled rules must be a JSON string list: {DISABLED_PATH}")
    return set(value)


_DISABLED = _disabled()
_VECTOR_IDS = sorted({vector for vector, _, _ in _RAW})
ALL_RULES = {
    vector: [(_compile(pattern), weight) for current, pattern, weight in _RAW if current == vector]
    for vector in _VECTOR_IDS
}
RULES = {
    vector: [
        (_compile(pattern), weight)
        for current, pattern, weight in _RAW
        if current == vector and f"{vector}|{pattern}" not in _DISABLED
    ]
    for vector in _VECTOR_IDS
}
RULES = {vector: patterns for vector, patterns in RULES.items() if patterns}


@dataclass(frozen=True)
class Hit:
    vector: str
    weight: float


def apply(text: str) -> list[Hit]:
    if not isinstance(text, str):
        raise TypeError("Rule input must be a string")
    hits = [
        Hit(vector, weight)
        for vector, patterns in RULES.items()
        for pattern, weight in patterns
        if pattern.search(text)
    ]
    return sorted(hits, key=lambda hit: (-hit.weight, hit.vector))


def family_hit_count(hits: list[Hit], family: str) -> int:
    return sum(hit.vector.startswith(family + ".") for hit in hits)
