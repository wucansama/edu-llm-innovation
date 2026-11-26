"""轻量知识库检索（RAG 简化实现）。

用「章节标题 + 关键词」在课标 Markdown 上检索，返回与章节相关的最相关片段。
正式产品可把底层换成 RAGFlow/FastGPT 的向量检索（见 orchestration/ 文档），
对上层接口（KnowledgeBase.retrieve）完全透明。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .. import config


@dataclass
class Chunk:
    title: str
    body: str

    @property
    def text(self) -> str:
        return f"### {self.title}\n{self.body}"


class KnowledgeBase:
    def __init__(self, path=None) -> None:
        self.path = path or config.KNOWLEDGE_BASE_FILE
        self.chunks: list[Chunk] = self._parse()

    def _parse(self) -> list[Chunk]:
        text = self.path.read_text(encoding="utf-8")
        chunks: list[Chunk] = []
        cur_title, cur_lines = None, []
        for line in text.splitlines():
            if line.startswith("## "):
                if cur_title:
                    chunks.append(Chunk(cur_title, "\n".join(cur_lines).strip()))
                cur_title, cur_lines = line[3:].strip(), []
            elif cur_title is not None:
                cur_lines.append(line)
        if cur_title:
            chunks.append(Chunk(cur_title, "\n".join(cur_lines).strip()))
        return chunks

    def retrieve(self, query: str, top_k: int = 3) -> list[Chunk]:
        if not query:
            return self.chunks[:top_k]
        tokens = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z0-9]+", query)
        scored = []
        for c in self.chunks:
            s = 0
            for t in tokens:
                s += c.title.count(t) * 3 + c.body.count(t)
            if s > 0:
                scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        hits = [c for _, c in scored[:top_k]]
        return hits or self.chunks[:top_k]


kb = KnowledgeBase()
