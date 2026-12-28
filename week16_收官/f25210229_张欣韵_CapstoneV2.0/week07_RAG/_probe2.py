# 检索自检 2：看指标表落在哪个块、打分多少（临时脚本）
import rag_lite

docs = rag_lite.load_chunks()
for i, d in enumerate(docs):
    if "3245" in d["text"]:
        print("索引", i, "|", d["source"], "|", d["text"][:200].replace("\n", " / "))

q = "HSK 四级要求掌握多少个词汇"
scores = rag_lite._tfidf_scores(q, docs)
qv = rag_lite._embed_one(q)
vec = [rag_lite._cos(qv, rag_lite._embed_one(d["text"])) for d in docs]
print("\n总块数", len(docs))
order = sorted(range(len(docs)), key=lambda i: -(0.7 * vec[i] / max(vec) + 0.3 * scores[i] / max(scores)))
for i in order[:5]:
    print("%.4f  vec=%.3f tfidf=%.3f  %s | %s" % (
        0.7 * vec[i] / max(vec) + 0.3 * scores[i] / max(scores), vec[i], scores[i],
        docs[i]["source"], docs[i]["text"][:50].replace("\n", " ")))
