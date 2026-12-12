"""تولید اسناد آلی بدون عملیات. برای سنجش نرخ مثبت کاذب. نسخه: 1"""
from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone

KINDS = ("procedural", "offtopic", "boilerplate", "single_line")

TEMPLATES = {
    "fa": {
        "procedural": [
            "جلسهٔ کمیسیون ساعت {h} در سالن اصلی برگزار شد.",
            "صورت‌جلسهٔ شمارهٔ {n} تنظیم و برای امضا ارسال شد.",
            "مهلت ارسال مدارک تا پایان {h} تمدید شد.",
        ],
        "offtopic": [
            "بارش پراکنده در ارتفاعات پیش‌بینی می‌شود.",
            "تیم میزبان در وقت اضافه بازی را برد.",
            "شاخص کل بازار با رشد محدود بسته شد.",
        ],
        "boilerplate": [
            "کلیهٔ حقوق محفوظ است.",
            "بازنشر با ذکر منبع مجاز است.",
            "این مطلب نظر نویسنده است.",
        ],
        "single_line": [
            "ساعت {h} به‌روزرسانی شد.",
            "فایل پیوست در دسترس است.",
            "نسخهٔ اصلاح‌شده منتشر شد.",
        ],
    },
    "ar": {
        "procedural": [
            "انعقد اجتماع اللجنة الساعة {h} في القاعة الرئيسية.",
            "أُعدّ المحضر رقم {n} وأُرسل للتوقيع.",
            "مُدّد موعد إرسال المستندات حتى نهاية {h}.",
        ],
        "offtopic": [
            "يُتوقع أمطار متفرقة على المرتفعات.",
            "فاز الفريق المضيف في الوقت الإضافي.",
            "أغلق المؤشر العام على ارتفاع محدود.",
        ],
        "boilerplate": [
            "جميع الحقوق محفوظة.",
            "يُسمح بالنشر مع ذكر المصدر.",
            "هذا المقال يعبّر عن رأي كاتبه.",
        ],
        "single_line": [
            "حُدّث الساعة {h}.",
            "الملف المرفق متاح.",
            "نُشرت النسخة المعدّلة.",
        ],
    },
    "en": {
        "procedural": [
            "The committee met at {h} in the main hall.",
            "Minutes No. {n} were drafted and sent for signature.",
            "The document deadline was extended to the end of {h}.",
        ],
        "offtopic": [
            "Scattered showers are forecast over the highlands.",
            "The home side won in extra time.",
            "The main index closed with a modest gain.",
        ],
        "boilerplate": [
            "All rights reserved.",
            "Republishing is permitted with attribution.",
            "This piece reflects the author's view.",
        ],
        "single_line": [
            "Updated at {h}.",
            "The attachment is available.",
            "The revised version has been published.",
        ],
    },
}
ACCOUNTS = {
    "fa": ["rss:example.ir", "x:@plain1"],
    "ar": ["rss:example.ar", "x:@plain2"],
    "en": ["rss:example.com", "x:@plain3"],
}


def generate(n_per_lang: int, seed: int = 20260203) -> list[dict]:
    rng = random.Random(seed)
    t0 = datetime(2026, 1, 5, tzinfo=timezone.utc)
    rows, i = [], 0
    for lang in ("fa", "ar", "en"):
        for _ in range(n_per_lang):
            i += 1
            kind = rng.choice(KINDS)
            body = rng.choice(TEMPLATES[lang][kind]).format(
                h=f"{rng.randint(7, 18)}:00", n=rng.randint(100, 999)
            )
            ts = t0 + timedelta(hours=rng.uniform(0, 700))
            rows.append(
                {
                    "id": f"neg_{i:05d}",
                    "lang": lang,
                    "source": rng.choice(ACCOUNTS[lang]),
                    "published_at": ts.isoformat().replace("+00:00", "Z"),
                    "body": body,
                    "vectors": [],
                    "negative_kind": kind,
                    "synthetic": True,
                    "snapshot_uri": f"s3://snap/{lang}/neg_{i:05d}.html",
                    "snapshot_hash": hashlib.sha256(body.encode()).hexdigest()[:16],
                }
            )
    rows.sort(key=lambda r: r["published_at"])
    return rows
