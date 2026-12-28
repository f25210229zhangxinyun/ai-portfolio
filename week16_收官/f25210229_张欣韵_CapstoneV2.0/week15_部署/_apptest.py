# 页面级自检（Streamlit AppTest）：不开浏览器也能验证五个页签点得动、不抛异常
# 用法：python _apptest.py        全量（含模型调用，约 1–2 分钟）
#       python _apptest.py fast   只测离线路径（不调模型，约 3 秒）
import sys

from streamlit.testing.v1 import AppTest

FAST = "fast" in sys.argv


def report(name, at):
    errs = [str(e.value) for e in at.exception]
    print(("✅ %-16s" % name) + ("无异常" if not errs else "异常：" + " | ".join(errs)[:400]))
    return not errs


ok = True
at = AppTest.from_file("app.py", default_timeout=900)
at.run()
ok &= report("初始加载", at)

# ① 备课：离线引擎（秒出）
at.button(key="btn_offline").click().run()
ok &= report("备课·离线", at)
print("   方案字数：", len(at.session_state["plan"]["md"]))

# ② 出题与批改
at.button(key="btn_ex").click().run()
ok &= report("出题", at)
print("   题目数：", len(at.session_state.get("ex", [])))

if not FAST:
    at.button(key="btn_grade").click().run()
    ok &= report("批改（含模型评语）", at)
    print("   总分：", at.session_state["grade"]["total"])

    # ③ 工具调用
    at.text_input(key="btn_tool") if False else None
    at.button(key="btn_tool").click().run()
    ok &= report("工具调用", at)
    print("   调用次数：", len(at.session_state.get("tl", {}).get("calls", [])))

    # ① 备课：真跑四步（最慢）
    at.button(key="btn_plan").click().run()
    ok &= report("备课·本地模型", at)
    print("   步数：", len(at.session_state["plan"]["steps"]))

    # ⑤ 伦理自查三项
    at.button(key="btn_hall").click().run()
    ok &= report("幻觉对照", at)
    at.button(key="btn_inj").click().run()
    ok &= report("注入实验", at)
    at.button(key="btn_audit").click().run()
    ok &= report("密钥自查", at)

print("\n总体：", "全部通过" if ok else "有异常，见上")
sys.exit(0 if ok else 1)
