# 把真机截帧合成 2 分钟演示视频（中文字幕烧进画面），并打包仓库 zip
# 用法：python _make_video.py
import os
import subprocess
import zipfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\zxy\Desktop\f25210229_张欣韵_CapstoneV2.0"
SHOT = os.path.join(ROOT, "docs", "screenshots")
if not os.path.isdir(SHOT):          # 截图偶尔落在 docs/ 根下，自动兼容
    SHOT = os.path.join(ROOT, "docs")
OUT = os.path.join(ROOT, "docs", "演示视频_2分钟.mp4")
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FF = imageio_ffmpeg.get_ffmpeg_exe()
TMP = os.path.join(os.environ["TEMP"], "capslide")
os.makedirs(TMP, exist_ok=True)

SEG = [
    ("01_首屏.png", 11, "华文小助手 v2.0 ｜ 给国际中文教师用的备课 Agent"),
    ("02_生成中.png", 6, "输入课文 → 检索教材 → 本地模型四步规划"),
    ("03_备课方案.png", 18, "教学要点 / 目标 / 教案 / 练习 ｜ 系统核对：3级1·4级3·5级3·6级4"),
    ("04_检索证据.png", 14, "每段带出处与相似度，可指回教材原文——检索到的，不是编的"),
    ("05_批改.png", 16, "出题 + 批改：五维证据（覆盖 / 句长 / 连接词 / 口语 / 标点）"),
    ("06_工具调用.png", 12, "工具调用由代码执行：“把”= HSK 3 级，来自生词表"),
    ("07_小游戏.png", 10, "课堂小游戏：课文讲完当堂收尾"),
    ("08_伦理自查.png", 22, "伦理自查：开/关 RAG 幻觉对照 + 注入三层实测"),
]


def caption(img_path, text, out_path):
    """字幕直接画进图：省掉 ffmpeg 的中文字体参数，跨机器最不容易翻车。"""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    bar_h = int(h * 0.115)
    draw = ImageDraw.Draw(im, "RGBA")
    draw.rectangle([0, h - bar_h, w, h], fill=(12, 18, 26, 175))
    size = int(bar_h * 0.42)
    font = ImageFont.truetype(FONT_PATH, size)
    tw = draw.textlength(text, font=font)
    while tw > w * 0.92 and size > 18:   # 字幕太长就缩字号，别让它出画
        size -= 2
        font = ImageFont.truetype(FONT_PATH, size)
        tw = draw.textlength(text, font=font)
    draw.text(((w - tw) / 2, h - bar_h + (bar_h - size * 1.35) / 2), text,
              font=font, fill=(255, 255, 255))
    im.save(out_path)
    return out_path


inputs, chains, labels = [], [], []
for i, (name, dur, cap) in enumerate(SEG):
    src = os.path.join(SHOT, name)
    assert os.path.exists(src), src
    slide = caption(src, cap, os.path.join(TMP, "slide_%d.png" % i))
    inputs += ["-loop", "1", "-t", str(dur), "-i", slide]
    chains.append("[{i}:v]scale=1600:1000:force_original_aspect_ratio=decrease,"
                  "pad=1600:1000:(ow-iw)/2:(oh-ih)/2:color=white,fps=25,"
                  "format=yuv420p[v{i}]".format(i=i))
    labels.append("[v%d]" % i)

filter_complex = ";".join(chains) + ";" + "".join(labels) + \
                 "concat=n=%d:v=1:a=0[out]" % len(SEG)

cmd = [FF, "-y"] + inputs + ["-filter_complex", filter_complex, "-map", "[out]",
                             "-r", "25", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "26", "-pix_fmt", "yuv420p", OUT]
print("ffmpeg 合成中…")
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
if r.returncode != 0:
    print("ffmpeg 失败：", (r.stderr or "")[-1200:])
    raise SystemExit(1)
print("视频：", OUT, round(os.path.getsize(OUT) / 1024 / 1024, 2), "MB")

zip_path = os.path.join(os.path.dirname(ROOT), "f25210229_张欣韵_CapstoneV2.0.zip")
skip = {"__pycache__", ".cache", "chroma_db", ".venv"}
print("打包中…")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for fn in filenames:
            if fn == ".env" or fn.endswith(".pyc"):
                continue
            full = os.path.join(dirpath, fn)
            z.write(full, os.path.relpath(full, os.path.dirname(ROOT)))
print("压缩包：", zip_path, round(os.path.getsize(zip_path) / 1024 / 1024, 2), "MB")
