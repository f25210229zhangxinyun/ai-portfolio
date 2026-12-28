# -*- coding: utf-8 -*-
"""W9 当堂交付：跑 3 条真实调用轨迹并把全过程落盘。

与 tool_agent.py 的循环同构（SYS / parse_calls / TOOLS 直接复用），
差别只在于把每一轮的 原始问句、模型原始输出、解析结果、工具返回值、
最终回答 全部记录下来 —— 这就是讲义第 4 步要的「调用轨迹」。

用法（在骨架目录的 week09_工具调用 下运行）：
    python w9_trace.py
输出：
    week09_工具调用/调用轨迹.md   （人看）
    week09_工具调用/调用轨迹.json （机读）
"""
import os
import sys
import json
import datetime

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SK)
sys.path.insert(0, os.path.join(SK, "week09_工具调用"))

import tool_agent as T  # noqa: E402

OUT_MD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "调用轨迹.md")
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "调用轨迹.json")

QUERIES = [
    ("轨迹1 · 复合问句",
     "请依次查询两件事：1. '把'字的 HSK 等级是多少？2. 现在的时间是多少？"),
    ("轨迹2 · 单元算术",
     "帮我算一下 35*24 等于多少"),
    ("轨迹3 · 双工具复合",
     "'商量'是 HSK 几级？另外 128/4 等于多少？"),
]


def trace_one(user_msg, max_calls=2):
    """与 T.run 同构的手写循环，额外保留每一步的现场证据。"""
    rec = {
        "question": user_msg,
        "model": T.MODEL,
        "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
        "started_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "rounds": [],
        "final_answer": None,
    }
    msgs = [{"role": "system", "content": T.SYS}, {"role": "user", "content": user_msg}]
    for i in range(1, max_calls + 1):
        txt = T.get_client().chat.completions.create(
            model=T.MODEL, messages=msgs).choices[0].message.content
        calls = [c for c in T.parse_calls(txt)
                 if isinstance(c.get("tool"), str) and c.get("tool") in T.TOOLS]
        rnd = {"round": i, "raw_output": txt, "parsed_calls": calls, "executions": []}
        if not calls:
            rnd["note"] = "模型未请求工具，直接作答（循环结束）"
            rec["rounds"].append(rnd)
            rec["final_answer"] = txt
            return rec
        results = []
        for call in calls:
            args = call.get("args") or []
            if not isinstance(args, list):
                out = "工具参数格式错误：%r" % (args,)
            else:
                try:
                    out = T.TOOLS[call["tool"]](*args)
                except Exception as e:
                    out = "工具执行失败：%s" % e
            rnd["executions"].append({"tool": call["tool"], "args": args, "return": out})
            results.append("%s%r → %s" % (call["tool"], args, out))
        rec["rounds"].append(rnd)
        msgs += [{"role": "assistant", "content": txt},
                 {"role": "user", "content": "工具返回：%s。请据此作答。" % "；".join(results)}]
    # 到上限强制收口
    txt = T.get_client().chat.completions.create(
        model=T.MODEL, messages=msgs).choices[0].message.content
    rec["rounds"].append({"round": "force-close",
                          "raw_output": txt,
                          "note": "达到 max_calls 上限，强制收口再生成一次"})
    rec["final_answer"] = txt
    return rec


def render_md(records, meta):
    lines = []
    lines.append("# W9 工具调用轨迹记录\n")
    lines.append("> 课程：第 9 周「智能体原理：让 AI 决定下一步做什么」当堂交付\n")
    lines.append("> 生成时间：%s\n" % meta["generated_at"])
    lines.append("> 模型：`%s`　端点：`%s`\n" % (meta["model"], meta["base_url"]))
    lines.append("> 循环：SYS 提示词要求模型只输出一行 JSON → `parse_calls` 容错解析 → "
                 "执行 → 结果回喂 → 模型再作生成，`max_calls=2` 兜底\n")
    for idx, (title, rec) in enumerate(records, 1):
        lines.append("\n---\n")
        lines.append("## %s\n" % title)
        lines.append("**① 原始问句**\n")
        lines.append("```\n%s\n```\n" % rec["question"])
        for rnd in rec["rounds"]:
            if rnd.get("round") == "force-close":
                lines.append("**④ 达到 max_calls 上限，强制收口输出**\n")
                lines.append("```\n%s\n```\n" % rnd["raw_output"])
                continue
            lines.append("**② 第 %s 轮 · 模型原始输出**（未做任何加工）\n" % rnd["round"])
            lines.append("```\n%s\n```\n" % rnd["raw_output"])
            if rnd.get("note"):
                lines.append("> %s\n" % rnd["note"])
            if rnd["parsed_calls"]:
                lines.append("**解析结果**：%s\n" %
                             json.dumps(rnd["parsed_calls"], ensure_ascii=False))
            for ex in rnd["executions"]:
                lines.append("**③ 工具返回值**：`%s(%s)` → `%s`\n" %
                             (ex["tool"], ", ".join(repr(a) for a in ex["args"]), ex["return"]))
        lines.append("**④ 最终回答**\n")
        lines.append("```\n%s\n```\n" % rec["final_answer"])
    return "\n".join(lines)


def main():
    records = []
    for title, q in QUERIES:
        print("\n" + "=" * 70)
        print(title, "|", q)
        rec = trace_one(q)
        records.append((title, rec))
        for rnd in rec["rounds"]:
            if rnd.get("raw_output"):
                print("  raw:", rnd["raw_output"].replace("\n", " | ")[:200])
            for ex in rnd.get("executions", []):
                print("   ->", ex["tool"], ex["args"], "=>", ex["return"])
        print("  final:", (rec["final_answer"] or "").replace("\n", " ")[:200])

    meta = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "model": T.MODEL,
        "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
    }
    md = render_md(records, meta)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "records": [{"title": t, **r} for t, r in records]},
                  f, ensure_ascii=False, indent=2)
    print("\n写出：", OUT_MD)
    print("写出：", OUT_JSON)


if __name__ == "__main__":
    main()
