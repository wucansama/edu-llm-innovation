#!/usr/bin/env bash
# 一键启动后端 uvicorn（前台运行，关闭终端即停止）
# 默认不启动 Ollama（云端 DeepSeek 用不到）。需要本地模型时：
#   方式一: 把 .env 的 LLM_PROVIDER 改为 ollama 再 ./start.sh
#   方式二: START_OLLAMA=1 ./start.sh   （强制拉起 Ollama）
cd "$(dirname "$0")"
ROOT="$PWD"
VENV="$ROOT/.venv/bin"
PORT="${PORT:-8000}"
mkdir -p "$ROOT/logs"

echo "[1/3] Ollama ..."
need_ollama=0
grep -qE '^LLM_PROVIDER=ollama' "$ROOT/.env" 2>/dev/null && need_ollama=1
[ "${START_OLLAMA:-0}" = "1" ] && need_ollama=1
if [ "$need_ollama" = "1" ]; then
  if curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
    echo "      已在运行"
  else
    echo "      启动 Ollama (日志: logs/ollama.log, 保活30分钟)"
    nohup env OLLAMA_KEEP_ALIVE=30m ollama serve >"$ROOT/logs/ollama.log" 2>&1 &
    disown
    sleep 3
  fi
else
  echo "      跳过(默认用云端模型)"
fi

echo "[2/3] 检查后端 (端口 $PORT) ..."
HEALTH="http://127.0.0.1:$PORT/api/health"
health_out=$(curl -s -m 2 "$HEALTH" 2>/dev/null || true)
if [ -n "$health_out" ] && printf '%s' "$health_out" | grep -q '"provider"'; then
  echo "      后端已在运行，无需重复启动"
  exit 0
elif [ -n "$health_out" ]; then
  echo "      端口 $PORT 被其他服务占用：$health_out"
  echo "      请先关闭该服务，或换端口启动：PORT=8001 ./start.sh"
  exit 1
fi

echo "[3/3] 启动后端（前台运行，关闭终端即停止，Ctrl+C 退出）"
echo "----------------------------------------------"
echo "浏览器打开:  http://127.0.0.1:$PORT"
echo "后端日志:    logs/backend.log"
echo "停止后端:    Ctrl+C 或直接关闭终端"
echo "----------------------------------------------"
"$VENV/uvicorn" --app-dir backend app.main:app --host 127.0.0.1 --port "$PORT" \
  2>&1 | tee "$ROOT/logs/backend.log"
