#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《中国慢性肾脏病营养治疗临床实践指南（2021版）》作为 L1858 加入 literature.json。

DOI 经三家权威源核验真实：
- 湖北图书馆(hbdlib.cn)：doi 10.3760/cma.j.cn112137-20201211-03338
- medlive 指南库(guide.medlive.cn/22857)：中华医学杂志.2021.101(8):539-559
- 中华医学杂志官网(cmab.yiigle.com)：全文 HTML
期刊：中华医学杂志 2021;101(8):539-559
制定：中国医师协会肾脏内科医师分会 + 中国中西医结合学会肾脏疾病专业委员会营养治疗指南专家协作组（陈香美院士牵头）
"""
import json
import os

BASE = "/sandbox/workspace/outputs/xiaodong_generator"
PATH = os.path.join(BASE, "literature.json")

with open(PATH, "r", encoding="utf-8") as f:
    data = json.load(f)  # 先校验整库 JSON 合法

lit = data["literature"]
print("追加前条目数:", len(lit))

# 防重复：若已存在同 DOI 则跳过
for it in lit:
    if it.get("doi") == "10.3760/cma.j.cn112137-20201211-03338":
        print("该 DOI 已存在，跳过。")
        raise SystemExit

new_entry = {
    "id": "L1858",
    "title": "中国慢性肾脏病营养治疗临床实践指南（2021版）",
    "journal": "中华医学杂志",
    "year": 2021,
    "volume": "101(8)",
    "doi": "10.3760/cma.j.cn112137-20201211-03338",
    "authors": "中国医师协会肾脏内科医师分会；中国中西医结合学会肾脏疾病专业委员会营养治疗指南专家协作组（陈香美院士牵头）",
    "channel": "中华医学期刊全文库 yiigle.com / 中华医学杂志官网全文 cmab.yiigle.com（中华医学杂志 2021;101(8):539-559）",
    "tags": [
        "慢性肾脏病",
        "CKD",
        "肾脏",
        "营养",
        "指南",
        "中国指南",
        "蛋白质",
        "饮食",
        "eGFR"
    ],
    "key_points": [
        "我国慢性肾脏病早期、透析前、血液透析、腹膜透析及肾移植受者的营养治疗权威推荐",
        "强调蛋白质摄入量随肾功能分期个体化调整，是「CKD 患者怎么吃」的核心循证依据",
        "涵盖能量、钠磷钾钙及维生素的精细化管理，指导临床与科普营养干预"
    ],
    "verified": True
}

lit.append(new_entry)
data["literature"] = lit

with open(PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("追加后条目数:", len(lit))
print("L1858 已写入，title=", new_entry["title"])
