"""生成《智教学》项目演示 PPT —— 正式答辩风（18 页）。
运行：python tools/make_ppt.py  → 输出 docs/智教学-项目演示.pptx

设计：深蓝 + 灰白克制配色；规范页眉 / 页脚 / 分隔线；程序生成的精细低透明纹理背景；
     平滑(Morph)切换 + 自动淡入；无花哨粒子。
"""
from pathlib import Path

from lxml import etree
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "智教学-项目演示.pptx"
ASSETS = Path(__file__).resolve().parent / "assets"

NAVY = RGBColor(0x13, 0x29, 0x4B)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
STEEL = RGBColor(0x33, 0x41, 0x55)
INK = RGBColor(0x1E, 0x29, 0x3B)
GRAY = RGBColor(0x5B, 0x6B, 0x82)
LINE = RGBColor(0xD8, 0xE0, 0xEC)
LIGHT = RGBColor(0xF4, 0xF7, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GOLD = RGBColor(0xB4, 0x8A, 0x2E)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
TOTAL = 20
SCHOOL = "武汉********学院"
TEACHER = "廖春琼"
STUDENT = "雷*"


def gen_assets():
    ASSETS.mkdir(parents=True, exist_ok=True)
    W, H = 1920, 1080
    content = ASSETS / "content_bg.png"
    cover = ASSETS / "cover_bg.png"
    if not content.exists():
        base = Image.new("RGB", (W, H), (0xF7, 0xFB, 0xFF))
        dr = ImageDraw.Draw(base)
        for y in range(H):
            t = y / H
            dr.line([(0, y), (W, y)], fill=(int(0xF4 + 11 * t), int(0xF9 + 6 * t), 0xFF))
        # 顶部/底部色带
        dr.rectangle([0, 0, W, 186], fill=(0xEC, 0xF4, 0xFE))
        dr.line([(0, 186), (W, 186)], fill=(0xD3, 0xE2, 0xF7), width=2)
        dr.rectangle([0, H - 74, W, H], fill=(0xF2, 0xF7, 0xFE))
        # 柔和大圆（左右下角）
        dr.ellipse([W - 620, H - 520, W + 320, H + 380], fill=(0xE6, 0xEF, 0xFC))
        dr.ellipse([-380, H - 430, 320, H + 260], fill=(0xED, 0xF3, 0xFC))
        # 右下斜线束
        for i in range(20):
            x = W - 60 - i * 50
            dr.line([(x, -40), (x + 560, 520)], fill=(0xD8, 0xE5, 0xF8), width=2)
        # 右下同心环
        for rr, wd in ((380, 3), (300, 2), (220, 2), (140, 2)):
            dr.ellipse([W - 140 - rr, H - 40 - rr, W - 140 + rr, H - 40 + rr], outline=(0xC7, 0xDB, 0xF4), width=wd)
        # 细网格
        for x in range(0, W + 1, 48):
            dr.line([(x, 0), (x, H)], fill=(0xEA, 0xF1, 0xFA), width=1)
        for y in range(190, H, 48):
            dr.line([(0, y), (W, y)], fill=(0xEA, 0xF1, 0xFA), width=1)
        # 四角细框
        dr.line([(26, 26), (26, 96)], fill=(0xC3, 0xD6, 0xF0), width=3)
        dr.line([(26, 26), (96, 26)], fill=(0xC3, 0xD6, 0xF0), width=3)
        base.save(content)
    if not cover.exists():
        base = Image.new("RGB", (W, H), (10, 24, 58))
        dr = ImageDraw.Draw(base)
        for y in range(H):
            t = y / H
            dr.line([(0, y), (W, y)], fill=(int(10 + 20 * t), int(24 + 34 * t), int(58 + 80 * t)))
        for x in range(-H, W, 56):
            dr.line([(x, 0), (x + H, H)], fill=(30, 52, 96), width=2)
        for r in (560, 420, 280, 150):
            dr.ellipse([W - 260 - r, -120 - r, W - 260 + r, -120 + r], outline=(52, 84, 140), width=3)
        dr.ellipse([-260, H - 360, 420, H + 320], fill=(18, 38, 78))
        dr.line([(0, H - 6), (W, H - 6)], fill=(180, 138, 46), width=6)
        base.save(cover)
    return content, cover


CONTENT_BG, COVER_BG = gen_assets()


def _pic(slide, path):
    slide.shapes.add_picture(str(path), 0, 0, width=prs.slide_width, height=prs.slide_height)


def _u(v):
    return Inches(v) if isinstance(v, (int, float)) and abs(v) < 10000 else v


def txt(slide, s, left, top, width, height, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT, spacing=1.2, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(_u(left), _u(top), _u(width), _u(height))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for i, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line; p.alignment = align; p.line_spacing = spacing
        if line:
            f = p.runs[0].font
            f.name = FONT; f.size = Pt(size); f.bold = bold; f.color.rgb = color
    return tb


def rect(slide, x, y, w, h, fill=None, line=None, lw=0.75, round_=False):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(lw)
    shp.shadow.inherit = False
    return shp


PROG = {}


def chrome(slide, idx, title, kicker="", sub=""):
    rect(slide, 11.93, 0.44, 0.5, 0.5, fill=NAVY, round_=True)
    txt(slide, "智", Inches(11.93), Inches(0.5), Inches(0.5), Inches(0.4), size=15, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    txt(slide, "智教学 · AI 智能体平台", Inches(9.4), Inches(0.55), Inches(2.4), Inches(0.3), size=9.5, color=GRAY, align=PP_ALIGN.RIGHT)
    txt(slide, kicker, Inches(0.9), Inches(0.42), Inches(8), Inches(0.3), size=10.5, color=BLUE, bold=True)
    txt(slide, title, Inches(0.9), Inches(0.62), Inches(10.8), Inches(0.6), size=24, color=NAVY, bold=True)
    rect(slide, 0.9, 1.28, 11.53, 0.02, fill=LINE)
    if sub:
        txt(slide, sub, Inches(0.9), Inches(1.36), Inches(11.5), Inches(0.34), size=11, color=GRAY)
    rect(slide, 0.9, 6.96, 11.53, 0.02, fill=LINE)
    txt(slide, f"{SCHOOL}  ·  智教学 · 大学生技能教学 AI 智能体平台", Inches(0.9), Inches(7.03), Inches(9), Inches(0.3), size=8.5, color=GRAY)
    txt(slide, f"{idx:02d} / {TOTAL}", Inches(11.2), Inches(7.03), Inches(1.0), Inches(0.3), size=8.5, color=GRAY, align=PP_ALIGN.RIGHT)
    rect(slide, 12.32, 6.99, 0.42, 0.34, fill=LIGHT, round_=True)
    txt(slide, f"{round(idx / TOTAL * 100)}%", Inches(12.32), Inches(7.02), Inches(0.42), Inches(0.28), size=9, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    rect(slide, 0.0, 7.42, 13.333, 0.05, fill=LINE)
    _fill = rect(slide, 0.0, 7.42, max(0.3, 13.333 * idx / TOTAL), 0.05, fill=NAVY)
    PROG[slide.slide_id] = _fill.shape_id


def slide_new(idx, title, kicker="", sub=""):
    s = prs.slides.add_slide(BLANK)
    _pic(s, CONTENT_BG)
    chrome(s, idx, title, kicker, sub)
    return s


def card(slide, x, y, w, h, title, desc, accent=BLUE, tsize=14.5, dsize=11):
    rect(slide, x, y, w, h, fill=WHITE, line=LINE, lw=0.75)
    rect(slide, x, y, 0.055, h, fill=accent)
    if h < 1.35:
        tw = w * 0.42
        txt(slide, title, x + 0.26, y, tw, h, size=tsize, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        txt(slide, desc, x + 0.26 + tw, y, w - tw - 0.5, h, size=dsize, color=GRAY, anchor=MSO_ANCHOR.MIDDLE)
        return
    txt(slide, title, x + 0.26, y + 0.2, w - 0.5, 0.5, size=tsize, bold=True, color=INK)
    txt(slide, desc, x + 0.26, y + 0.72, w - 0.5, h - 0.9, size=dsize, color=GRAY)


def bullets(slide, items, left, top, width, size=13.5, gap=8):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(5))
    tf = tb.text_frame; tf.word_wrap = True
    for i, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.35; p.space_after = Pt(gap)
        r1 = p.add_run(); r1.text = "▪ " + head
        r1.font.name = FONT; r1.font.size = Pt(size); r1.font.bold = True; r1.font.color.rgb = NAVY
        if body:
            r2 = p.add_run(); r2.text = "　" + body
            r2.font.name = FONT; r2.font.size = Pt(size - 2); r2.font.color.rgb = GRAY
    return tb


def table(slide, headers, rows, left, top, width, height, col_w=None, fsize=11):
    shp = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    t = shp.table
    if col_w:
        for i, w in enumerate(col_w):
            t.columns[i].width = Inches(w)
    for j, h in enumerate(headers):
        c = t.cell(0, j); c.text = h
        c.fill.solid(); c.fill.fore_color.rgb = NAVY
        p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(fsize + 0.5); p.runs[0].font.bold = True
        p.runs[0].font.color.rgb = WHITE; p.runs[0].font.name = FONT
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i + 1, j); c.text = str(v)
            c.fill.solid(); c.fill.fore_color.rgb = WHITE if i % 2 == 0 else LIGHT
            p = c.text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(fsize); p.runs[0].font.name = FONT
            p.runs[0].font.color.rgb = INK if j == 0 else GRAY
    return t


def motif(slide):
    """右下角一条极细的虚线圆环（缓慢旋转），克制点缀。"""
    r = 0.92
    o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(12.55 - r), Inches(6.98 - r), Inches(2 * r), Inches(2 * r))
    o.fill.background(); o.line.color.rgb = RGBColor(0xAB, 0xC4, 0xE8); o.line.width = Pt(0.9); o.shadow.inherit = False
    try:
        o.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    except Exception:
        pass


_MORPH = (
    '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" '
    'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/main">'
    '<mc:Choice Requires="p159"><p:transition spd="slow" p14:dur="800"><p159:morph option="byObject"/></p:transition></mc:Choice>'
    '<mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'
)
_EFF = (
    '<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="withEffect">'
    '<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
    '<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
    '<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
    '<p:to><p:strVal val="visible"/></p:to></p:set>'
    '<p:animEffect transition="in" filter="{filt}"><p:cBhvr><p:cTn id="{c}" dur="{durf}"/>'
    '<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>'
)
_SPIN = (
    '<p:par><p:cTn id="{a}" presetID="8" presetClass="emph" presetSubtype="0" fill="hold" grpId="0" nodeType="withEffect">'
    '<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
    '<p:animRot by="21600000"><p:cBhvr><p:cTn id="{b}" dur="{dur}" repeatCount="indefinite" fill="remove"/>'
    '<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'
    '</p:childTnLst></p:cTn></p:par>'
)
_TIMING = (
    '<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>'
    '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
    '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
    '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
    '<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
    "{effects}{loops}"
    '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
    '</p:childTnLst></p:cTn>'
    '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
    '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
    '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
)


def add_transition(slide):
    sld = slide._element
    for el in sld.findall(qn("p:transition")):
        sld.remove(el)
    sld.append(etree.fromstring(_MORPH))


def add_animations(slide, spids, spin_ids, fills=None):
    sld = slide._element
    for el in sld.findall(qn("p:timing")):
        sld.remove(el)
    nid = 5
    effects = ""
    for i, spid in enumerate(spids):
        effects += _EFF.format(a=nid, b=nid + 1, c=nid + 2, spid=spid, delay=0 if i == 0 else i * 45, filt="fade", durf=320)
        nid += 3
    for spid in (fills or []):
        effects += _EFF.format(a=nid, b=nid + 1, c=nid + 2, spid=spid, delay=120, filt="wipe(right)", durf=650)
        nid += 3
    loops = ""
    for sid in spin_ids:
        loops += _SPIN.format(a=nid, b=nid + 1, spid=sid, dur=9000)
        nid += 2
    sld.append(etree.fromstring(_TIMING.replace("{effects}", effects).replace("{loops}", loops)))


def finalize(slide):
    add_transition(slide)
    pid = PROG.get(slide.slide_id)
    ids, spins = [], []
    for i, sh in enumerate(slide.shapes):
        if i < 2 or (pid and sh.shape_id == pid):
            continue  # 进度条不做任何动画（静态、从左向右）
        try:
            if sh.auto_shape_type == MSO_SHAPE.OVAL and sh.width < Inches(2.0):
                spins.append(sh.shape_id)
                continue
        except Exception:
            pass
        ids.append(sh.shape_id)
    add_animations(slide, ids, spins)


# ---------------- 1 封面 ----------------
s = prs.slides.add_slide(BLANK)
_pic(s, COVER_BG)
rect(s, 0.0, 0.0, 0.14, 7.5, fill=GOLD)
txt(s, "全国大学生 AI 智能体应用创新赛  ·  教育管理方向", Inches(1.0), Inches(1.35), Inches(11.3), Inches(0.4), size=13, color=RGBColor(0xBF, 0xD2, 0xF0), bold=True)
txt(s, "智教学", Inches(1.0), Inches(1.95), Inches(11), Inches(0.8), size=30, color=GOLD, bold=True)
txt(s, "大学生技能教学 AI 智能体平台", Inches(1.0), Inches(2.7), Inches(11.3), Inches(1.1), size=40, color=WHITE, bold=True)
rect(s, 1.02, 3.95, 2.2, 0.03, fill=GOLD)
txt(s, "面向职业院校软件技术 / 人工智能 / 机电一体化等专业\n多智能体协同 · 教师端与学生端分权 · 循证式生成", Inches(1.0), Inches(4.2), Inches(11), Inches(0.9), size=14, color=RGBColor(0xD5, 0xE1, 0xF3))
txt(s, f"学校：{SCHOOL}", Inches(1.0), Inches(5.75), Inches(11), Inches(0.4), size=13, color=WHITE, bold=True)
txt(s, f"学生：{STUDENT}　　指导教师：{TEACHER}", Inches(1.0), Inches(6.15), Inches(11), Inches(0.4), size=13, color=RGBColor(0xD5, 0xE1, 0xF3))
txt(s, "2026", Inches(11.4), Inches(6.15), Inches(1), Inches(0.4), size=13, color=RGBColor(0xBF, 0xD2, 0xF0), align=PP_ALIGN.RIGHT)

# ---------------- 2 目录 ----------------
s = slide_new(2, "目录", "CONTENTS", "团队 · 项目 · 需求 · 智能体设计 · 技术 · 创新 · 成果")
toc = [("01", "团队介绍", "学校、成员与指导教师"),
       ("02", "项目介绍", "定位、目标与总体概况"),
       ("03", "需求分析", "痛点、角色与功能/非功能需求"),
       ("04", "智能体开发设计", "架构、矩阵、设计要点与开发流程"),
       ("05", "系统功能", "教师端 · 学生端 · 后台端"),
       ("06", "技术路线", "五层架构与技术先进性"),
       ("07", "创新点", "差异化与先进性对比"),
       ("08", "成果与展望", "成果清单与验证")]
for i, (no, name, desc) in enumerate(toc):
    x = 0.9 if i < 4 else 7.15
    y = 1.72 + 1.28 * (i % 4)
    rect(s, x, y, 5.28, 1.06, fill=WHITE, line=LINE)
    rect(s, x, y, 0.055, 1.06, fill=NAVY)
    rect(s, x + 0.26, y + 0.31, 0.44, 0.44, fill=LIGHT, round_=True)
    txt(s, no, x + 0.26, y + 0.34, 0.44, 0.4, size=13, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    txt(s, name, x + 0.86, y + 0.19, 4.3, 0.4, size=14.5, color=INK, bold=True)
    txt(s, desc, x + 0.86, y + 0.58, 4.3, 0.36, size=10.5, color=GRAY)
motif(s)

# ---------------- 3 团队介绍 ----------------
s = slide_new(3, "团队介绍", "01  TEAM", "师生协作，聚焦教育数字化的 AI 智能体应用")
card(s, 0.9, 1.9, 3.82, 2.0, "学校", SCHOOL, accent=NAVY, tsize=16, dsize=12)
card(s, 4.96, 1.9, 3.82, 2.0, "学生（成员）", "雷*\n需求分析 · 系统开发 · 文档撰写 · 演示答辩", accent=BLUE, tsize=16, dsize=12)
card(s, 9.02, 1.9, 3.82, 2.0, "指导教师", "廖春琼\n选题指导 · 技术把关 · 成果审核", accent=STEEL, tsize=16, dsize=12)
bullets(s, [("团队优势", "熟悉职业院校技能教学场景，兼具工程实践与教育业务理解"),
            ("分工协作", "需求 → 设计 → 开发 → 测试 → 文档与演示，流程完整"),
            ("依托实训", "结合软件技术 / 人工智能 / 机电一体化等专业真实教学需求")], 0.9, 4.2, 11.5, size=13)
motif(s)

# ---------------- 4 项目介绍 ----------------
s = slide_new(4, "项目介绍", "02  PROJECT", "面向职业院校技能教学的 AI 智能体平台")
bullets(s, [("项目定位", "以多智能体为核心的「教 — 学 — 评 — 管 — 沟通」全流程平台，服务技能教学"),
            ("面向对象", "职业院校软件技术、人工智能技术应用、机电一体化等专业，教师与学生双端使用"),
            ("核心组成", "10 个教育智能体 + 三端（教师端 / 学生端 / 后台端）+ 确定性统计引擎 + RAG 知识库"),
            ("建设目标", "教学管理数字化、教师工作减负、学生发展个性化、过程管理可追溯"),
            ("一句话概括", "让教师减负、让学生看清自己、让管理有据可依")], 0.9, 1.95, 11.5, size=13.5)
motif(s)

# ---------------- 5 需求分析 · 背景与痛点 ----------------
s = slide_new(5, "需求分析 · 背景与痛点", "03  REQUIREMENTS", "职业院校技能教学中的四个真实问题")
for i, (t, d) in enumerate([("学情粗放", "仅掌握总分与排名，无法归因到「知识点 + 技能维度」，因材施教缺少数据支撑。"),
                            ("重复劳动重", "命题、备课、批改、撰写通知等事务性工作占用教师大量时间。"),
                            ("学生缺个性化", "学生不清楚自身的能力短板，也难以获得可执行的提升路径。"),
                            ("沟通零散", "班级通知依赖群消息、个别辅导依赖口头，缺乏留痕与追踪。")]):
    card(s, 0.9 + 6.02 * (i % 2), 1.9 + 2.35 * (i // 2), 5.65, 2.1, t, d, accent=NAVY, tsize=16.5, dsize=11.5)
motif(s)

# ---------------- 6 需求分析 · 用户角色 ----------------
s = slide_new(6, "需求分析 · 用户角色与诉求", "03  REQUIREMENTS", "三类用户，三种诉求，分权使用")
table(s, ["角色", "描述", "核心诉求", "对应端"], [
    ["教师", "任课教师 / 专业教师", "减负、掌握学情、精准教学", "教师端"],
    ["学生", "在校学生", "了解自身水平、获得个性化提升", "学生端"],
    ["管理员", "教务 / 系统管理员", "组织与人员维护、成绩汇聚、全局审计", "后台端"],
], 0.9, 2.0, 11.53, 2.6, col_w=[1.5, 3.4, 4.63, 2.0], fsize=11.5)
bullets(s, [("共性需求", "操作简单、结果可信、过程可追溯；生成类内容可复核")], 0.9, 4.9, 11.5, size=13)
motif(s)

# ---------------- 7 需求分析 · 功能与非功能 ----------------
s = slide_new(7, "需求分析 · 功能与非功能需求", "03  REQUIREMENTS", "从业务功能到非功能约束")
card(s, 0.9, 1.9, 5.65, 4.7, "功能需求",
     "教师端：学情诊断 / 智能备课 / 智慧批改 / AI 自动出题 / 教学预警 / 学生管理 / 通知留言 / 教研助手\n\n"
     "学生端：我的画像 / AI 学情分析 / 技能提升 / AI 辅导 / 学习计划 / 我的排名 / 师生留言\n\n"
     "后台端：专业班级管理 / 学生管理 / 教师管理 / 成绩上传 / 数据总览 / 操作日志", accent=NAVY, tsize=16, dsize=11.5)
card(s, 6.78, 1.9, 5.65, 4.7, "非功能需求",
     "性能：常规接口 < 500ms，生成类流式输出\n\n"
     "可用性：云端不可用自动降级，演示零中断\n\n"
     "安全：Token 鉴权 + 角色校验（401 / 403）\n\n"
     "合规：仅用脱敏数据，支持私有化、数据不出校\n\n"
     "可维护：配置化、一键启停、日志留档", accent=BLUE, tsize=16, dsize=11.5)
motif(s)

# ---------------- 8 系统功能 · 三端协同 ----------------
s = slide_new(8, "系统功能 · 三端协同", "05  SYSTEM", "一套平台，三端协同")
for i, (t, d) in enumerate([("后台端 · 系统管理员", "专业 / 班级 / 学生 / 教师管理\n成绩上传（Excel / CSV）\n数据总览与操作日志"),
                            ("教师端 · 任课教师", "学情诊断 · 智能备课 · 智慧批改\nAI 自动出题 · 教学预警\n教研助手 · 通知留言"),
                            ("学生端 · 在校学生", "我的画像 · AI 学情分析\n技能提升 · AI 辅导 · 学习计划\n班级通知 · 向老师留言")]):
    card(s, 0.9 + 4.06 * i, 2.05, 3.82, 3.5, t, d, accent=[NAVY, BLUE, STEEL][i], tsize=15.5, dsize=12)
motif(s)

# ---------------- 9 智能体开发设计 · 总体架构 ----------------
s = slide_new(9, "智能体开发设计 · 总体架构", "04  AGENT DESIGN", "应用层承载 10 个教育智能体")
for i, (t, d) in enumerate([("接入层", "Web 三端（登录 + 主界面）· REST / 流式 NDJSON"),
                            ("应用层", "10 个教育智能体（角色提示词 + 证据 / 工具）"),
                            ("编排层", "原型 FastAPI；正式版 Dify 可视化工作流 + 会话记忆"),
                            ("依据层", "RAG 课标技能知识库（可升级 RAGFlow / FastGPT）"),
                            ("证据层", "确定性统计引擎（知识点 / 六维 / 分层 / 预警）"),
                            ("模型层", "DeepSeek 云端 → 断网自动切 Ollama → 离线示例")]):
    card(s, 0.9, 1.8 + 0.82 * i, 11.53, 0.72, t, d, accent=NAVY, tsize=14, dsize=11)
motif(s)

# ---------------- 10 智能体矩阵 ----------------
s = slide_new(10, "智能体开发设计 · 智能体矩阵（10 个）", "04  AGENT DESIGN", "每个智能体 = 独立角色提示词 + 证据 / 工具")
table(s, ["#", "智能体", "端", "证据 / 知识来源"], [
    ["1", "学情诊断", "教师", "确定性统计引擎"], ["2", "智能备课", "教师", "课标技能知识库（RAG）"],
    ["3", "智慧批改", "教师", "评分标准 Rubrics"], ["4", "自动出题", "教师", "专业课程知识点"],
    ["5", "教学预警", "教师", "统计 + 预警规则"], ["6", "教研助手", "教师", "教研提示词 + 会话记忆"],
    ["7", "AI 学情分析", "学生", "个人统计画像"], ["8", "技能提升", "学生", "能力模型 + 课程"],
    ["9", "苏格拉底辅导", "学生", "教学法提示词"], ["10", "学习计划", "学生", "个人短板 + 名次"],
], 0.9, 1.8, 11.53, 4.9, col_w=[0.9, 3.3, 1.4, 5.93], fsize=11)
motif(s)

# ---------------- 11 智能体设计要点 ----------------
s = slide_new(11, "智能体开发设计 · 设计要点", "04  AGENT DESIGN", "角色提示词四要素 + 证据 / 工具 + 人在回路")
card(s, 0.9, 1.9, 5.65, 4.7, "设计四要素",
     "1. 角色提示词：身份 / 任务 / 原则 / 输出结构\n\n"
     "2. 证据或工具：统计引擎 / 知识库 / 评分标准 / 预警规则\n\n"
     "3. 输出结构：结构化字段或流式文本，便于前端渲染\n\n"
     "4. 人在回路：教师可复核修正，避免「AI 一言堂」", accent=NAVY, tsize=16, dsize=11.5)
card(s, 6.78, 1.9, 5.65, 4.7, "示例 · 学情诊断智能体",
     "输入：班级统计 JSON（均值 / 分层 / 知识点 / 六维）\n\n"
     "依据：确定性统计引擎（数字本地计算、可复现）\n\n"
     "输出：总体情况 / 薄弱点诊断 / 分层教学建议\n\n"
     "特点：只解读数据、不编造数字，结论可溯源", accent=BLUE, tsize=16, dsize=11.5)
motif(s)

# ---------------- 12 智能体开发流程 ----------------
s = slide_new(12, "智能体开发设计 · 开发流程", "04  AGENT DESIGN", "从需求到上线的完整开发链路")
steps = [("需求分析", "明确角色、任务与输出"), ("知识库构建", "课标 / 课程知识点整理"),
         ("提示词设计", "角色四要素 + 约束"), ("流程编排", "证据注入 + 工具调用"),
         ("流式输出", "NDJSON + 前端渲染"), ("测试优化", "用例 + 对比基线")]
for i, (t, d) in enumerate(steps):
    x = 0.9 + 1.95 * i
    rect(s, x, 2.1, 1.8, 2.4, fill=WHITE, line=LINE)
    rect(s, x, 2.1, 1.8, 0.06, fill=BLUE)
    txt(s, f"0{i+1}", x + 0.16, 2.32, 1.5, 0.4, size=20, color=LIGHT if False else BLUE, bold=True)
    txt(s, t, x + 0.16, 2.95, 1.5, 0.4, size=13, color=INK, bold=True)
    txt(s, d, x + 0.16, 3.4, 1.55, 0.9, size=10, color=GRAY)
bullets(s, [("工程化", "每个智能体独立可测、可替换；提示词与知识库版本化管理"),
            ("可扩展", "新专业 / 新角色可复用同一开发流程快速落地")], 0.9, 4.9, 11.5, size=13)
motif(s)

# ---------------- 13 关键技术（含先进性） ----------------
s = slide_new(13, "关键技术", "06  TECHNOLOGY", "循证双引擎 · 多智能体 · 容错部署")
for i, (t, d) in enumerate([("循证式生成", "数字本地计算、可复现；文本挂靠知识库，可溯源，抑制幻觉"),
                            ("确定性统计引擎", "知识点 / 六维 / 分层 / 预警本地计算，结论可信可审计"),
                            ("RAG 依据检索", "备课 / 出题挂靠课标技能知识库，输出有据可依"),
                            ("流式输出", "NDJSON 逐段返回，首字快速可见，体验流畅"),
                            ("容错型混合部署", "云端 → 本地 → 离线三级降级，演示与使用不中断"),
                            ("鉴权与分权", "Token + 角色校验，三端能力严格隔离（401 / 403）")]):
    card(s, 0.9 + 4.06 * (i % 3), 1.95 + 2.35 * (i // 3), 3.82, 2.2, t, d, accent=[NAVY, BLUE, STEEL, NAVY, GOLD, BLUE][i], tsize=15.5, dsize=11.5)
motif(s)

# ---------------- 14 教师端功能 ----------------
s = slide_new(14, "系统功能 · 教师端", "05  SYSTEM", "面向任课教师：减负与精准教学")
for i, (t, d) in enumerate([("学情诊断", "统计画像 + 六维雷达 + 分层 + AI 教研建议"),
                            ("智能备课", "课标检索 + 学情对齐 → 教案与分层作业"),
                            ("智慧批改", "按评分标准逐维度批改 + 改写示例"),
                            ("AI 自动出题", "按知识点 / 难度 / 题型生成含答案试题"),
                            ("教学预警", "自动筛风险学生 + 分级干预建议"),
                            ("教研助手 / 留言", "教研问答与通知生成、班级通知与一对一留言")]):
    card(s, 0.9 + 4.06 * (i % 3), 1.95 + 2.35 * (i // 3), 3.82, 2.2, t, d, accent=NAVY, tsize=15.5, dsize=11.5)
motif(s)

# ---------------- 15 学生端功能 ----------------
s = slide_new(15, "系统功能 · 学生端", "05  SYSTEM", "面向在校学生：看见成长坐标")
for i, (t, d) in enumerate([("我的画像", "六维雷达 + 智能标签 + 知识点掌握度"),
                            ("AI 学情分析", "优势 / 短板根因 / 提升优先级 / 行动建议"),
                            ("技能提升", "按短板推荐微项目与两周任务清单"),
                            ("AI 辅导", "苏格拉底式引导，只提问不直接给答案"),
                            ("学习计划", "结合短板与名次生成两周可执行计划"),
                            ("我的排名 / 留言", "仅本人可见的名次，与教师双向留言")]):
    card(s, 0.9 + 4.06 * (i % 3), 1.95 + 2.35 * (i // 3), 3.82, 2.2, t, d, accent=BLUE, tsize=15.5, dsize=11.5)
motif(s)

# ---------------- 16 后台管理 & 师生沟通 ----------------
s = slide_new(16, "系统功能 · 后台管理 & 师生沟通", "05  SYSTEM", "组织维护、成绩汇聚与沟通留痕")
card(s, 0.9, 1.9, 5.65, 4.7, "后台管理",
     "· 专业 / 班级：自助新增、删除；新建默认空班\n\n"
     "· 学生管理：按「专业 → 班级」新增 / 改名 / 删除\n\n"
     "· 教师管理：账号 / 姓名 / 职称 / 专业 / 密码\n\n"
     "· 成绩上传：Excel / CSV 或模板粘贴，一键下载样例\n\n"
     "· 数据总览与操作日志（保留最近 500 条）", accent=NAVY, tsize=16, dsize=11.5)
card(s, 6.78, 1.9, 5.65, 4.7, "师生沟通",
     "· 班级通知：教师一键发布（可 AI 生成润色）\n\n"
     "· 一对一留言：教师可单独给学生留言，学生可向老师留言\n\n"
     "· 双向可追踪：消息持久化，学生端「班级通知 / 师生留言」查看\n\n"
     "· 后台数据查看：可检索全站留言 / 通知\n\n"
     "· 价值：把零散沟通变成有留痕的闭环", accent=BLUE, tsize=16, dsize=11.5)
motif(s)

# ---------------- 17 技术路线与架构（含先进性） ----------------
s = slide_new(17, "技术路线与架构", "06  TECHNOLOGY", "五层架构 · 云端优先 · 断网自动降级")
for i, (t, d) in enumerate([("接入层", "Web 三端 · REST / 流式 NDJSON"),
                            ("应用层", "10 个教育智能体（角色提示词 + 方法论约束）"),
                            ("编排层", "原型 FastAPI；正式版 Dify 工作流 + 会话记忆"),
                            ("依据层", "RAG 课标技能知识库（可升级 RAGFlow / FastGPT）"),
                            ("证据层", "确定性统计引擎（可复现、可审计）"),
                            ("模型层", "DeepSeek → 断网切 Ollama → 离线示例")]):
    card(s, 0.9, 1.78 + 0.8 * i, 11.53, 0.7, t, d, accent=NAVY, tsize=13.5, dsize=10.5)
motif(s)

# ---------------- 18 创新点（含先进性） ----------------
s = slide_new(18, "创新点", "07  INNOVATION", "差异化：不做「又一个套壳问答」")
for i, (t, d) in enumerate([("循证式生成", "统计与生成分离，结论可溯源"),
                            ("统计 + 生成双引擎", "可采信、可审计"),
                            ("教育方法论内化", "苏格拉底 / 分层教学 / 预警规则写入约束"),
                            ("多智能体 + 三端分权", "角色隔离，贴近校园治理"),
                            ("动态组织建模", "自助扩展专业 / 班级，无需改代码"),
                            ("容错型混合部署", "云端优先、断网自动切本地")]):
    card(s, 0.9 + 4.06 * (i % 3), 1.95 + 2.35 * (i // 3), 3.82, 2.2, t, d, accent=[NAVY, BLUE, STEEL, GOLD, NAVY, BLUE][i], tsize=15.5, dsize=11.5)
motif(s)

# ---------------- 19 成果与验证 ----------------
s = slide_new(19, "成果与验证", "08  RESULTS", "可运行、可演示、可验证")
bullets(s, [("系统成果", "三端 AI 智能体平台（教师端 / 学生端 / 后台端）与 10 个教育智能体"),
            ("材料成果", "概要介绍、详细方案、演示 PPT、演示视频与分镜脚本"),
            ("验证事实", "冒烟测试通过；三端登录与越权拦截（401 / 403）通过"),
            ("验证事实", "学情分析 / 画像正确；Excel 成绩上传（新增 / 空值 / 超分）通过"),
            ("验证事实", "断网 / 无效 Key 下自动降级，端到端不中断"),
            ("展望", "模型无关、知识库可替换、编排可升级，具备推广价值")], 0.9, 1.95, 11.5, size=13.5)
motif(s)

# ---------------- 20 结尾 ----------------
s = prs.slides.add_slide(BLANK)
_pic(s, COVER_BG)
rect(s, 0.0, 0.0, 0.14, 7.5, fill=GOLD)
txt(s, "让 AI 真正服务于技能教学", Inches(1.0), Inches(2.75), Inches(11.3), Inches(1.0), size=36, color=WHITE, bold=True)
rect(s, 1.02, 3.95, 2.2, 0.03, fill=GOLD)
txt(s, "智教学 · 大学生技能教学 AI 智能体平台", Inches(1.0), Inches(4.2), Inches(11), Inches(0.5), size=16, color=RGBColor(0xBF, 0xD2, 0xF0), bold=True)
txt(s, "谢谢观看，敬请各位老师批评指正。", Inches(1.0), Inches(5.0), Inches(11), Inches(0.5), size=14, color=RGBColor(0xD5, 0xE1, 0xF3))
txt(s, f"{SCHOOL}　·　学生：{STUDENT}　·　指导教师：{TEACHER}", Inches(1.0), Inches(6.15), Inches(11), Inches(0.4), size=12, color=RGBColor(0xBF, 0xD2, 0xF0))

for sl in prs.slides:
    finalize(sl)

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("PPT 已生成：", OUT, "共", len(prs.slides._sldIdLst), "页（正式风 + 平滑切换）")
