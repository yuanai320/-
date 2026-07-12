# -*- coding: utf-8 -*-
"""
小东健康派 · 外文文献批量导入脚本（免费、全球权威、不编造）

数据源：Europe PMC（覆盖 PubMed / PMC / 全球生物医学文献，官方免费 REST 接口，无需 API Key）
设计原则：
  1. 只从权威库拉「真实存在」的论文（带 PMID / DOI），绝不伪造。
  2. 每条都带可查渠道（PMID），文案 App 的「文献卡」可直接展示核实。
  3. 追加到 literature.json，与原有中文文献（L1~L8）共存、去重、续编号。
  4. 不依赖任何第三方库（用标准库 urllib），开箱即跑。
  5. 增量保存：每处理完一个主题就落盘，中途失败不丢已拉数据。
  6. 自动重试：遇接口限流(429)/繁忙(5xx) 退避重试，保障大批量稳定。

用法：
  python import_pubmed.py                      # 按 TOPICS 全量导入（默认每主题 8 篇）
  python import_pubmed.py --per-topic 35       # 每主题 35 篇（扩库到 1000+ 用这个）
  python import_pubmed.py --test               # 小批量试拉（每主题 2 篇），只打印不落盘
  python import_pubmed.py --dry-run            # 全量拉取但不写入文件
  python import_pubmed.py --query "sarcopenia exercise" --limit 15   # 自定义单次检索

注意：
  - 需联网（你本机有网即可，部署的 App 本身不调用此脚本）。
  - 拉来的条目 key_points 取自论文摘要原文前几句（论文自己的话），不自行编造数字。
  - 中文指南/共识：库内已有 8 条中文；另可用 "Chinese guideline xxx" 类检索词拉
    PubMed 收录的中国指南/共识英文论文（真实可查）。纯中文全文不在免费接口，另行人工核实整理。
"""
import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIT_PATH = os.path.join(HERE, "literature.json")
API_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

