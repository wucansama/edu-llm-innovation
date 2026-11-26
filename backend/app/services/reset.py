"""演示数据重置：从 data/seed 恢复测评文件，并清空运行时数据。

这样答辩前点一次按钮就能回到干净状态，而不需要手工删文件。
"""
from __future__ import annotations

import shutil

from fastapi import HTTPException

from .. import config


def reset_demo_data() -> dict:
    if not config.SEED_DIR.exists():
        raise HTTPException(status_code=500, detail="缺少 data/seed 初始数据目录")
    restored = 0
    for p in config.DATA_DIR.glob("assess_*.json"):
        p.unlink(missing_ok=True)
    for p in sorted(config.SEED_DIR.iterdir()):
        if p.is_file():
            shutil.copy2(p, config.DATA_DIR / p.name)
            restored += 1
    (config.DATA_DIR / "runtime.json").unlink(missing_ok=True)
    return {"ok": True, "restored": restored}
