# W16 收官 · 离线备课引擎（Capstone v2.0 的第三条腿）
#
# 为什么需要它：
#   期末演示最怕两件事——断网、没配密钥。云端引擎（DeepSeek）会 402，本机 Ollama
#   没拉模型时也会 500。只要两条腿都断了，页面就只剩一行红字，功能完成度直接归零。
#   所以 Capstone 用「本地 Ollama → 云端 API → 本文件」三级兜底：
#   前两级都不通时，用教材本身的结构（课文 + 生词表 + 等级标准）拼出一份**可用的**
#   备课方案。它不是"假数据"：词汇分级、成语清单、练习答案都真的从 data/ 里算出来。
#
# 依赖：纯标准库。
import os
import re
import csv
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402

VOCAB = weekpath.data_path("生词表.csv")

# 教案四环节：国际中文课堂的常规节奏（导入 → 讲练 → 操练 → 产出）
STAGES = [
    ("导入（5 分钟）", "用学生熟悉的问题切入，先激活已有词汇，再引出本课"),
    ("讲练（15 分钟）", "核心词汇与语法点精讲，边讲边练，一次只解决一个问题"),
    ("操练（15 分钟）", "成对/小组操练，教师巡视纠音，抓 2 个典型错误全班点评"),
    ("产出（10 分钟）", "学生用本课词汇完成一段输出，当堂展示 2 组并给评价"),
]


def vocab_rows():
    if not os.path.exists(VOCAB):
        return []
    with open(VOCAB, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r.get("词汇")]


def lesson_vocab(lesson=""):
    """挑出与本课相关的词：词条出现在课文里，或本来就属于该课文（成语/专名）。
    没有匹配时按等级从低到高取前 6 个，保证永远有东西可讲。"""
    rows = vocab_rows()
    text = _read_lesson(lesson)
    hit = [r for r in rows if r["词汇"] in text]
    if len(hit) < 4:
        hit = rows[:8]
    return hit


def _read_lesson(lesson):
    """按课文名找 data/ 下的同名文件；找不到就把 data/ 里所有 txt 拼起来当语料。"""
    for name in os.listdir(weekpath.DATA_DIR) if os.path.isdir(weekpath.DATA_DIR) else []:
        if name.endswith(".txt") and (lesson and lesson in name):
            return _read(weekpath.data_path(name))
    return "".join(_read(weekpath.data_path(n))
                   for n in ("愚公移山.txt", "等级标准节选.txt"))


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def _level_stats(rows):
    """词汇等级分布：一眼看出这篇课文对哪一级学生偏难。"""
    stat = {}
    for r in rows:
        stat[r["HSK等级"]] = stat.get(r["HSK等级"], 0) + 1
    return "、".join("%s级 %d 个" % (k, v) for k, v in sorted(stat.items(), key=lambda x: x[0]))


def _idioms(rows):
    return [r["词汇"] for r in rows if r.get("备注") and "成语" in r["备注"]] or \
           [r["词汇"] for r in rows if r.get("词性") in ("成语", "名词短语", "动词短语")]


def teaching_points(lesson):
    rows = lesson_vocab(lesson)
    idioms = _idioms(rows)
    return ("**核心词汇（%d 个）**：%s\n\n"
            "**等级分布**：%s —— %s\n\n"
            "**成语与文化点**：%s\n\n"
            "**难点预判**：书面语与成语的语体差异最大，学生常“看得懂、用不出”，"
            "因此每个成语都要配一个可替换的现代口语例句。") % (
        len(rows), "、".join(r["词汇"] for r in rows),
        _level_stats(rows),
        "对 HSK 四至五级学生可讲，六级的成语只作认读、不要求产出",
        "、".join(idioms) if idioms else "本课以词汇为主，成语点较少")


def objectives(lesson):
    return ("1. 认读并正确书写本课 %d 个核心词汇，其中成语 %d 个达到“能认能说”；\n"
            "2. 能用“把”字句和“连……都……”复述课文关键情节；\n"
            "3. 能就“愚公愚不愚”用 3 句话表达并支撑自己的观点；\n"
            "4. 文化目标：说出“愚公移山”在现代汉语中的引申义与使用场合。") % (
        len(lesson_vocab(lesson)), len(_idioms(lesson_vocab(lesson))))


def plan_framework(lesson):
    rows = lesson_vocab(lesson)
    words = [r["词汇"] for r in rows]
    out = []
    for i, (stage, note) in enumerate(STAGES):
        focus = words[i % len(words)] if words else "本课核心词"
        out.append("- **%s** %s；本环节抓手：`%s`" % (stage, note, focus))
    return "\n".join(out)


# 按词性给不同的填空句——同一句模板套三个词会出三道一模一样的题，学生一眼看穿
BLANK_TPL = {
    "介词": "他____课本放在桌子上，就出门跑步去了。",
    "助词": "他____作业写完了才去吃饭。",
    "名词": "他家的____三代人都住在这条老街上。",
    "动词": "我们____了很久，最后决定这个周末去博物馆。",
    "形容词": "听到这个消息，他非常____，一晚上没睡着。",
    "成语": "老师用“____”这个故事告诉我们：有恒心就没有做不成的事。",
    "动词短语": "他们每天____，终于在山脚下开出了一条路。",
    "名词短语": "从春天到冬天，____，他们一直没有停下手里的活。",
}


