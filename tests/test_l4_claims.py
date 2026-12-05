import pytest

from cogobs.l4.predict_templates import claim


@pytest.mark.parametrize(
    ("stage", "horizon", "docs", "lift", "expected"),
    [
        (
            "seeding",
            14,
            3,
            1.5,
            (
                "تا 14 روز، تعداد اسناد متمایز حامل این جفت بردار حداقل ۲ برابر "
                "مقدار امروز (3) می‌شود"
            ),
        ),
        (
            "consolidation",
            21,
            4,
            1.5,
            (
                "تا 21 روز، این جفت بردار در حداقل یک رسانهٔ سطح دوم "
                "بازنشر می‌شود و لیفت آن زیر 1.5 نمی‌افتد"
            ),
        ),
        (
            "stabilization",
            30,
            5,
            1.5,
            (
                "تا 30 روز، خروج از جفت بدون تغییر بیرونی رخ نمی‌دهد "
                "(لیفت بالای ۱٫۰ می‌ماند)"
            ),
        ),
    ],
)
def test_claim_formats_stage_template(stage, horizon, docs, lift, expected):
    assert claim(stage, horizon, docs, lift) == expected
