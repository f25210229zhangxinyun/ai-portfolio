# W7+ 轻量 RAG 检索器（Capstone v2.0 使用）
# 设计取舍：W7 的 rag_qa.py 依赖 langchain + chromadb，装齐要 500MB 且首次建库要
# 下载 embedding 模型。Capstone 要在「任何一台同学电脑上照着 README 就能跑起来」，
# 所以这里做了一份**只有标准库 + requests** 的检索器：
#   主路径：Ollama 的 nomic-embed-text 向量检索（语义近，本地算，数据不出本机）
#   兜底：字符二元组 TF-IDF 余弦（连 Ollama 都没装也能检索，保证演示不空转）
# 两个路径返回同一种结构，上层无需关心用的是哪条。
#
# 依赖：pip install requests（其余为标准库）
import os
import re
import sys
import csv
import json
import math
import hashlib
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402  数据路径 + 加载 .env

EMB_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
OLLAMA = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
CACHE = weekpath.root_path(".cache", "embeddings.json")

_cache = None
_chunks = None


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def _split_keep_lines(block, limit=400):
    """按行累加到 limit 附近再切——不能按字数硬切：
    等级标准是表格，"中等 四级 116/724 300/1200 1000/3245 76/286" 这一行
    被拦腰截断就永远检索不到，学生问"四级多少个词"只能得到"资料中未提及"。"""
    out, buf = [], ""
    for line in block.split("\n"):
        if len(buf) + len(line) + 1 > limit and buf:
            out.append(buf.strip())
            buf = line
        else:
            buf = (buf + "\n" + line) if buf else line
    if buf.strip():
        out.append(buf.strip())
    return out


ROW = re.compile(r"^(初等|中等|高等|总计)\s+(\S+)\s+(\d+(?:/\d+)?)\s+(\d+(?:/\d+)?)\s+"
                 r"(\d+(?:/\d+)?)\s+(\d+(?:/\d+)?)\s*$")


def _table_statements(raw):
    """表格转述索引：等级标准的核心是一张量化指标表，直接按行切块时
    “中等 四级 116/724 300/1200 1000/3245 76/286”这种行几乎是纯数字，
    向量模型抓不住语义，学生问“四级要多少词汇”就检索不到。
    所以把每行改写成一句人话再入库——表格照样保留，多一份可检索的白话版。"""
    out = []
    for line in raw.split("\n"):
        m = ROW.match(line.strip())
        if not m:
            continue
        stage, level, syl, han, voc, gra = m.groups()

        def fmt(v):
            if "/" in v:
                new, all_ = v.split("/")
                return "本级新增 %s、累计 %s" % (new, all_)
            return "本级 %s" % v

        lv = level.replace("—", "至")
        out.append({
            "source": "等级标准节选.txt#指标表",
            "text": ("《国际中文教育中文水平等级标准》量化指标：HSK %s（%s），"
                     "音节 %s，汉字 %s，词汇 %s，语法点 %s。"
                     % (lv, "高等" if stage == "高等" else stage, fmt(syl), fmt(han), fmt(voc), fmt(gra))),
        })
    return out


