# -*- coding: utf-8 -*-
"""小东健康派·文案生成器 核心逻辑（不依赖 streamlit，便于测试）。
保证「不编造」：所有事实点仅来自 literature.json；模板模式只拼装，不生成新数据。"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

# 来自运营手册 6.1 的禁词红线（节选高频项，可继续扩充）
FORBIDDEN_WORDS = [
    "根治", "治愈", "特效", "保证", "最有效", "100%", "神效", "秘方", "包治",
    "立竿见影", "医生都说", "一针见效", "无副作用", "药到病除", "三天见效",
    "永不复发", "神奇", "独家", "权威认证", "国家认证", "祖传", "百分百",
]


def load_literature(path=None):
    """加载文献库；path 可传入用户上传的补充文献。"""
    if path is None:
        path = os.path.join(HERE, "literature.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("literature", [])


def match_literature(query, lit=None, top_k=4):
    """按关键词/主题句匹配相关文献，返回得分最高的前 top_k 条。"""
    if lit is None:
        lit = load_literature()
    q = (query or "").lower()
    # 切词：先按中英文/标点分隔
    raw_tokens = [t for t in re.split(r"[\s,，、;；。.]+", q) if t]
    tokens = []
    for t in raw_tokens:
        tokens.append(t)
        # 中文长词（无空格、无 ASCII 字母/数字）做二元切分，
        # 解决「高血压怎么吃」这类无空格自然语言连写搜不到的问题
        if len(t) >= 3 and not re.search(r"[a-z0-9\s]", t):
            tokens.extend(t[i:i + 2] for i in range(len(t) - 1))
    scored = []
    for item in lit:
        text = " ".join([
            item.get("title", ""),
            item.get("authors", ""),
            " ".join(item.get("tags", [])),
            " ".join(item.get("key_points", [])),
        ]).lower()
        score = 0
        for tok in tokens:
            if len(tok) >= 1 and tok in text:
                score += 1
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: -x[0])
    return [it for _, it in scored[:top_k]]


def build_template_script(query, matched):
    """模板拼装模式（无 API key 时）：只基于真实文献拼结构，绝不编造数据。"""
    lines = []
    lines.append("【钩子】（基于下方真实文献点自拟，勿编造数据）")
    lines.append("  建议用一句反常识/痛点切入，例如：")
    lines.append("  “你以为瘦就等于健康？有一种「脂包骨」正在悄悄偷走你的肌肉。”")
    lines.append("")
    lines.append("【讲道理 · 可用真实事实点】（来自匹配文献，可直接引用，不得自行添加数字）")
    for it in matched:
        for p in it.get("key_points", []):
            lines.append(f"  • {p}")
    lines.append("")
    lines.append("【摆文献】（以下为真实可查文献，发布前请文案组/老师核对）")
    for it in matched:
        status = "已核实" if it.get("verified") else "待核实"
        lines.append(
            f"  • 《{it.get('title','')}》{it.get('journal','')} {it.get('year','')}"
            f" | DOI:{it.get('doi','—')} | 查找：{it.get('channel','')} | {status}"
        )
    lines.append("")
    lines.append("【怎么做】（围绕「饮食 / 运动 / 就医」三方向，具体数值遵医嘱或咨询专业人士）")
    lines.append("  • 饮食：保证优质蛋白摄入、规律三餐、参考《中国居民膳食指南（2022）》")
    lines.append("  • 运动：每周≥150 分钟中等强度有氧 + 抗阻训练（尤其老年人维持肌肉）")
    lines.append("  • 就医：出现疑似症状先到医疗机构明确诊断，不自行用药")
    lines.append("")
    lines.append("【固定引导语】关注小东，用科学过好每一天。")
    lines.append("【片尾免责】本视频为健康科普，非医疗建议，如有不适请咨询执业医师。")
    lines.append("")
    lines.append("⚠️ 本稿由模板基于预置文献库拼装，事实与数字须文案组/老师双审核后方可发布。")
    return "\n".join(lines)


def check_forbidden(text):
    """扫描禁词，返回命中列表。"""
    if not text:
        return []
    hits = []
    for w in FORBIDDEN_WORDS:
        if w in text:
            hits.append(w)
    return hits


def literature_cards(matched):
    """返回文献卡表格数据（含表头）。"""
    rows = [["题名", "期刊", "年", "DOI", "查找渠道", "状态"]]
    for it in matched:
        rows.append([
            it.get("title", ""),
            it.get("journal", ""),
            str(it.get("year", "")),
            it.get("doi", "—"),
            it.get("channel", ""),
            "已核实" if it.get("verified") else "待核实",
        ])
    return rows


def merge_uploaded_literature(base_lit, uploaded_list):
    """合并用户上传的补充文献（dict list）。"""
    if not uploaded_list:
        return base_lit
    return base_lit + uploaded_list
