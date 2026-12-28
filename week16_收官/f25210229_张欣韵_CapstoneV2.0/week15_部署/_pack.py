# 打包仓库（含 .git，这样打好的 tag v2.0 跟着一起走）
import os
import zipfile

ROOT = r"C:\Users\zxy\Desktop\f25210229_张欣韵_CapstoneV2.0"
OUT = os.path.join(os.path.dirname(ROOT), "f25210229_张欣韵_CapstoneV2.0.zip")
SKIP = {"__pycache__", ".cache", "chroma_db", ".venv"}
n = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if fn == ".env" or fn.endswith(".pyc") or fn.startswith("~$"):
                continue
            full = os.path.join(dirpath, fn)
            z.write(full, os.path.relpath(full, os.path.dirname(ROOT)))
            n += 1
print(OUT, "文件数", n, "大小", round(os.path.getsize(OUT) / 1024 / 1024, 2), "MB")
