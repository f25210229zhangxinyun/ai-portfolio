# 用 dulwich（纯 Python 实现的 git）在本地建仓库、提交、打 tag v2.0
# 为什么不用 git 命令：这台机器没装 git，期末要交的是"仓库里有 v2.0 这个 tag"，
# 用纯 Python 也能生成完全标准的 .git 目录，装好 git 的机器上 `git tag` 一样能看到。
import os

from dulwich import porcelain
from dulwich.repo import Repo

ROOT = r"C:\Users\zxy\Desktop\f25210229_张欣韵_CapstoneV2.0"
SKIP_DIRS = {".git", "__pycache__", ".cache", "chroma_db", ".venv"}
AUTHOR = b"Zhang Xinyun <f25210229@users.noreply.github.com>"
MSG = ("Capstone v2.0 收官提交：华文小助手（国际中文备课 Agent）\n\n"
       "整合 W7 RAG 检索、W9 工具调用、W10 MCP、W11 多步规划、W13 低代码小游戏、\n"
       "W14 多模态、W15 部署、W16 收官；三级引擎兜底（本地 Ollama → 云端 API → 教材规则引擎）。\n").encode("utf-8")


def walk():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn == ".env" or fn.endswith(".pyc") or fn.startswith("~$"):
                continue
            full = os.path.join(dirpath, fn)
            out.append(os.path.relpath(full, ROOT).replace("\\", "/"))
    return sorted(out)


def main():
    repo = Repo.init(ROOT, mkdir=False)
    files = walk()
    print("待提交文件数：", len(files))
    porcelain.add(repo, paths=files)
    commit_id = porcelain.commit(repo, message=MSG, author=AUTHOR, committer=AUTHOR)
    print("commit：", commit_id.decode())

    porcelain.tag_create(repo, "v2.0", message=b"Capstone v2.0 final: huawen assistant",
                         annotated=True, author=AUTHOR)
    repo = Repo(ROOT)
    print("head：", repo.head().decode())
    print("tags：", sorted(t.decode() for t in repo.get_refs() if t.startswith(b"refs/tags/")))
    print("tag 指向：", repo[b"refs/tags/v2.0"].id.decode() if b"refs/tags/v2.0" in repo.get_refs() else "无")
    print("分支名：", repo.refs.subkeys(b"refs/heads/"))


if __name__ == "__main__":
    main()
