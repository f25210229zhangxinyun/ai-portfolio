# 演示视频取帧脚本：用系统 Edge（无头）驱动真实运行的 Streamlit 页面截帧
# 产物：docs/screenshots/01..07.png（1440×900，2 倍分辨率）
import os
import time

from playwright.sync_api import sync_playwright

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
URL = "http://localhost:8503"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)


def shot(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path)
    print("✅", name, os.path.getsize(path) // 1024, "KB")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EDGE, headless=True,
                                args=["--disable-features=Translate", "--hide-scrollbars"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    page.goto(URL, wait_until="load", timeout=60000)
    # Streamlit 先画骨架、再水合控件：等按钮真的出现再截图，否则拍到一排灰块
    page.get_by_role("button", name="生成备课方案").wait_for(state="visible", timeout=90000)
    page.wait_for_timeout(2500)
    shot(page, "01_首屏.png")

    # ① 备课：点生成，等模型四步跑完
    page.get_by_role("button", name="生成备课方案").click()
    page.wait_for_timeout(1000)
    shot(page, "02_生成中.png")
    page.get_by_text("四、课堂练习").or_(page.get_by_text("配 3 道练习")).first.wait_for(timeout=180000)
    page.wait_for_timeout(1500)
    shot(page, "03_备课方案.png")

    # 展开检索证据
    page.get_by_text("检索证据（RAG 命中片段与相似度，可核验）").click()
    page.wait_for_timeout(800)
    shot(page, "04_检索证据.png")

    # ② 出题与批改
    page.get_by_role("tab", name="② 出题与批改").click()
    page.wait_for_timeout(600)
    page.get_by_role("button", name="按词表出题").click()
    page.wait_for_timeout(800)
    page.get_by_role("button", name="开始批改").click()
    page.get_by_text("总分").first.wait_for(timeout=120000)
    page.wait_for_timeout(1200)
    shot(page, "05_批改.png")

    # ③ 工具调用
    page.get_by_role("tab", name="③ 工具调用").click()
    page.wait_for_timeout(600)
    page.get_by_role("button", name="运行").click()
    page.get_by_text("最终回答").first.wait_for(timeout=120000)
    page.wait_for_timeout(800)
    shot(page, "06_工具调用.png")

    # ④ 小游戏
    page.get_by_role("tab", name="④ 课堂小游戏").click()
    page.wait_for_timeout(2500)
    shot(page, "07_小游戏.png")

    # ⑤ 伦理自查：注入实验三栏
    page.get_by_role("tab", name="⑤ 伦理自查").click()
    page.wait_for_timeout(600)
    page.get_by_role("button", name="跑注入实验").click()
    page.get_by_text("资料清洗 + 输出校验").first.wait_for(timeout=180000)
    page.wait_for_timeout(1200)
    page.get_by_role("button", name="对照运行").click()
    page.wait_for_timeout(1500)
    page.screenshot(path=os.path.join(OUT, "08_伦理自查.png"), full_page=True)
    print("✅ 08_伦理自查.png")

    browser.close()
print("done")
