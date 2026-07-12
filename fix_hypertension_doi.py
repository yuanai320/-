# -*- coding: utf-8 -*-
"""把《中国高血压防治指南(2018年修订版)》改为权威中文原版出处。
原库里用的是英文 reprint 版（Journal of Geriatric Cardiology, DOI 10.11909/...）。
中文原版发表于《心脑血管病防治》2019;19(1):1-45，DOI 10.3969/j.issn.1007-5410.2019.01.002
（中国 DOI 官网 chinadoi.cn 权威记录），更便于中文账号查原文。仅更新该条，其余不动。
"""
import json

PATH = "literature.json"
d = json.load(open(PATH, encoding="utf-8"))
lit = d["literature"]

target = None
for x in lit:
    if x.get("id") == "L1854":
        target = x
        break

assert target, "L1854 未找到"

target["journal"] = "心脑血管病防治"
target["year"] = 2019
target["volume"] = "19(1)"
target["doi"] = "10.3969/j.issn.1007-5410.2019.01.002"
target["channel"] = ("《心脑血管病防治》2019;19(1):1-45（中文原版全文，中国 DOI 官网可查）"
                     "；英文全文本 reprint 见 Journal of Geriatric Cardiology 2019;16(3):014，"
                     "PMID: 31080465")
# verified 保持 True，key_points / tags / authors 不变
assert target["verified"] is True

json.dump(d, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("已更新 L1854 ->", target["title"])
print("  journal:", target["journal"], target.get("volume"), target["year"])
print("  doi:", target["doi"])
