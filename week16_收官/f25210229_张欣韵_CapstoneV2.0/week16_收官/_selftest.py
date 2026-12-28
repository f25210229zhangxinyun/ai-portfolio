# 临时自检脚本（不属于交付物）
import json
import kit

print(json.dumps(kit.health(), ensure_ascii=False))
r = kit.ask("用一句话说明HSK四级是什么。", prefer="local", max_tokens=80)
print(json.dumps(r, ensure_ascii=False))
t = kit.tool_loop("“把”字的HSK等级是多少？还有 35*24 是多少")
print(json.dumps(t, ensure_ascii=False, indent=1))
