# W15/W16 收官 · 密钥红线自查（提交前必跑）
#
# 期末要求原文：提交前跑 git status 与 git log --all -- .env，两条都要干净。
# 这两条命令查的是"仓库里有没有 .env"，查不出"代码里把密钥写成字符串"。
# 所以本脚本在两条 git 命令之外，再加一层源码扫描：
#   1) 工作区是否有 .env / 密钥文件
#   2) git 历史里是否出现过 .env（有 .git 时才检查；没有 git 就明说没检查）
#   3) 源码里是否硬编码了 sk- 开头的密钥、Bearer 令牌、身份证号、手机号
#   4) .gitignore 是否覆盖 .env
# 用法：python audit_keys.py            只打印报告
#       python audit_keys.py --fix-gitignore   没有 .gitignore 时补一份
import os
import re
import subprocess
import sys

SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "疑似 API Key（sk- 开头）"),
    (re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]{20,}"), "疑似 Bearer 令牌"),
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "疑似手机号"),
    (re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"), "疑似身份证号"),
]
SKIP_DIRS = {".git", "__pycache__", ".cache", "chroma_db", "node_modules", ".venv"}
TEXT_EXT = {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".html", ".js", ".bat", ".sh", ".csv"}


def _walk(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            yield os.path.join(dirpath, fn)


def _git(root, *args):
    try:
        out = subprocess.run(["git"] + list(args), cwd=root, capture_output=True, text=True, timeout=20)
        return out.returncode, (out.stdout or "") + (out.stderr or "")
    except FileNotFoundError:
        return None, "本机未安装 git"
    except Exception as e:
        return None, str(e)


def audit(root=None):
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lines, clean = [], True

    env_files = [p for p in _walk(root) if os.path.basename(p) == ".env"]
    if env_files:
        clean = False
        lines.append("❌ 工作区存在 .env：%s —— 提交前必须移出仓库（保留 .env.example）"
                     % ", ".join(os.path.relpath(p, root) for p in env_files))
    else:
        lines.append("✅ 工作区没有 .env（只保留 .env.example）")

    gi = os.path.join(root, ".gitignore")
    gi_text = open(gi, encoding="utf-8").read() if os.path.exists(gi) else ""
    if ".env" in gi_text:
        lines.append("✅ .gitignore 已排除 .env")
    else:
        clean = False
        lines.append("❌ .gitignore 未排除 .env —— 一旦 git add . 就会把密钥带进历史")

    rc, out = _git(root, "rev-parse", "--is-inside-work-tree")
    if rc is None:
        lines.append("⚠️ 未检查 git 历史：%s（装好 git 后请手工跑 git log --all -- .env）" % out.strip())
    elif rc != 0:
        lines.append("⚠️ 当前目录还不是 git 仓库，暂无历史可查（首次 push 前跑一次即可）")
    else:
        rc2, out2 = _git(root, "log", "--all", "--oneline", "--", ".env")
        if rc2 == 0 and out2.strip():
            clean = False
            lines.append("❌ git 历史中出现过 .env：\n" + out2.strip() +
                         "\n   → 改历史（git filter-repo）或作废该密钥重发，二者择一")
        else:
            lines.append("✅ git 历史中没有 .env 提交记录")
        rc3, out3 = _git(root, "status", "--porcelain")
        if rc3 == 0:
            staged = [l for l in out3.splitlines() if ".env" in l]
            lines.append(("❌ git status 里有 .env 变更：" + str(staged)) if staged
                         else "✅ git status 无 .env 变更")

    hits = []
    for p in _walk(root):
        if os.path.splitext(p)[1].lower() not in TEXT_EXT:
            continue
        if p.endswith(".example") or os.path.basename(p) == ".env.example":
            continue
        try:
            text = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for pat, label in SECRET_PATTERNS:
            for m in pat.finditer(text):
                frag = m.group(0)
                # 文档里说明格式的示例串（如 sk-xxxx、your_key_here）不算泄露
                if set(frag[3:]) <= {"x", "X", "*"} or "xxx" in frag.lower():
                    continue
                hits.append("%s:%s → %s" % (os.path.relpath(p, root),
                                            text[:m.start()].count("\n") + 1, label))
    if hits:
        clean = False
        lines.append("❌ 源码中发现疑似敏感串 %d 处：\n   " % len(hits) + "\n   ".join(hits[:10]))
    else:
        lines.append("✅ 源码中没有硬编码的密钥 / 手机号 / 身份证号")

    lines.append("📌 录屏前还要看一眼屏幕：右下角通知、浏览器标签、终端历史里有没有密钥。")
    verdict = ("红线检查通过，可以提交" if clean
               else "存在红线风险，按上面 ❌ 项整改后再提交")
    return {"clean": clean, "lines": lines, "verdict": verdict}


def _fix_gitignore(root):
    path = os.path.join(root, ".gitignore")
    need = [".env", ".cache/", "chroma_db/", "__pycache__/"]
    text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    add = [n for n in need if n not in text]
    if add:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n" + "\n".join(add) + "\n")
        print("已补充 .gitignore：", "、".join(add))
    else:
        print(".gitignore 已覆盖所需条目")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "--fix-gitignore" in sys.argv:
        _fix_gitignore(root)
    rep = audit(root)
    print("密钥红线自查 · ", root)
    print("-" * 60)
    for l in rep["lines"]:
        print(l)
    print("-" * 60)
    print("结论：", rep["verdict"])
