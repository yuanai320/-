# -*- coding: utf-8 -*-
"""小东健康派 · 健康科普文案生成器 (MVP)
- 可选 LLM：填 API Key 走 AI 生成；不填走模板拼装模式（仍真实可查、绝不编造）
- 所有事实仅来自 literature.json（预置已核实文献库）
- 内置禁词自检 + 固定引导语 + 片尾免责 + 双审核提示
"""
import os
import json
import streamlit as st

from core import (
    load_literature, match_literature, build_template_script,
    check_forbidden, literature_cards, merge_uploaded_literature,
)

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

BASE_URLS = {
    "DeepSeek": "https://api.deepseek.com",
    "OpenAI": "https://api.openai.com/v1",
    "Kimi(月之暗面)": "https://api.moonshot.cn/v1",
}
MODELS = {
    "DeepSeek": "deepseek-chat",
    "OpenAI": "gpt-4o-mini",
    "Kimi(月之暗面)": "moonshot-v1-8k",
}

# ── 响应式 CSS（沿用悦检 v3.5 视觉基准）──
CSS = """
<style>
body, .stApp { font-family: "Noto Sans SC", "Microsoft YaHei", sans-serif; }
.main .block-container { max-width: 940px; padding-top: 1.5rem; }
.stTextArea textarea, .stTextInput input { font-size: 16px; }
.stMarkdown { line-height: 1.7; font-size: 17px; }
h1, h2, h3 { font-weight: 700; }
</style>
"""

st.set_page_config(page_title="小东健康派·文案生成器", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

st.title("小东健康派 · 健康科普文案生成器")
st.caption("基于预置「已核实文献库」生成口播稿 ｜ 所有事实须文案组/老师双审核后方可发布")

with st.sidebar:
    st.header("⚙️ 设置")
    # 部署到 Streamlit Cloud 时，可在 Secrets 里设 DEEPSEEK_API_KEY；本地可留空改用下方输入框
    default_key = os.getenv("DEEPSEEK_API_KEY", "") or st.secrets.get("DEEPSEEK_API_KEY", "")
    api_key = st.text_input(
        "DeepSeek API Key（接 DeepSeek）", type="password", value=default_key,
        help="在 https://platform.deepseek.com 注册后，左侧「API Keys」→ 新建，复制填这里。"
             "首充几元可用大半年。不填则走模板拼装模式（仍真实可查、绝不编造）。",
    )
    provider = st.selectbox(
        "模型厂商", list(BASE_URLS.keys()), index=0,
        help="已默认 DeepSeek（中文好、便宜、推荐）。也支持 OpenAI / Kimi。",
    )
    st.info("未填 Key 也能用：模板模式基于真实文献库拼装初稿，绝不编造数据。")
    st.divider()
    st.subheader("📥 上传补充文献（JSON）")
    st.caption("粘贴一条/多条文献（同 literature.json 结构）合并进本次会话，扩充文献库。")
    uploaded = st.file_uploader("选择文献 JSON", type=["json"])
    extra_lit = []
    if uploaded is not None:
        try:
            extra_lit = json.load(uploaded).get("literature", [])
            st.success(f"已载入 {len(extra_lit)} 条补充文献（本次会话）")
        except Exception as e:
            st.error(f"JSON 解析失败：{e}")

# 主区
query = st.text_area(
    "输入主题关键词 或 一句你想做的主题话",
    height=110,
    placeholder="例如：肌少型肥胖、脂包骨、老年人肌肉流失怎么吃怎么练",
)

if st.button("生成文案", type="primary", use_container_width=True):
    if not query.strip():
        st.warning("请先输入主题关键词或一句话。")
        st.stop()

    base_lit = load_literature()
    lit = merge_uploaded_literature(base_lit, extra_lit) if extra_lit else base_lit
    matched = match_literature(query, lit)

    if not matched:
        st.warning("文献库未匹配到相关文献。可在侧边栏上传该主题的真实文献，或换个说法（如加‘肌少症/营养/运动’等词）。")
        st.stop()

    # 文献卡
    st.subheader("📚 匹配到的真实文献（可查可核实）")
    st.table(literature_cards(matched))

    # 生成
    if api_key and OpenAI:
        with st.spinner("AI 正在基于真实文献生成口播稿…"):
            try:
                client = OpenAI(api_key=api_key, base_url=BASE_URLS[provider])
                context = json.dumps(matched, ensure_ascii=False, indent=2)
                sys_prompt = (
                    "你是「小东健康派」健康科普文案助手。仅基于下方【真实文献】生成口播稿，"
                    "严禁编造文献中不存在的数据、研究、机构或 DOI。不得给出诊断意见、不得推荐具体药品或剂量。"
                    "风格：生动有趣 + 科学严谨。结构：钩子 → 讲道理 → 摆文献 → 怎么做。"
                    "文末必须附【文献卡】（题名/期刊/年/DOI/查找渠道）并标注‘本稿事实须人工核实’。"
                )
                user_prompt = (
                    f"主题：{query}\n\n可引用真实文献如下：\n{context}\n\n"
                    "请按上述结构与风格生成口播稿，钩子要有吸引力，讲道理要用文献事实，"
                    "‘怎么做’给饮食/运动/就医三方向通用建议，不自行编造数字。"
                )
                resp = client.chat.completions.create(
                    model=MODELS[provider],
                    messages=[
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.4,
                    max_tokens=1500,
                )
                script = resp.choices[0].message.content
            except Exception as e:
                st.error(f"AI 生成失败（{e}），已自动回退到模板拼装模式：")
                script = build_template_script(query, matched)
    else:
        script = build_template_script(query, matched)

    # 输出
    st.subheader("📝 口播稿")
    st.text_area("文案（可复制）", script, height=420)

    # 合规自检
    hits = check_forbidden(script)
    if hits:
        st.error(f"⚠️ 命中禁词红线：{', '.join(hits)} —— 请修改后再提交审核")
    else:
        st.success("✅ 未命中已知禁词红线")

    st.info("⚠️ 本稿由 AI/模板基于预置文献库生成，事实与数字须文案组 + 老师双审核后方可发布。"
             "固定引导语『关注小东，用科学过好每一天』与片尾免责『本视频为健康科普，非医疗建议，如有不适请咨询执业医师』已内置。")
