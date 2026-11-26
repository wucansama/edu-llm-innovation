import json
import logging
import re
import threading
import time

import requests

from .. import config

log = logging.getLogger(__name__)

_ROLE_USER = "user"
# (连接超时, 读取超时) —— 连接必须尽快失败，否则断网演示会长时间卡住
_CALL_TIMEOUT = (5, 180)
_OLLAMA_TIMEOUT = (3, 600)
_OLLAMA_RETRY_SECONDS = 60


class LLMClient:
    def __init__(self) -> None:
        self._ollama_lock = threading.Lock()
        self._ollama_fail_ts = 0.0

    @property
    def provider(self) -> str:
        return config.LLM_PROVIDER

    @property
    def model_label(self) -> str:
        raw = config.LLM_PROVIDER
        if raw == "mock":
            return "Mock(离线示例)"
        if raw == "ollama":
            return f"Ollama/{config.OLLAMA_MODEL}(本地)"
        if config.deepseek_key_ok():
            return f"{config.DEEPSEEK_MODEL}(云端·失败自动切本地)"
        return f"Ollama/{config.OLLAMA_MODEL}(本地)"

    def _order(self) -> list[str]:
        raw = config.LLM_PROVIDER
        if raw == "mock":
            return ["mock"]
        if raw == "ollama":
            return ["ollama", "mock"]
        if raw == "deepseek":
            return ["deepseek", "ollama", "mock"]
        order = []
        if config.deepseek_key_ok():
            order.append("deepseek")
        order.append("ollama")
        order.append("mock")
        return order

    def _ensure_ollama(self) -> bool:
        """只探测一次；拉起失败后在 60 秒内不再反复等待，避免每个请求都卡 12 秒。"""
        if config.ollama_up():
            return True
        if time.time() - self._ollama_fail_ts < _OLLAMA_RETRY_SECONDS:
            return False
        with self._ollama_lock:
            if config.ollama_up():
                return True
            if time.time() - self._ollama_fail_ts < _OLLAMA_RETRY_SECONDS:
                return False
            ok = config.try_start_ollama()
            if not ok:
                self._ollama_fail_ts = time.time()
            return ok

    def _payload(self, provider: str, system: str, user: str, temperature: float, max_tokens: int, stream: bool) -> dict:
        return {
            "model": config.OLLAMA_MODEL if provider == "ollama" else config.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": _ROLE_USER, "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

    def _url_headers(self, provider: str):
        if provider == "ollama":
            return f"{config.OLLAMA_BASE_URL}/chat/completions", {"Content-Type": "application/json"}
        return (
            f"{config.DEEPSEEK_BASE_URL}/chat/completions",
            {"Authorization": f"Bearer {config.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
        )

    def chat(self, system: str, user: str, temperature: float = 0.7, max_tokens: int = 8000) -> str:
        errors: list[str] = []
        for provider in self._order():
            if provider == "mock":
                break
            if provider == "ollama" and not self._ensure_ollama():
                errors.append("ollama: 本地服务无法启动")
                continue
            try:
                url, headers = self._url_headers(provider)
                resp = requests.post(
                    url,
                    headers=headers,
                    json=self._payload(provider, system, user, temperature, max_tokens, False),
                    timeout=_OLLAMA_TIMEOUT if provider == "ollama" else _CALL_TIMEOUT,
                )
                resp.raise_for_status()
                # 显式按 UTF-8 解析，避免 requests 依据 Content-Type 猜测成 ISO-8859-1
                payload = json.loads(resp.content.decode("utf-8", errors="replace"))
                content = payload["choices"][0]["message"].get("content") or ""
                return content.strip()
            except Exception as e:
                errors.append(f"{provider}: {e.__class__.__name__}")
                log.warning("%s 调用失败: %s", provider, e)
        return self._mock_reply(system + "\n" + user, errors)

    @staticmethod
    def _sse_payloads(resp):
        """按字节读取 SSE/NDJSON，再显式用 UTF-8 解码。

        requests 对 `text/event-stream` 在没有 charset 时会猜成 ISO-8859-1，
        直接 iter_lines(decode_unicode=True) 会把中文解成乱码 —— 本地 Ollama
        最容易踩到这个坑。这里统一走 bytes -> UTF-8。
        """
        for raw in resp.iter_lines(decode_unicode=False):
            if not raw:
                continue
            if isinstance(raw, (bytes, bytearray)):
                line = raw.decode("utf-8", errors="replace").strip()
            else:
                line = str(raw).strip()
            if not line:
                continue
            if line.startswith("data:"):
                data = line[5:].strip()
            elif line.startswith("{") or line.startswith("["):
                # 兼容部分服务端直接返回 NDJSON 的情况
                data = line
            else:
                continue
            if data:
                yield data

    def chat_stream(self, system: str, user: str, temperature: float = 0.7, max_tokens: int = 8000):
        errors: list[str] = []
        for provider in self._order():
            if provider == "mock":
                break
            if provider == "ollama" and not self._ensure_ollama():
                errors.append("ollama: 本地服务无法启动")
                continue
            produced = False
            try:
                url, headers = self._url_headers(provider)
                resp = requests.post(
                    url,
                    headers=headers,
                    json=self._payload(provider, system, user, temperature, max_tokens, True),
                    stream=True,
                    timeout=_OLLAMA_TIMEOUT if provider == "ollama" else _CALL_TIMEOUT,
                )
                if resp.status_code != 200:
                    detail = resp.content.decode("utf-8", errors="replace")[:200]
                    resp.close()
                    raise RuntimeError(f"{resp.status_code} {detail}")
                try:
                    for data in self._sse_payloads(resp):
                        if data == "[DONE]":
                            break
                        try:
                            obj = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        choices = obj.get("choices") or []
                        if choices:
                            first = choices[0] or {}
                            delta = (first.get("delta") or {}).get("content") or (first.get("message") or {}).get("content") or ""
                        else:
                            # 兼容 Ollama 原生 /api/chat、/api/generate 的返回结构
                            delta = obj.get("response") or (obj.get("message") or {}).get("content") or ""
                        if delta:
                            produced = True
                            yield delta
                finally:
                    resp.close()
                return
            except Exception as e:
                errors.append(f"{provider}: {e.__class__.__name__}")
                log.warning("%s 流式调用失败: %s", provider, e)
                if produced:
                    yield f"\n\n【提示：{provider} 连接中断，可重试或改用其他模型】"
                    return
        if errors:
            yield f"【模型不可用，已回退离线示例 · {'; '.join(errors)}】\n\n"
        yield self._mock_reply(system + "\n" + user, errors)

    def _mock_reply(self, text: str, errors: list[str] | None = None) -> str:
        """离线示例：按智能体类型返回对应结构，避免断网演示时“答非所问”。"""
        text = text or ""
        if "批改" in text or "评分" in text or "作文" in text:
            return (
                "【Mock】整体评价：中心较明确，语言通顺，但细节描写偏少、结尾升华不足。\n\n"
                "1. 结构（占20%）：8/20 —— 开头结尾有呼应意识，但过渡略生硬。\n"
                "2. 内容与立意（占40%）：30/40 —— 事例典型，立意可再深挖一层。\n"
                "3. 语言表达（占30%）：23/30 —— 个别长句可拆分，多用感官细节。\n"
                "4. 卷面与规范（占10%）：8/10。\n\n"
                "修改示例：把「他很努力」改为「他合上笔帽时，指节上的墨水还没干」。"
            )
        if "出题" in text or "命题" in text or "测验题" in text or "试题" in text:
            return (
                "【Mock】一、选择题（每题 2 分）\n"
                "1. 下列哪一项最符合本知识点的实践要求？\n"
                "   A. 仅记忆概念  B. 能按规范完成操作  C. 跳过检查  D. 只写结论\n"
                "   参考答案：B　考查点：规范操作　难度：★☆☆\n\n"
                "二、简答题（每题 10 分）\n"
                "2. 请结合一个实训场景，说明该知识点的完整操作步骤与常见错误。\n"
                "   参考答案：按“准备—实施—检查—记录”四步作答，并指出至少两个常见错误。\n"
                "   考查点：流程化表达与质量意识　难度：★★☆\n\n"
                "知识点覆盖：概念理解、规范操作、问题排查。"
            )
        if "通知" in text or "公告" in text:
            return (
                "【Mock】关于【待补充】的通知\n\n"
                "各位同学：\n"
                "为做好【待补充】工作，现将有关事项通知如下：\n"
                "一、时间安排：【待补充】\n"
                "二、具体要求：1. 按时完成课前准备；2. 实训期间遵守安全规范；3. 课后提交任务记录。\n"
                "三、注意事项：如有特殊情况，请提前向班长或任课教师说明。\n\n"
                "请同学们相互转告，按时参加。\n\n"
                "【待补充】学院　【待补充】老师\n"
                "【待补充】年【待补充】月【待补充】日"
            )
        if "学习计划" in text or "两周" in text or "学习规划" in text:
            return (
                "【Mock】现状速览：你的优势在基础概念，短板集中在实操与问题分析。\n\n"
                "第 1 周：\n"
                "· Day1-2 补齐薄弱知识点，整理一页错题清单（40 分钟/天，检验：能复述概念）\n"
                "· Day3-4 完成 2 个基础实训任务（60 分钟/天，检验：步骤完整、无安全违规）\n"
                "· Day5 复盘错题并重做（40 分钟，检验：正确率 ≥ 80%）\n\n"
                "第 2 周：\n"
                "· Day1-3 做 1 个综合微项目（90 分钟/天，检验：能独立排查 1 个故障）\n"
                "· Day4 与同学互评（30 分钟，检验：能说出对方 2 个改进点）\n"
                "· Day5 周测与总结（60 分钟，检验：得分率提升 5 个百分点）\n\n"
                "周目标：基础题正确率达到 85%；完成 3 次完整实训记录。"
            )
        if "技能提升" in text or "微项目" in text or "提升路径" in text:
            return (
                "【Mock】能力短板速览：问题分析、工具应用相对薄弱，基础理论较稳。\n\n"
                "微项目 1（问题分析）：从一次真实故障记录出发，画出排查流程图。\n"
                "· 目标：能定位至少 3 类常见问题\n· 所需技能：流程表达、日志阅读\n· 验收：流程图 + 排查记录各 1 份\n\n"
                "微项目 2（工具应用）：用课程工具完成一个小作品并写 200 字说明。\n"
                "· 目标：熟悉工具链的基本操作\n· 验收：可运行作品 + 操作截图\n\n"
                "本周任务：完成微项目 1 的流程图；下周：完成微项目 2 并互评。"
            )
        if "预警" in text or "干预" in text or "风险" in text:
            return (
                "【Mock】预警总览：本班需关注的学生主要集中在总分偏低与能力短板两类。\n\n"
                "分级干预建议：\n"
                "· 高风险：一对一谈话，明确 2 周补练清单，安排结对帮扶。\n"
                "· 中风险：课堂提问 + 课后小测，重点关注实操规范。\n"
                "· 共性短板：在下次教研中增加该能力的示范与分层练习。\n\n"
                "建议本周内完成一次谈话记录，并在两周后复测。"
            )
        if "教研助手" in text:
            return (
                "【Mock】可以按“目标—活动—评价”三步设计：\n"
                "1. 目标：写清学生完成后能做什么（可观察、可检验）。\n"
                "2. 活动：用一个真实任务串起知识点，安排 1 次小组协作与 1 次展示。\n"
                "3. 评价：用 rubric 分维度打分，并保留学生自评与互评记录。\n\n"
                "如果需要，我可以继续把它展开成 2 课时的详细教案。"
            )
        if "教案" in text or "备课" in text or "教学设计" in text:
            return (
                "【Mock】《函数的单调性》教学设计（1课时）\n\n"
                "一、教学目标：理解单调性概念，能用定义证明简单函数单调性，体会数形结合。\n"
                "二、教学重难点：重点-单调性概念及判断；难点-定义法证明。\n"
                "三、教学过程：\n"
                "1. 导入：展示气温随时间变化折线图，提问「何时上升何时下降」。\n"
                "2. 新知：引导学生用自变量增量刻画升降趋势，归纳单调性定义。\n"
                "3. 探究：小组用图像与定义辨析常见错误（如忽略区间、以点代面）。\n"
                "4. 巩固：分层练习：A 图像判断 / B 定义证明 / C 含参讨论。\n"
                "5. 小结与作业：绘制思维导图并完成分层作业。"
            )
        if "学情" in text or "单调性" in text or "奇偶" in text or "薄弱" in text or "掌握" in text:
            return (
                "【Mock】学情总览：班级整体中等偏上；失分集中在「指对数函数图像与性质」「函数奇偶性」。\n\n"
                "分层建议：基础层补对数函数图像；进阶层练奇偶性判定与指对图像变换；拔高层做指对综合与增长模型。"
            )
        return (
            "【Mock】引导式教学示例：我不直接给答案，先用问题帮你找到思路。\n"
            "先问：你觉得这道题和你刚做错的那道，共同点是什么？"
        )


llm = LLMClient()


def extract_code_blocks(text: str) -> list[str]:
    return re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)


def parse_json(text: str):
    for block in extract_code_blocks(text):
        try:
            return json.loads(block)
        except json.JSONDecodeError:
            continue
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None
