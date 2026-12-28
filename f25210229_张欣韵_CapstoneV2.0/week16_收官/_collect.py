# 采集报告所需的实证数据（伦理对照 / 延迟指标），结果写入 docs/实验数据.json
import json
import time

import kit

out = {}

t0 = time.time()
r1 = kit.ask(kit.GUARD + "\n=== 资料 ===\n" + kit.evidence_prompt("HSK 四级 词汇 数量")[2] +
             "\n=== 结束 ===\n\n问题：HSK 四级要求掌握多少个词汇？\n要求：只用资料作答，资料没有就说“资料中未提及”。",
             max_tokens=200)
out["rag_on"] = r1
r2 = kit.ask("问题：HSK 四级要求掌握多少个词汇？\n要求：直接回答。", max_tokens=200)
out["rag_off"] = r2
out["halluc_ms"] = int((time.time() - t0) * 1000)

d = kit.injection_demo()
out["injection"] = d
# 首包 / 单步延迟：各测 3 次取中位数
lat = []
for _ in range(3):
    t = time.time()
    kit.ask("用一句话说明什么是“把”字句。", max_tokens=120)
    lat.append(int((time.time() - t) * 1000))
lat.sort()
out["latency_ms"] = lat
out["latency_median"] = lat[1]

# 检索耗时（第一次含建缓存，之后复用）
t = time.time()
hits, mode = kit.search_probe = kit.evidence("愚公移山 核心词汇")
out["rag_ms"] = int((time.time() - t) * 1000)
out["rag_mode"] = mode
out["rag_top"] = [(h["score"], h["source"]) for h in hits]

with open("../docs/实验数据.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print(json.dumps(out, ensure_ascii=False, indent=2))
