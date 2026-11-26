import os
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"

KEY_PLACEHOLDERS = ("", "sk-xxxx")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(PROJECT_ROOT / ".env")
_load_dotenv(BACKEND_DIR / ".env")

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b").strip()
PORT = int(os.environ.get("PORT", "8000"))

DATA_DIR = Path(__file__).resolve().parent / "data"
SEED_DIR = DATA_DIR / "seed"
SCORES_FILE = DATA_DIR / "assess_soft1.json"
KNOWLEDGE_BASE_FILE = DATA_DIR / "knowledge_base.md"

# 演示模式：登录页展示演示账号与一键填入；正式部署可设为 0 关闭
DEMO_MODE = os.environ.get("DEMO_MODE", "1").strip().lower() not in ("0", "false", "no", "off")

# auto: 云端优先, 失败自动切本地 Ollama, 再不行回退 Mock
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "auto").strip().lower()
if LLM_PROVIDER not in ("auto", "deepseek", "ollama", "mock"):
    LLM_PROVIDER = "auto"


def deepseek_key_ok() -> bool:
    return bool(DEEPSEEK_API_KEY) and not DEEPSEEK_API_KEY.lower().startswith("sk-xxx")


def ollama_up() -> bool:
    try:
        parts = urlsplit(OLLAMA_BASE_URL)
        host = parts.hostname or "127.0.0.1"
        port = parts.port or (443 if parts.scheme == "https" else 80)
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except (OSError, ValueError):
        return False


def try_start_ollama(wait_seconds: int = 12) -> bool:
    if ollama_up():
        return True
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        log = open(LOG_DIR / "ollama.log", "ab")
        try:
            subprocess.Popen(
                ["ollama", "serve"],
                stdout=log,
                stderr=log,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
                env={**os.environ, "OLLAMA_KEEP_ALIVE": "30m"},
            )
        finally:
            log.close()
    except Exception:
        return False
    for _ in range(wait_seconds * 2):
        time.sleep(0.5)
        if ollama_up():
            return True
    return False
