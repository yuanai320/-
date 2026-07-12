# -*- coding: utf-8 -*-
"""自测核心逻辑：文献加载 / 匹配 / 模板拼装 / 禁词自检。不依赖 streamlit / API。"""
from core import load_literature, match_literature, build_template_script, check_forbidden, literature_cards

print("=== 1. 文献库加载 ===")
lit = load_literature()
print("文献总数:", len(lit))
assert len(lit) >= 5

print("\n=== 2. 关键词匹配（肌少型肥胖）===")
m = match_literature("肌少型肥胖 脂包骨 老年人肌肉流失")
print("匹配到:", [x["title"] for x in m])
assert len(m) > 0

print("\n=== 3. 模板拼装（无 Key 模式）===")
script = build_template_script("肌少型肥胖", m)
print(script[:600], "...")
assert "待人工核实" in script or "双审核" in script

print("\n=== 4. 禁词自检 ===")
hits = check_forbidden("这个秘方能根治糖尿病，保证100%有效")
print("命中禁词:", hits)
assert "根治" in hits and "100%" in hits

print("\n=== 5. 文献卡 ===")
cards = literature_cards(m)
print("表头:", cards[0])
print("首行:", cards[1])
assert cards[0][0] == "题名"

print("\n✅ 全部自测通过")