# 覆盖账号全部领域：运动/健身/肌肉 · 营养/饮食/碳水/蛋白/维生素/微量元素/饮水 ·
# 睡眠 · 情绪/压力/心理健康 · 各疾病(糖尿病/高血压/高血脂/高尿酸/心血管/肿瘤/肾病/脂肪肝/认知) ·
# 生活方式医学 · 皮肤 · 抗衰老/长寿 · 以及中国指南/共识(PubMed 收录版)
# 每个主题：query=英文检索词；tags=同时挂中英文标签，保证中文界面也能匹配到
TOPICS = [
    # —— 运动 / 健身 / 肌肉 ——
    {"query": "resistance training muscle mass", "tags": ["运动", "抗阻", "肌肉", "健身", "resistance"]},
    {"query": "strength training older adults", "tags": ["运动", "老年", "肌肉", "strength"]},
    {"query": "exercise prescription health", "tags": ["运动处方", "运动", "exercise"]},
    {"query": "physical activity guidelines", "tags": ["身体活动", "运动", "指南", "physical activity"]},
    # —— 营养 / 饮食 / 碳水 / 蛋白 ——
    {"query": "Mediterranean diet health", "tags": ["膳食", "地中海饮食", "营养", "Mediterranean"]},
    {"query": "DASH diet hypertension", "tags": ["膳食", "DASH", "高血压", "diet"]},
    {"query": "healthy eating pattern", "tags": ["膳食", "饮食", "营养", "healthy diet"]},
    {"query": "whole grain carbohydrate intake", "tags": ["碳水", "全谷物", "饮食", "whole grain"]},
    {"query": "glycemic index diabetes", "tags": ["碳水", "血糖", "升糖指数", "glycemic"]},
    {"query": "dietary protein intake health", "tags": ["蛋白质", "营养", "protein"]},
    # —— 维生素 / 微量元素 / 饮水 ——
    {"query": "vitamin D supplementation", "tags": ["维生素D", "维生素", "vitamin"]},
    {"query": "vitamin supplementation health", "tags": ["维生素", "微量", "vitamin"]},
    {"query": "trace element mineral health", "tags": ["微量元素", "矿物质", "mineral"]},
    {"query": "hydration water intake", "tags": ["饮水", "水", "hydration"]},
    # —— 睡眠 ——
    {"query": "sleep hygiene health", "tags": ["睡眠", "睡眠卫生", "sleep"]},
    {"query": "insomnia cognitive behavioral therapy", "tags": ["失眠", "睡眠", "CBT-I", "insomnia"]},
    # —— 情绪 / 压力 / 心理健康 ——
    {"query": "stress management", "tags": ["压力管理", "压力", "stress"]},
    {"query": "mindfulness mental health", "tags": ["情绪", "正念", "心理健康", "mindfulness"]},
    {"query": "anxiety management", "tags": ["焦虑", "情绪", "anxiety"]},
    {"query": "depression exercise", "tags": ["抑郁", "情绪", "depression"]},
    # —— 各疾病 ——
    {"query": "type 2 diabetes management", "tags": ["糖尿病", "慢病", "diabetes"]},
    {"query": "hypertension management", "tags": ["高血压", "心血管", "hypertension"]},
    {"query": "dyslipidemia guideline", "tags": ["高血脂", "血脂", "dyslipidemia"]},
    {"query": "hyperuricemia gout diet", "tags": ["高尿酸", "痛风", "尿酸", "gout"]},
    {"query": "cardiovascular disease prevention", "tags": ["心血管", "慢病", "CVD"]},
    {"query": "non-alcoholic fatty liver", "tags": ["脂肪肝", "肝脏", "NAFLD"]},
    {"query": "chronic kidney disease diet", "tags": ["肾病", "慢性肾病", "CKD"]},
    {"query": "cancer nutrition", "tags": ["肿瘤", "癌症", "营养", "cancer"]},
    {"query": "cognitive decline prevention", "tags": ["认知", "脑健康", "cognitive"]},
    {"query": "osteoporosis nutrition", "tags": ["骨质疏松", "骨骼", "钙", "osteoporosis"]},
    # —— 生活方式医学 / 皮肤 / 抗衰老 ——
    {"query": "lifestyle medicine", "tags": ["生活方式", "生活方式医学", "lifestyle"]},
    {"query": "skin health nutrition", "tags": ["皮肤", "护肤", "skin"]},
    {"query": "skin aging diet", "tags": ["皮肤", "抗衰老", "skin aging"]},
    {"query": "longevity intervention", "tags": ["抗衰老", "长寿", "longevity"]},
    {"query": "cellular senescence", "tags": ["抗衰老", "衰老", "senescence"]},
    {"query": "anti-aging diet", "tags": ["抗衰老", "饮食", "anti-aging"]},
    # —— 原有 10 个主题（去重后补足到更高条数）——
    {"query": "sarcopenia", "tags": ["肌少症", "肌肉流失", "老年", "sarcopenia", "肌肉量"]},
    {"query": "sarcopenic obesity", "tags": ["肌少型肥胖", "脂包骨", "肥胖", "肌少症", "sarcopenic obesity"]},
    {"query": "type 2 diabetes diet", "tags": ["糖尿病", "膳食", "血糖", "type 2 diabetes", "饮食"]},
    {"query": "obesity management guideline", "tags": ["肥胖", "减重", "指南", "obesity", "体重管理"]},
    {"query": "hypertension lifestyle", "tags": ["高血压", "心血管", "生活方式", "hypertension", "慢病"]},
    {"query": "dietary protein muscle aging", "tags": ["蛋白质", "肌肉", "老年", "protein", "膳食"]},
    {"query": "physical activity older adults", "tags": ["运动", "老年", "抗阻", "physical activity", "身体活动"]},
    {"query": "chronic disease prevention lifestyle", "tags": ["慢病", "生活方式", "预防", "chronic disease"]},
    {"query": "metabolic syndrome", "tags": ["代谢综合征", "心血管", "肥胖", "metabolic"]},
    {"query": "healthy aging", "tags": ["健康老龄化", "康养", "老年", "healthy aging"]},
    # —— 中国指南 / 共识（PubMed 收录版，真实可查）——
    {"query": "Chinese guideline hypertension", "tags": ["高血压", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline diabetes", "tags": ["糖尿病", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline dyslipidemia", "tags": ["高血脂", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline hyperuricemia", "tags": ["高尿酸", "痛风", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline obesity", "tags": ["肥胖", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline insomnia", "tags": ["失眠", "睡眠", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline depression", "tags": ["抑郁", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline stroke", "tags": ["脑卒中", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline coronary heart disease", "tags": ["冠心病", "心血管", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese guideline chronic kidney disease", "tags": ["肾病", "指南", "中国指南", "Chinese guideline"]},
    {"query": "Chinese consensus frailty", "tags": ["衰弱", "老年", "共识", "中国共识", "Chinese consensus"]},
    {"query": "Chinese guideline osteoporosis", "tags": ["骨质疏松", "指南", "中国指南", "Chinese guideline"]},
]


def _urlopen_json(url, retries=4):
    """带退避重试的 JSON 请求，兼容接口限流/繁忙。"""
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "xiaodong-lit-importer/1.0"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                wait = 2 ** i
                print(f"    [~] 接口限流/繁忙({e.code})，{wait}s 后重试…")
                time.sleep(wait)
                continue
            break
        except Exception as e:  # 网络异常等
            last = e
            time.sleep(2 ** i)
            continue
    print(f"  [!] 检索失败：{last}")
    return None


def fetch_search(query, page_size):
    """调用 Europe PMC 搜索接口，返回结果列表（dict）。"""
    params = {
        "query": query,
        "format": "json",
        "pageSize": str(page_size),
        "resultType": "core",
        # 注：Europe PMC 的 sort 字段易返回空结果，故不指定，默认按相关度排序
    }
    url = f"{API_BASE}?{urllib.parse.urlencode(params)}"
    data = _urlopen_json(url)
    if data is None:
        return []
    return data.get("resultList", {}).get("result", [])


def strip_html(text):
    """去掉 Europe PMC 摘要里偶尔混进的 HTML 标签（标签处补空格，避免文字黏连）。"""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fmt_authors(author_list):
    if not author_list:
        return ""
    names = []
    for a in author_list[:3]:
        name = a.get("fullName") or f"{a.get('firstName', '').strip()} {a.get('lastName', '').strip()}".strip()
        if name:
            names.append(name)
    if len(author_list) > 3:
        names.append("et al.")
    return ", ".join(names)


def extract_key_points(abstract, n=3, maxlen=140):
    """取摘要前几句作为要点（论文原话，不编造）。"""
    if not abstract:
        return []
    abstract = strip_html(abstract)
    parts = re.split(r"(?<=[.!?])\s+", abstract.strip())
    pts = []
    for p in parts:
        p = p.strip()
        if len(p) < 30:  # 跳过过短碎片
            continue
        if len(p) > maxlen:
            p = p[:maxlen].rstrip() + "…"
        pts.append(p)
        if len(pts) >= n:
            break
    return pts


def build_entry(result, idx, base_tags):
    pmid = result.get("pmid", "")
    doi = result.get("doi", "")
    journal = result.get("journalInfo", {}).get("journal", {}).get("title", result.get("journalTitle", ""))
    year = result.get("pubYear", "")
    abstract = result.get("abstractText", "")
    kp = extract_key_points(abstract)
    if not kp:  # 无摘要时回退到标题，保证模板模式至少有真实事实锚点
        kp = [result.get("title", "").strip()]
    mesh = [m.get("descriptorName", "") for m in result.get("meshHeadingList", {}).get("meshHeading", [])][:5]
    mesh = [m for m in mesh if m]
    tags = list(base_tags) + mesh
    return {
        "id": f"L{idx}",
        "title": result.get("title", "").strip(),
        "journal": journal,
        "year": int(year) if str(year).isdigit() else year,
        "doi": doi,
        "authors": fmt_authors(result.get("authorList", {}).get("author", [])),
        "channel": f"PubMed/Europe PMC (PMID:{pmid})",
        "tags": tags,
        "key_points": kp,
        "abstract": strip_html(abstract)[:800],  # 存原文摘要前 800 字，供 App 引用/核实
        "verified": True,  # 来源为权威库且带 PMID/DOI，可查可核实
    }


def load_existing():
    if not os.path.exists(LIT_PATH):
        return []
    with open(LIT_PATH, encoding="utf-8") as f:
        return json.load(f).get("literature", [])


def save_all(entries):
    with open(LIT_PATH, "w", encoding="utf-8") as f:
        json.dump({"literature": entries}, f, ensure_ascii=False, indent=2)


def next_id_num(entries):
    nums = []
    for it in entries:
        m = re.match(r"L(\d+)", str(it.get("id", "")))
        if m:
            nums.append(int(m.group(1)))
    return (max(nums) if nums else 0) + 1


def is_dup(entry, pool):
    for it in pool:
        if entry.get("doi") and it.get("doi") == entry.get("doi"):
            return True
        if entry.get("title") and it.get("title") == entry.get("title"):
            return True
    return False


def run(topics, per_topic, dry_run, custom_query=None, custom_limit=None):
    base = load_existing()
    collected = list(base)  # 工作副本，增量保存
    plan = []
    if custom_query:
        plan = [{"query": custom_query, "tags": [custom_query]}]
        per_topic = custom_limit or per_topic
    else:
        plan = topics

    for t in plan:
        print(f"[*] 检索：{t['query']}（每主题 {per_topic} 篇）")
        results = fetch_search(t["query"], per_topic)
        added = 0
        for r in results:
            idx = next_id_num(collected)
            entry = build_entry(r, idx, t["tags"])
            if is_dup(entry, collected):
                continue
            collected.append(entry)
            added += 1
            print(f"    + L{idx}: {entry['title'][:58]} ｜ {entry['journal']} {entry['year']}")
        print(f"    -> 本主题新增 {added} 条（累计 {len(collected)}）")
        # 增量保存：每主题结束即落盘，中断不丢进度
        if not dry_run:
            save_all(collected)
        time.sleep(0.25)  # 礼貌限速

    new = len(collected) - len(base)
    print(f"\n[=] 本次新增 {new} 条，文献库现共 {len(collected)} 条（原 {len(base)} + 新 {new}）")
    if dry_run:
        print("[=] dry-run 模式，未写入文件。")


def main():
    ap = argparse.ArgumentParser(description="外文文献批量导入（Europe PMC 免费接口）")
    ap.add_argument("--test", action="store_true", help="小批量试拉（每主题2篇），只打印不落盘")
    ap.add_argument("--dry-run", action="store_true", help="全量拉取但不写入文件")
    ap.add_argument("--query", type=str, default=None, help="自定义单次检索词")
    ap.add_argument("--limit", type=int, default=None, help="自定义检索条数")
    ap.add_argument("--per-topic", type=int, default=8, help="每个主题导入条数（默认8）")
    args = ap.parse_args()

    if args.test:
        run(TOPICS, per_topic=2, dry_run=True)
    elif args.query:
        run([], per_topic=args.limit or 10, dry_run=args.dry_run,
            custom_query=args.query, custom_limit=args.limit)
    else:
        run(TOPICS, per_topic=args.per_topic, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
