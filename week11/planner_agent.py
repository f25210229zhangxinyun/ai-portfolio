# W11 多步备课智能体（Plan‑then‑Execute）【作业2已增加计划审阅 + 输出备课单】
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402
weekpath.load_env()
from llm import LLM  # noqa: E402
from rag_qa import retrieve  # noqa: E402

llm = LLM()

PLAN_PROMPT = "把《%s》的备课拆成 4 个有序步骤：定教学要点 / 写教学目标 / 出教案框架 / 配 3 道练习。只输出步骤列表。"


def planner_agent(lesson, retriever=None, auto_confirm=False, prefer="local"):
    """备课智能体。retriever 传 None 时自动用 W7 的知识库。
    prefer 透传给 LLM（W15 页面的"本地优先/云端优先"靠它生效）。"""
    plan = llm.ask(PLAN_PROMPT % lesson, prefer=prefer)
    steps = [s.strip(" 0123456789.、") for s in plan.splitlines() if s.strip()]

    # ====================== 作业2新增：计划审阅环节 ======================
    print("\n=======【已生成备课计划，请审阅】=======")
    for idx, step_item in enumerate(steps, 1):
        print(f"{idx}. {step_item}")
    print("======================================")

    if not auto_confirm:
        input("检查计划是否可行，按回车键确认开始执行；Ctrl+C 退出程序：")
    # ====================================================================

    ctx = retrieve(lesson) if retriever is None else "\n".join(
        d.page_content for d in retriever.invoke(lesson))
    outputs = []
    for step in steps:
        out = llm.ask("资料：\n%s\n\n按步骤执行：%s" % (ctx, step), prefer=prefer)
        outputs.append("【%s】\n%s" % (step, out))
        if not auto_confirm:
            print("[待人工确认] %s\n%s\n---" % (step, out))

    full_doc = "\n\n".join(outputs)
    print("\n\n=========== 备课单输出 ===========")
    print(full_doc)
    print("==================================")
    with open("备课单.md", "w", encoding="utf-8") as f:
        f.write(f"# 《{lesson}》备课单\n\n")
        f.write(full_doc)

    return full_doc


if __name__ == "__main__":
    lesson = " ".join(sys.argv[1:]) or "愚公移山"
    prefer_arg = "local"
    if "--cloud" in sys.argv:
        prefer_arg = "cloud"
    planner_agent(lesson, prefer=prefer_arg)
