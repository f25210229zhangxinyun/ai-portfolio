# 华文小助手 v2.0 · 命令行自检入口（不依赖网页、不依赖大模型也能跑完）
#
# 运行：  python main.py
#
# 用途：
#   1) 老师/助教接手仓库后，一条命令就能证明"这套东西真的能跑"；
#   2) 期末演示断网、Ollama 没启动时，也能展示备课方案、检索证据与批改结果；
#   3) 顺带把三级引擎状态打印出来，一眼看出当前走的是哪一级。
#
# 这里只调 week16_收官/kit.py 与 offline_engine.py，不重复实现任何逻辑。
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import weekpath  # noqa: E402  跨周导入 + .env 加载

weekpath.load_env()

import kit             # noqa: E402
import offline_engine  # noqa: E402

LINE = "=" * 68
LESSON = "愚公移山"


def head(title):
    print("\n" + LINE + "\n" + title + "\n" + LINE)


def main():
    print("华文小助手 v2.0 ｜ 国际中文备课 Agent ｜ 命令行自检")
    print("课程：407P1122 人工智能在学习环境中的应用与实践 · Capstone v2.0")
    print("学号：f25210229　姓名：张欣韵")

    head("① 引擎状态（三级兜底）")
    h = kit.health()
    print("本地 Ollama ：%s（模型 %s）" % ("就绪" if h["local"] else "未就绪", h["model"]))
    print("云端 API   ：%s" % ("已配密钥" if h["cloud"] else "未配密钥"))
    print("向量检索   ：%s" % ("就绪（%s）" % h["embed"] if h["local"] else "退化为 TF-IDF"))
    print("说明：本地不通走云端，云端不通走 offline_engine（教材规则引擎），保证有输出。")

    head("② 离线备课方案（教材规则引擎，纯标准库，断网可用）")
    print(offline_engine.lesson_plan(LESSON))

    head("③ RAG 检索证据（带出处与相似度，可指回教材原文）")
    q = "HSK 四级需要掌握多少词汇和语法点"
    hits, mode = kit.evidence(q, k=3)
    print("查询：%s" % q)
    print("检索模式：%s" % mode)
    for i, x in enumerate(hits, 1):
        print("%d. [%s] 相似度 %.2f" % (i, x["source"], float(x.get("score", 0))))
        print("   " + x["text"].replace("\n", " ")[:150] + "…")

    head("④ 作文批改（规则出证据，模型只做点评）")
    essay = ("我觉得愚公不傻。因为他有一个目标，就是让子孙后代出门不用绕路。"
             "然后他就一直挖山，虽然别人都笑他，但是他没放弃。最后山真的被搬走了。")
    g = offline_engine.grade_essay(essay, LESSON)
    print("作文：%s" % essay)
    print("总分：%d / 100" % g["total"])
    for name, value, ev, score in g["dims"]:
        print("  - %s：%s（%d 分）｜证据：%s" % (name, value, score, ev))
    print("修改建议：")
    for s in g["suggest"]:
        print("  · " + s)

    head("⑤ 下一步")
    print("网页版：python -m streamlit run app.py   （或双击 run.bat）")
    print("五个页签：备课工坊 / 出题与批改 / 工具调用 / 课堂小游戏 / 伦理自查")
    print("演示视频：docs/演示视频_2分钟.mp4")
    print("项目报告：项目报告.md（含 AI 使用披露段）")


if __name__ == "__main__":
    main()
