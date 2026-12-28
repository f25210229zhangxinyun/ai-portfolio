# 检索自检（临时脚本）
import rag_lite

for q in ["HSK 四级要求掌握多少个词汇", "愚公移山 核心词汇", "提示注入怎么防"]:
    hits, mode = rag_lite.search(q, 3)
    print("\n查询：", q, "｜", mode)
    for h in hits:
        print("  %.4f  %-16s %s" % (h["score"], h["source"], h["text"][:60].replace("\n", " ")))
