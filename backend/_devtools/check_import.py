import os
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/erp_fresh.db")
import traceback

try:
    import app.main  # noqa
    print("IMPORT OK")
except Exception:
    traceback.print_exc()
