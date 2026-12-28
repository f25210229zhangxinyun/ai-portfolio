# 把六份 Markdown 合并成一份可直接提交的 Word 合集（含封面与目录页）
# 用法：python _build_docs_docx.py
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

ROOT = r"C:\Users\zxy\Desktop\f25210229_张欣韵_CapstoneV2.0"
OUT = os.path.join(ROOT, "提交材料_六件合集_张欣韵.docx")

DOCS = [
    ("README.md", "一、项目说明（README）", "安装、启动、已知限制与六件交付物对照"),
    ("项目报告.md", "二、项目报告", "约 1000 字，五段结构，第五段为 AI 使用披露"),
    ("路演材料.md", "三、路演材料（3 分钟）", "逐字稿 + 2 分钟视频分镜 + 一页 PPT 版式 + 提问预案"),
    ("开源贡献记录.md", "四、开源贡献记录（C1–C4）", "如实记录本地复现进度与未完成项"),
    ("提交清单.md", "五、提交清单", "六件交付物打钩 + 提交前三行命令自检"),
    ("docs/伦理复盘_注入实验.md", "六、伦理复盘：提示注入实验", "三层原始输出与局限说明"),
]
BODY_FONT = "宋体"
MONO_FONT = "Consolas"


def ea(run, font):
    """给 run 设中文字体（先设 name，rPr/rFonts 才会被创建）。"""
    if not run.font.name:
        run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    return run


def set_base(doc):
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    st.paragraph_format.line_spacing = 1.35
    st.paragraph_format.space_after = Pt(4)
    for sec in doc.sections:
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.4)
        sec.right_margin = Cm(2.4)


def add_runs(p, text, size=None, mono=False):
    """处理 **加粗** 与 `代码` 两种行内标记。"""
    text = text.replace("\\", "")
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = MONO_FONT
            r.font.size = Pt(9.5)
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
        r.font.name = r.font.name or "Times New Roman"
        ea(r, BODY_FONT)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x or "") for x in c)]
    if not cells:
        return
    t = doc.add_table(rows=len(cells), cols=len(cells[0]))
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(cells):
        for j, val in enumerate(row[:len(cells[0])]):
            cell_p = t.cell(i, j).paragraphs[0]
            add_runs(cell_p, val, size=9)
            if i == 0:
                for r in cell_p.runs:
                    r.bold = True


def convert(doc, md_path):
    with open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    i, in_code = 0, False
    while i < len(lines):
        ln = lines[i]
        s = ln.rstrip()
        if s.strip().startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if in_code:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            add_runs(p, s, size=9, mono=True)
            i += 1
            continue
        if not s.strip():
            i += 1
            continue
        if s.strip().startswith("|") and "|" in s.strip()[1:]:
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            level, txt = len(m.group(1)), m.group(2).strip()
            h = doc.add_heading(level=min(level + 1, 4) if level > 1 else 1)
            run = h.add_run(txt)
            run.font.name = "Times New Roman"
            run.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
            run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F) if level <= 2 else RGBColor(0x2E, 0x4A, 0x62)
            run.font.size = Pt(16 if level == 1 else 13 if level == 2 else 11.5)
            i += 1
            continue
        mb = re.match(r"^\s*[-*+]\s+(.*)$", s)
        if mb:
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, mb.group(1))
            i += 1
            continue
        mn = re.match(r"^\s*(\d+)[.)]\s+(.*)$", s)
        if mn:
            p = doc.add_paragraph(style="List Number")
            add_runs(p, mn.group(2))
            i += 1
            continue
        if s.strip().startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            add_runs(p, s.strip().lstrip("> ").strip(), size=9.5)
            i += 1
            continue
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        add_runs(p, s.strip())
        i += 1


def main():
    doc = Document()
    set_base(doc)

    # ---- 封面 ----
    for _ in range(3):
        doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("学科教学智能助手 · Capstone v2.0")
    r.font.size = Pt(24)
    r.bold = True
    ea(r, "黑体")
    r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("华文小助手 —— 国际中文备课 Agent（六件交付物合集）")
    r.font.size = Pt(13)
    ea(r, BODY_FONT)

    doc.add_paragraph()
    meta = [
        ("课程", "407P1122《人工智能在学习环境中的应用与实践》"),
        ("学号", "f25210229"),
        ("姓名", "张欣韵"),
        ("专业", "国际中文教育"),
        ("项目主线", "备课（国际中文教学）"),
        ("版本", "v2.0（tag: v2.0）"),
        ("提交日期", "2026 年 12 月 28 日"),
    ]
    tb = doc.add_table(rows=len(meta), cols=2)
    tb.style = "Light Grid Accent 1"
    for i, (k, v) in enumerate(meta):
        c0, c1 = tb.cell(i, 0), tb.cell(i, 1)
        c0.paragraphs[0].add_run(k).bold = True
        c1.paragraphs[0].add_run(v)
        for c in (c0, c1):
            for r in c.paragraphs[0].runs:
                r.font.size = Pt(11)
                ea(r, BODY_FONT)

    doc.add_paragraph()
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = note.add_run("本文档由六份独立 Markdown 合并而成，"
                     "顺序与提交清单一致；视频见 docs/演示视频_2分钟.mp4。")
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    # ---- 目录 ----
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    h = doc.add_heading(level=1)
    rr = h.add_run("目　录")
    rr.font.size = Pt(16)
    ea(r, "黑体")
    for i, (_, title, desc) in enumerate(DOCS, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(title)
        r.bold = True
        r.font.size = Pt(11)
        ea(r, BODY_FONT)
        p2 = doc.add_paragraph()
        p2.paragraph_format.left_indent = Cm(0.8)
        add_runs(p2, desc, size=9.5)

    # ---- 正文 ----
    for path, title, _ in DOCS:
        full = os.path.join(ROOT, path)
        assert os.path.exists(full), full
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        h = doc.add_heading(level=1)
        rr = h.add_run(title)
        rr.font.size = Pt(16)
        ea(r, "黑体")
        convert(doc, full)

    doc.save(OUT)
    print("已生成：", OUT, round(os.path.getsize(OUT) / 1024, 1), "KB")


if __name__ == "__main__":
    main()