def exercises(lesson, n=3):
    """三道练习：选词填空 / 成语释义 / 观点表达。答案由生词表释义生成，可核验。"""
    rows = lesson_vocab(lesson)
    picked = []
    for r in rows:  # 优先挑词性互不相同的三个词，避免三道题一个样
        if r.get("词性") not in {p.get("词性") for p in picked}:
            picked.append(r)
        if len(picked) == 3:
            break
    if len(picked) < 3:
        picked = (picked + rows)[:3]
    picked = picked or [{"词汇": "坚持", "释义": "坚决保持不放弃", "HSK等级": "4", "词性": "动词"}]
    blanks = []
    for r in picked:
        pos = (r.get("词性") or "").strip()
        tpl = BLANK_TPL.get(pos, "请用“____”造一个完整的句子，并说明它在句中的成分。")
        if "____" not in tpl:
            tpl = tpl.replace("“____”", "“____”")
        blanks.append("（HSK %s · %s）%s" % (r["HSK等级"], pos or "词语", tpl))
    answers = [r["词汇"] + "——" + r["释义"] for r in picked]
    idioms = _idioms(rows)[:2] or ["愚公移山"]
    return [
        {"type": "选词填空（用本课词汇填空并说明理由）",
         "stem": "\n".join(blanks),
         "answer": "参考答案：" + "；".join(answers)},
        {"type": "成语释义与造句",
         "stem": "请解释下列成语的意思，并各造一个句子：%s" % "、".join(idioms),
         "answer": "评分要点：释义准确（1 分）+ 句子语法正确（1 分）+ 语境得体（1 分）"},
        {"type": "观点表达（80 字）",
         "stem": "有人认为愚公很傻，搬山不如搬家。你怎么看？请用本课至少 2 个词汇写 80 字。",
         "answer": "评分要点：立场清楚 / 用上 2 个本课词汇 / 有一个支撑理由 / 字数达标"},
    ]


def lesson_plan(lesson, evidence=""):
    """返回四段式备课方案（Markdown）。evidence 是 RAG 检索到的原文片段，
    透传进"依据"里——这样页面上就能看出"哪一句来自教材、哪一句是模型说的"。"""
    ev = ("\n\n> **教材依据（RAG 命中）**\n> " + evidence.replace("\n", "\n> ")) if evidence else ""
    return ("## 一、教学要点\n%s\n\n## 二、教学目标\n%s\n\n## 三、教案框架\n%s\n\n"
            "## 四、课堂练习\n%s%s") % (
        teaching_points(lesson), objectives(lesson), plan_framework(lesson),
        "\n\n".join("**%d. %s**\n%s\n_%s_" % (i, e["type"], e["stem"], e["answer"])
                    for i, e in enumerate(exercises(lesson), 1)),
        ev)


# ---------------- 批改：规则先出证据，模型再出点评 ----------------

ORAL_WORDS = ["挺", "蛮", "超级", "然后", "就", "特别特别", "反正", "啥", "咋", "搞"]
CONNECTIVES = ["因为", "所以", "但是", "虽然", "如果", "因此", "首先", "其次", "最后", "而且"]


def grade_essay(text, lesson=""):
    """结构化批改：每个维度都给「证据」而不是只给分数——教师能复核，学生知道改哪里。"""
    t = (text or "").strip()
    sents = [s for s in re.split(r"[。！？!?]", t) if s.strip()]
    words = [r["词汇"] for r in lesson_vocab(lesson)]
    used = [w for w in words if w in t]
    hits_oral = [w for w in ORAL_WORDS if w in t]
    hits_conn = [w for w in CONNECTIVES if w in t]
    punct_ok = t.count("，") + t.count("。") >= max(1, len(sents) // 2)
    avg_len = round(len(t) / max(1, len(sents)), 1)

    dims = []
    dims.append(("本课词汇覆盖", "%d/%d" % (len(used), len(words)),
                 "未用到的词：" + ("、".join(w for w in words if w not in t) or "无"),
                 min(30, 10 + 5 * len(used))))
    dims.append(("句子完整度", "%d 句 / 平均 %.1f 字" % (len(sents), avg_len),
                 "平均句长偏短，建议用“因为……所以……”合并短句" if avg_len < 12 else "句长合适",
                 min(25, 15 + len(sents))))
    dims.append(("衔接与结构", "%d 个连接词" % len(hits_conn),
                 "已有：" + ("、".join(hits_conn) or "无") + "；建议至少用 2 个连接词分层",
                 min(20, 8 + 3 * len(hits_conn))))
    dims.append(("语体得体", "%d 处口语词" % len(hits_oral),
                 "书面作文中建议替换：" + ("、".join(hits_oral) or "无"),
                 20 if not hits_oral else max(10, 20 - 2 * len(hits_oral))))
    dims.append(("标点", "合格" if punct_ok else "偏少", "逗号句号数量与句子数不匹配" if not punct_ok else "标点使用正常",
                 5 if punct_ok else 2))
    total = sum(d[3] for d in dims)
    return {"total": total, "dims": dims, "used": used, "missing": [w for w in words if w not in t],
            "suggest": _suggest(used, hits_conn, hits_oral, avg_len)}


def _suggest(used, conn, oral, avg_len):
    out = []
    if len(used) < 2:
        out.append("至少用上 2 个本课词汇，批改时会重点看这一点。")
    if len(conn) < 2:
        out.append("加两个连接词（因为/但是/因此），段落层次立刻清楚。")
    if oral:
        out.append("把口语词换掉：挺→相当，然后…就→接着，啥→什么。")
    if avg_len < 12:
        out.append("句子太碎，试着把两句合成一句。")
    return out or ["已达标，可以进入下一步：请同学互评并复述一遍。"]


if __name__ == "__main__":
    print(lesson_plan("愚公移山"))
