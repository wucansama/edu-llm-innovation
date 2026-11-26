<div align="center">
  <img src="backend/app/static/logo.svg" width="96" alt="智教学 Logo" />

# 智教学 · 大学生技能教学 AI 智能体平台

**面向职业院校技能教学的「教师端 + 学生端」AI 智能体平台**

纯基于开源框架与大模型 API 组装，无需自训模型，覆盖 **教 · 学 · 评 · 管 · 沟通** 全闭环

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LLM](https://img.shields.io/badge/LLM-DeepSeek%20%7C%20Ollama-6E56CF)](https://platform.deepseek.com/)
[![License](https://img.shields.io/badge/License-MIT-blue)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Prototype-orange)](#后续规划)

参赛方向：**教育管理 · 实训辅助**　参考实现：EduChat、RAGFlow、FastGPT、Dify

</div>

---

## 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [十个教育智能体](#十个教育智能体)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [模型接入与自动降级](#模型接入与自动降级)
- [目录结构](#目录结构)
- [演示账号](#演示账号)
- [开发与测试](#开发与测试)
- [后续规划](#后续规划)
- [说明与声明](#说明与声明)

---

## 项目简介

**智教学** 是一个面向职业院校技能教学（软件技术 / 人工智能 / 机电一体化等专业）的 AI 智能体平台。它把大模型能力封装成 **10 个可直接使用的教育智能体**，并通过 **教师端 / 学生端角色分离、权限隔离** 落地到真实教学场景中。

- **零训练成本**：不训练模型，只做提示工程 + 检索增强 + 工程编排，开箱即用。
- **云端优先、断网可用**：DeepSeek 云端 → 本地 Ollama → 离线 Mock 三级自动降级。
- **数据自洽**：内置可复现的专业目录与测评样数据，新增专业/班级可自动生成测评数据。
- **单页双端**：原生 JS 单页应用，按角色渲染两套界面，流式输出。

## 功能特性

### 教师端

| 模块 | 说明 |
|---|---|
| 学情诊断 | 基于确定性统计引擎分析班级知识点掌握度、薄弱点与排名 |
| 智能备课 | 结合课标技能知识库（RAG）生成教案与教学活动设计 |
| 智慧批改 | 按评分标准 Rubrics 对作业/作品进行结构化批改与讲评 |
| AI 自动出题 | 依据专业课程知识点自动生成分层练习题 |
| 教学预警 | 统计指标 + 预警规则，识别需要关注的学生 |
| 学生管理 | 查看个人画像、成绩与学习轨迹 |
| 专业与班级管理 | 自助新增专业/班级，并自动生成配套测评数据 |
| 班级通知 / 单独留言 | 面向班级或单个学生的消息通知与沟通 |
| AI 教研助手 | 教研提示词 + 会话记忆，辅助教学研究与磨课 |

### 学生端

| 模块 | 说明 |
|---|---|
| 我的技能画像 | 六维能力雷达图 + 能力标签 |
| AI 学情分析 | 基于个人统计数据的定制化学情解读 |
| 技能提升推荐 | 能力模型 + 课程匹配的补齐路径 |
| AI 个性化辅导 | 苏格拉底式追问引导，而非直接给答案 |
| AI 学习计划 | 依据个人短板与名次生成阶段计划 |
| 我的排名 | 班级/专业维度的成绩与能力排名 |
| 班级通知 / 向老师留言 | 接收通知并与教师双向沟通 |

## 系统架构

```mermaid
flowchart LR
    U[浏览器<br/>教师端 / 学生端] -->|HTTP + Token| API[FastAPI 后端]
    API --> AUTH[鉴权 / 角色隔离]
    API --> ROUTERS[业务路由层<br/>auth·catalog·admin·lesson·grading·tutor·teacher·student...]
    ROUTERS --> SERVICES[服务层<br/>统计引擎·知识库检索·专业目录·账号·存储·数据生成]
    ROUTERS --> LLM[LLM 客户端<br/>流式输出 + 角色 Prompt]

    LLM -->|优先| DS[DeepSeek 云端 API]
    LLM -->|失败回退| OL[本地 Ollama]
    LLM -->|再回退| MOCK[离线 Mock 示例]

    SERVICES --> DATA[(专业目录 / 测评样数据 / 知识库 / runtime.json)]
    API --> STATIC[静态前端<br/>index.html + app.css + bg.js]
```

- **鉴权**：`security.py` 提供 Token 鉴权与角色校验；教师端与学生端接口按角色隔离。
- **服务层**：`services/analyzer.py` 为确定性统计引擎；`services/kb.py` 为可替换的轻量知识库检索。
- **数据**：动态数据写入 `backend/app/data/runtime.json`，删除即恢复初始状态。
- **前端**：`backend/app/static/index.html` 单页应用，原生 JS 实现流式渲染与双端切换。

## 十个教育智能体

| # | 智能体 | 端 | 证据 / 知识来源 |
|---|---|---|---|
| 1 | 学情诊断 | 教师 | 确定性统计引擎 |
| 2 | 智能备课 | 教师 | 课标技能知识库（RAG） |
| 3 | 智慧批改 | 教师 | 评分标准 Rubrics |
| 4 | 自动出题 | 教师 | 专业课程知识点 |
| 5 | 教学预警 | 教师 | 统计 + 预警规则 |
| 6 | 教研助手 | 教师 | 教研提示词 + 会话记忆 |
| 7 | AI 学情分析 | 学生 | 个人统计画像 |
| 8 | 技能提升 | 学生 | 能力模型 + 课程 |
| 9 | 苏格拉底辅导 | 学生 | 教学法提示词 |
| 10 | 学习计划 | 学生 | 个人短板 + 名次 |

## 技术栈

| 层次 | 选型 |
|---|---|
| 后端框架 | FastAPI + Uvicorn |
| 前端 | 原生 HTML / CSS / JavaScript（单页，流式渲染） |
| 大模型 | DeepSeek API（云端）/ Ollama（本地开源模型）/ Mock |
| 检索增强 | 轻量关键词知识库检索（可升级 RAGFlow / FastGPT） |
| 数据 | JSON 文件存储（专业目录、测评样数据、运行时状态） |
| 编排（可选） | Dify 工作流 / FastGPT 知识库方案，见 `orchestration/` |

## 快速开始

### 环境要求

- Python 3.10+
- （可选）[Ollama](https://ollama.com/)：无法访问云端 API 时用于本地兜底
- （可选）DeepSeek API Key：云端优先体验

### 启动

```bash
git clone https://github.com/wucansama/edu-llm-innovation.git
cd edu-llm-innovation

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env      # 填 DeepSeek Key（可选，不填走本地/离线）
./start.sh                # 启动后端（默认不启动 Ollama，云端失败时才按需拉起）
```

浏览器打开 <http://127.0.0.1:8000>，用下方[演示账号](#演示账号)登录。

停止服务：

```bash
./stop.sh
```

> Windows 用户可直接运行 `uvicorn --app-dir backend app.main:app --port 8000`，或用 `start.sh` 对应的命令手动启动。

## 模型接入与自动降级

`.env` 中 `LLM_PROVIDER=auto`（推荐）时，**每次请求**都会自动降级：

```mermaid
flowchart LR
    A[DeepSeek 云端] -->|失败 / 断网 / 欠费 / 超时| B[Ollama 本地]
    B -->|未启动| C[程序尝试 ollama serve 拉起]
    C -->|仍失败| D[Mock 离线示例]
```

固定使用某一种：将 `LLM_PROVIDER` 改为 `deepseek` / `ollama` / `mock`。

```dotenv
# ===== 模型接入方式：auto(推荐) / deepseek / ollama / mock =====
LLM_PROVIDER=auto
DEMO_MODE=1

# 方式 A：DeepSeek 云端（填 Key 即启用）
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# 方式 B：本地 Ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_MODEL=qwen3.5:9b-16k
```

本地模型建议：`qwen3.5:9b-16k`（16K 长上下文，质量好但慢）/ `llama3.2:latest`（3B，最快但较弱）。

## 目录结构

```text
edu-llm-innovation/
├── start.sh / stop.sh        # 一键启停（后端脱离终端运行）
├── .env.example              # 模型配置模板（云端/本地自动降级）
├── requirements.txt
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI 入口（托管登录页 / 主界面）
│   │   ├── config.py         # 配置 + 模型可用性探测 + 自动拉起 Ollama
│   │   ├── security.py       # Token 鉴权 + 角色校验
│   │   ├── llm/              # DeepSeek/Ollama 流式客户端 + 角色 Prompt
│   │   │   ├── client.py
│   │   │   └── prompts.py
│   │   ├── services/         # 统计引擎 / 知识库检索 / 专业目录 / 账号 / 存储 / 数据生成
│   │   ├── routers/          # auth·catalog·admin·messages·learning·lesson·grading·tutor·teacher·student
│   │   ├── static/           # 登录页 + 双端主界面（原生 JS，流式渲染）
│   │   └── data/             # 专业目录、测评样数据、知识库、运行时数据
│   ├── tests/smoke.py        # 无服务器冒烟测试
│   └── tools/
│       ├── gen_data.py       # 可复现生成专业/班级样数据
│       ├── make_ppt.py       # 生成申报/答辩 PPT
│       └── md_to_docx.py     # Markdown 转 Word 文档
└── orchestration/            # Dify 工作流 / FastGPT 知识库配置方案
```

## 演示账号

登录页支持 **一键填入**（`DEMO_MODE=1` 时）。所有账号密码均为 `123456`。

| 账号 | 角色 | 身份 |
|---|---|---|
| `teacher` | 教师端 | 王慧敏老师（可切专业/班级） |
| `soft` | 学生端 | 杨雨 · 软件技术 |
| `ai` | 学生端 | 李思颖 · 人工智能 |
| `mech` | 学生端 | 周子昂 · 机电一体化 |
| `admin` | 管理端 | 系统管理员 |

## 开发与测试

### 冒烟测试（无需启动服务）

```bash
cd backend
python -m tests.smoke
```

覆盖班级/个人统计引擎、知识库检索与路由层可正常加载。

### 重新生成样数据

```bash
cd backend
python tools/gen_data.py
```

结果确定、可重复运行，会重建专业目录与三个专业各两个班级的测评数据。

### 接口文档

启动后访问：

- Swagger UI：<http://127.0.0.1:8000/docs>
- OpenAPI JSON：<http://127.0.0.1:8000/openapi.json>
- 健康检查：<http://127.0.0.1:8000/api/health>

## 后续规划

- [ ] **接入正式 RAG**：将 `services/kb.py` 的关键词检索替换为 RAGFlow / FastGPT（见 `orchestration/`）。
- [ ] **多智能体编排**：把 10 个智能体迁入 Dify 工作流做路由与记忆（见 `orchestration/dify_工作流配置.md`）。
- [ ] **自动化评测**：扩展 `tests/`，对智能体输出做可复现的效果评测。
- [ ] **数据持久化**：当前使用 JSON，后续可切换 SQLite / PostgreSQL。
- [ ] **部署**：补充 Dockerfile 与反向代理配置，支持一键部署。

## 说明与声明

- 本项目为**教学演示 / 参赛原型**，非生产级系统；`backend/app/services/accounts.py` 中的账号令牌与鉴权仅用于演示。
- 仓库默认 `DEMO_MODE=1` 会展示演示账号，正式部署请设为 `0` 并替换为真实身份体系。
- `backend/app/data/` 中的学生姓名、成绩等均为**生成的虚构样数据**，不含真实个人信息。
- 使用云端模型时产生的费用由使用者自行承担；请勿将 API Key 提交到仓库（`.env` 已被 `.gitignore` 忽略）。

## 许可证

本项目代码以 MIT 许可证开源，见 [LICENSE](LICENSE)。

`docs/`（需求文档、演示 PPT/PDF）不包含在公开仓库。
