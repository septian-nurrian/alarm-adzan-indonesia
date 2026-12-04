"""
Menyiapkan direktori Cloudflare Build Output Specification (.cloudflare/output/v0)
untuk Worker statis 'red-wood-de03' dari folder web_app/ agar siap dideploy dengan `cf deploy --prebuilt`.
"""

from __future__ import annotations

import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
WEB_APP_DIR = ROOT / "web_app"
OUT_V0 = ROOT / ".cloudflare" / "output" / "v0"
WORKER_DIR = OUT_V0 / "workers" / "default"
ASSETS_DIR = WORKER_DIR / "assets"

ACCOUNT_ID = "7392a5094059a385557b4fb7e3136c39"
WORKER_NAME = "red-wood-de03"
COMPAT_DATE = "2026-12-04"


def main() -> None:
    if not WEB_APP_DIR.exists():
        raise SystemExit(f"Folder web_app tidak ditemukan: {WEB_APP_DIR}")

    if OUT_V0.exists():
        shutil.rmtree(OUT_V0)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Salin seluruh file web_app/ ke assets/ (kecuali folder editor seperti .idea)
    file_count = 0
    for item in WEB_APP_DIR.rglob("*"):
        rel = item.relative_to(WEB_APP_DIR)
        if any(part.startswith(".") for part in rel.parts):
            continue
        dest = ASSETS_DIR / rel
        if item.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest)
            file_count += 1

    # 2. Tulis root config.json (.cloudflare/output/v0/config.json)
    root_cfg = {
        "accountId": ACCOUNT_ID,
        "buildContext": {
            "isPreview": False,
        },
    }
    (OUT_V0 / "config.json").write_text(json.dumps(root_cfg, indent=2), encoding="utf-8")

    # 3. Tulis worker.config.json (mode assets-only tanpa bundle/)
    worker_cfg = {
        "name": WORKER_NAME,
        "compatibilityDate": COMPAT_DATE,
        "workersDev": True,
        "assets": {
            "htmlHandling": "auto-trailing-slash",
            "notFoundHandling": "single-page-application",
        },
        "observability": {
            "enabled": True,
            "traces": {
                "enabled": True,
            },
        },
    }
    (WORKER_DIR / "worker.config.json").write_text(json.dumps(worker_cfg, indent=2), encoding="utf-8")

    print(f"[OK] Siap deploy ke Worker '{WORKER_NAME}' ({file_count} file aset dari web_app/)")


if __name__ == "__main__":
    main()
