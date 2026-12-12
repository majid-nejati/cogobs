"""آماده‌بودن pgvector. بدون DSN، فقط دستور چاپ می‌شود."""
from __future__ import annotations

import os
import sys

from cogobs.config import load as load_cfg
from cogobs.l2.index import PgVectorIndex

dsn = os.environ.get("DATABASE_URL")
if not dsn:
    sys.exit("DATABASE_URL تنظیم نیست")
cfg = load_cfg("config/dev.yaml")
try:
    idx = PgVectorIndex(dsn, cfg["backend"]["embed_dim"], truncate=False)
except Exception as e:  # noqa: BLE001
    sys.exit(f"اتصال/مهاجرت ناموفق: {e}")
print(f"اتصال برقرار | dim={idx.dim} | ردیف={idx.count()}")
