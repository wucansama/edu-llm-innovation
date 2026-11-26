#!/usr/bin/env bash
# 停止后端 uvicorn（Ollama 保留，可继续被网页之外的其他程序使用）
cd "$(dirname "$0")"
ROOT="$PWD"
PORT="${PORT:-8000}"
PID=$(ss -ltnp 2>/dev/null | grep ":$PORT" | grep -oP 'pid=\K[0-9]+' | head -1)
if [ -n "$PID" ]; then
  CWD=$(readlink "/proc/$PID/cwd" 2>/dev/null)
  HEALTH=$(curl -s -m 2 "http://127.0.0.1:$PORT/api/health" 2>/dev/null || true)
  if [ "$CWD" != "$ROOT" ] && ! printf '%s' "$HEALTH" | grep -q '"provider"'; then
    echo "端口 $PORT 上的进程 (pid $PID, cwd $CWD) 不是本项目，未停止"
    echo "如需停止它：kill $PID"
    exit 1
  fi
  kill "$PID" && echo "已停止后端 (pid $PID, 端口 $PORT)"
else
  echo "端口 $PORT 无后端在跑"
fi