def load_chunks():
    """把 data/ 下的教学材料切成片段。每段带来源，页面上要能指回原文（可核验）。"""
    global _chunks
    if _chunks is not None:
        return _chunks
    chunks = []
    for name in ("愚公移山.txt", "等级标准节选.txt"):
        raw = _read(weekpath.data_path(name))
        if not raw:
            continue
        blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
        for i, b in enumerate(blocks, 1):
            for piece in _split_keep_lines(b):
                if len(piece) >= 20:
                    chunks.append({"source": "%s#段%d" % (name, i), "text": piece})
        if name == "等级标准节选.txt":
            chunks.extend(_table_statements(raw))
    # 生词表按 10 行一组打包，作为「词汇等级」证据块
    vocab_path = weekpath.data_path("生词表.csv")
    rows = list(csv.DictReader(open(vocab_path, encoding="utf-8"))) if os.path.exists(vocab_path) else []
    for i in range(0, len(rows), 10):
        group = rows[i:i + 10]
        text = "；".join("%s（HSK%s，%s）" % (r["词汇"], r["HSK等级"], r["释义"]) for r in group)
        chunks.append({"source": "生词表.csv#组%d" % (i // 10 + 1), "text": "生词表： " + text})
    _chunks = chunks
    return chunks


# ---------------- 主路径：本地向量检索 ----------------

def _load_cache():
    global _cache
    if _cache is None:
        try:
            with open(CACHE, encoding="utf-8") as f:
                _cache = json.load(f)
        except Exception:
            _cache = {}
    return _cache


def _save_cache():
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump(_cache, f)
    except Exception:
        pass


def _embed_one(text):
    key = hashlib.sha1((EMB_MODEL + text).encode("utf-8")).hexdigest()
    c = _load_cache()
    if key in c:
        return c[key]
    body = json.dumps({"model": EMB_MODEL, "prompt": text}).encode("utf-8")
    req = urllib.request.Request(OLLAMA + "/api/embeddings", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        vec = json.loads(r.read().decode("utf-8"))["embedding"]
    c[key] = vec
    _save_cache()
    return vec


def _cos(a, b):
    s = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return s / (na * nb) if na and nb else 0.0


def _search_vector(query, k):
    qv = _embed_one(query)
    scored = [(round(_cos(qv, _embed_one(c["text"])), 4), c) for c in load_chunks()]
    scored.sort(key=lambda x: -x[0])
    return scored[:k]


def _search_hybrid(query, k, w_vec=0.7):
    """向量分 + 字面分加权。为什么要混：向量擅长"意思相近"，但遇到
    "四级""3245"这种数字与级别名会飘——只用向量时问"四级要多少词汇"，
    命中的是讲"愚公移山"的段落。字面分把含关键字的块拉回来。
    两个分都先除以各自最大值归一，再按 0.7 / 0.3 加权。"""
    docs = load_chunks()
    qv = _embed_one(query)
    vec = [_cos(qv, _embed_one(c["text"])) for c in docs]
    lit = [_tfidf_scores(query, docs)[i] for i in range(len(docs))]
    mv, ml = max(vec) or 1, max(lit) or 1
    mixed = [w_vec * vec[i] / mv + (1 - w_vec) * lit[i] / ml for i in range(len(docs))]
    order = sorted(range(len(docs)), key=lambda i: -mixed[i])[:k]
    return [(round(mixed[i], 4), docs[i]) for i in order]


def _tfidf_scores(query, docs):
    df = {}
    for c in docs:
        for g in set(_bigrams(c["text"])):
            df[g] = df.get(g, 0) + 1
    n = len(docs) or 1
    qg = {}

    def vec(text):
        counts = {}
        for g in _bigrams(text):
            counts[g] = counts.get(g, 0) + 1
        return {g: cnt * math.log((n + 1) / (df.get(g, 0) + 1)) for g, cnt in counts.items()}

    qv = vec(query)
    out = []
    for c in docs:
        dv = vec(c["text"])
        num = sum(qv.get(g, 0) * dv.get(g, 0) for g in set(qv) & set(dv))
        na = math.sqrt(sum(v * v for v in qv.values()))
        nb = math.sqrt(sum(v * v for v in dv.values()))
        out.append(num / (na * nb) if (na and nb and num) else 0.0)
    return out


# ---------------- 字面分（TF-IDF 余弦，纯标准库） ----------------

def _bigrams(text):
    t = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", text)
    return [t[i:i + 2] for i in range(len(t) - 1)] or [t]


def _search_tfidf(query, k):
    """纯字面检索：Ollama 没装时它就是主路径。"""
    docs = load_chunks()
    scores = _tfidf_scores(query, docs)
    order = sorted(range(len(docs)), key=lambda i: -scores[i])[:k]
    return [(round(scores[i], 4), docs[i]) for i in order if scores[i] > 0], "tfidf"


def search(query, k=3):
    """返回 (命中列表, 模式说明)。命中项：{score, source, text}。
    三级：向量+字面混合 → 纯向量 → 纯字面。演示时最怕的不是“不聪明”，是“打不开”。"""
    try:
        hits = _search_hybrid(query, k)
        return [{"score": s, "source": c["source"], "text": c["text"]} for s, c in hits], "hybrid:ollama+tfidf"
    except Exception as e1:
        try:
            hits = _search_vector(query, k)
            return [{"score": s, "source": c["source"], "text": c["text"]} for s, c in hits], "vector:ollama"
        except Exception as e2:
            hits, mode = _search_tfidf(query, k)
            return ([{"score": s, "source": c["source"], "text": c["text"]} for s, c in hits],
                    "tfidf（向量不可用：%s）" % type(e1).__name__)


def retrieve_text(query, k=3):
    hits, _mode = search(query, k)
    return "\n".join("[%s] %s" % (h["source"], h["text"]) for h in hits)


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "愚公移山 教学要点"
    hits, mode = search(q, 3)
    print("检索模式：", mode)
    for h in hits:
        print("%.4f  %s\n      %s" % (h["score"], h["source"], h["text"][:80]))
