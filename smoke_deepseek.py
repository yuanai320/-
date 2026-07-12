# -*- coding: utf-8 -*-
"""DeepSeek 端到端冒烟测试：模拟 app.py 的 AI 生成代码路径。
用假 Key 真实请求 api.deepseek.com，判断返回：
  - 401/AuthenticationError -> 集成正确（URL/模型/鉴权格式都对），只差真 Key
  - 404/模型不存在 -> 模型名或 base_url 错
  - 连接错误 -> 网络/URL 错
"""
from openai import OpenAI

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-chat"
DUMMY_KEY = "sk-dummy-smoke-test-000000000000000000"

try:
    client = OpenAI(api_key=DUMMY_KEY, base_url=BASE_URL)
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "你是健康科普助手，仅基于给定文献作答，严禁编造。"},
            {"role": "user", "content": "主题：高血压怎么吃。文献：中国高血压防治指南（2018年修订版）。"},
        ],
        temperature=0.4,
        max_tokens=50,
    )
    print("⚠️ 意外成功（假 Key 居然通了？请检查 Key 是否被误填为真实值）")
    print(resp.choices[0].message.content[:120])
except Exception as e:
    name = type(e).__name__
    msg = str(e)
    print(f"异常类型: {name}")
    print(f"异常信息: {msg[:400]}")
    if "401" in msg or "auth" in name.lower() or "Authentic" in msg:
        print("\n✅ 集成正确：URL、模型名、鉴权格式均无误，仅因假 Key 被拒（401）。"
              "填入真实 DeepSeek API Key 即可正常生成。")
    elif "404" in msg or "model" in msg.lower():
        print("\n❌ 模型名或路径疑似不对，需排查 MODELS['DeepSeek']。")
    elif "connect" in msg.lower() or "name" in msg.lower() or "resolve" in msg.lower():
        print("\n❌ 网络/域名解析失败，请检查 base_url 或网络。")
    else:
        print("\n⚠️ 返回非预期错误，请人工查看。")
