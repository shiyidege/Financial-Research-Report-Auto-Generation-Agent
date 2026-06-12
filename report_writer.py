# -*- coding: utf-8 -*-
"""
report_writer.py
核心撰写逻辑:
1. 整合财务数据(financial_data) + 联网研究结果(research_agent)
2. 分章节调用 DeepSeek 生成中文研报正文
3. 返回一个 dict,包含各章节标题与正文(Markdown风格文本,后续转LaTeX)

设计原则: 所有数字类陈述都来自 financial_data 模块采集的真实数据(通过
prompt中的"真实数据"部分提供给模型),DeepSeek 只负责行文组织、分析推理与
表达,不允许自己编造数字。
"""

from openai import OpenAI

from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from financial_data import dataframe_to_markdown


def get_client() -> OpenAI:
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def _chat(prompt: str, system: str = None, temperature: float = 0.4) -> str:
    client = get_client()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=messages,
        temperature=temperature,
    )
    return resp.choices[0].message.content or ""


WRITER_SYSTEM_PROMPT = (
    "你是一名顶尖投行的资深行业研究分析师,文笔专业、逻辑严密,擅长撰写券商风格的"
    "公司深度研究报告。你的写作要求:\n"
    "1. 只能基于用户提供的【真实数据】和【研究资料】进行分析,不允许编造未提供的数字;\n"
    "2. 如果某项数据未提供,请用定性描述代替,不要瞎编具体数值;\n"
    "3. 语言专业、客观,避免空洞的套话;\n"
    "4. 输出格式为纯文本段落,可以使用少量的 Markdown 加粗(**文字**)突出关键词,"
    "但不要使用一级/二级标题(标题由程序统一处理),不要输出表格;\n"
    "5. 每个章节正文控制在300-500字左右,语言精炼。"
)


def build_data_summary(profile: dict, statements: dict) -> str:
    """把财务数据整理成一段可读的文本,供后续各章节复用作为'真实数据'依据"""
    lines = []
    lines.append(f"公司名称: {profile.get('long_name')}")
    lines.append(f"股票代码: {profile.get('ticker')}")
    lines.append(f"所属行业: {profile.get('sector')} / {profile.get('industry')}")
    lines.append(f"当前股价: {profile.get('current_price')} {profile.get('currency')}")
    lines.append(f"总市值: {profile.get('market_cap')}")
    lines.append(f"市盈率(TTM): {profile.get('pe_ratio')}")
    lines.append(f"预期市盈率: {profile.get('forward_pe')}")
    lines.append(f"市净率: {profile.get('pb_ratio')}")
    lines.append(f"毛利率: {profile.get('gross_margins')}")
    lines.append(f"净利率: {profile.get('profit_margins')}")
    lines.append(f"营收同比增速: {profile.get('revenue_growth')}")
    lines.append(f"净利润同比增速: {profile.get('earnings_growth')}")
    lines.append(f"52周最高价: {profile.get('fifty_two_week_high')}")
    lines.append(f"52周最低价: {profile.get('fifty_two_week_low')}")
    lines.append(f"分析师目标均价: {profile.get('target_mean_price')}")
    lines.append(f"分析师综合评级: {profile.get('recommendation_key')}")
    lines.append(f"员工人数: {profile.get('employees')}")
    lines.append("")
    lines.append("公司简介(英文原文):")
    lines.append(profile.get("summary", "")[:1500])
    lines.append("")
    lines.append("近年利润表(单位:百万美元):")
    lines.append(dataframe_to_markdown(statements.get("income_stmt"), max_cols=4))
    lines.append("")
    lines.append("近年资产负债表(节选,单位:百万美元):")
    lines.append(dataframe_to_markdown(statements.get("balance_sheet"), max_cols=4, max_rows=10))
    lines.append("")
    lines.append("近年现金流量表(节选,单位:百万美元):")
    lines.append(dataframe_to_markdown(statements.get("cashflow"), max_cols=4, max_rows=10))

    return "\n".join(lines)


def write_executive_summary(company_name: str, data_summary: str, research_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'核心摘要'章节。\n\n"
        f"【真实数据】\n{data_summary}\n\n"
        f"【行业与竞品研究资料】\n{research_summary}\n\n"
        "要求: 用3-4个要点(每点一段,不用编号符号,用自然段落即可)概括公司当前的"
        "财务状况、核心竞争力、行业地位以及值得关注的风险点。整体定位为给机构投资者"
        "看的'一页纸摘要'。"
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def write_company_overview(company_name: str, data_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'公司概况'章节。\n\n"
        f"【真实数据】\n{data_summary}\n\n"
        "要求: 介绍公司的主营业务、所属行业地位、商业模式特点,以及当前的市场表现"
        "(市值、估值水平)。基于提供的英文公司简介进行翻译总结和提炼,不要逐字翻译。"
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def write_business_analysis(company_name: str, research_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'核心产品与业务分析'章节。\n\n"
        f"【研究资料(来自网络搜索)】\n{research_summary}\n\n"
        "要求: 重点介绍公司近期发布的核心产品/技术、其在产业链中的定位,"
        "以及这些产品/业务进展对公司未来增长的意义。如果研究资料中提到了具体的"
        "产品名称、技术规格、发布时间,请准确引用。"
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def write_financial_analysis(company_name: str, data_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'财务表现分析'章节。\n\n"
        f"【真实数据】\n{data_summary}\n\n"
        "要求: 基于提供的利润表、资产负债表、现金流量表数据,分析公司近年营收、"
        "净利润、毛利率、净利率的变化趋势,以及资产负债结构和现金流状况。"
        "本章节配有营收净利润趋势图和毛利率净利率趋势图,撰写时可以适当呼应"
        "'如图所示'这类表述,但不要描述图表的具体视觉样式。"
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def write_competitive_landscape(company_name: str, research_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'行业竞争格局与主要竞品分析'章节。\n\n"
        f"【研究资料(来自网络搜索)】\n{research_summary}\n\n"
        "要求: 介绍该公司所在赛道的主要竞争对手,对比各自的产品策略、市场份额、"
        "技术路线差异,以及{company_name}相对竞品的优势与潜在挑战。请引用研究资料中"
        "提到的具体竞品公司名称和产品。".format(company_name=company_name)
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def write_valuation_and_risk(company_name: str, data_summary: str, research_summary: str) -> str:
    prompt = (
        f"请为【{company_name}】撰写研报的'估值水平与风险提示'章节。\n\n"
        f"【真实数据】\n{data_summary}\n\n"
        f"【行业与竞品研究资料】\n{research_summary}\n\n"
        "要求: 第一段分析当前估值水平(PE/PB/分析师目标价)是否合理;"
        "第二段列出3-4项主要风险因素(如行业周期、竞争加剧、政策监管、供应链等),"
        "用自然段落连续表达,不要用编号列表。最后请加一句免责声明:"
        "'本报告基于公开信息与AI辅助分析生成,仅供参考,不构成任何投资建议。'"
    )
    return _chat(prompt, system=WRITER_SYSTEM_PROMPT)


def generate_report_title_and_view(company_name: str, profile: dict, research_summary: str) -> dict:
    """生成报告标题、副标题与投资观点标签(如'增持'/'中性'等,仅作展示用)"""
    prompt = (
        f"公司: {company_name}\n"
        f"分析师综合评级原始数据: {profile.get('recommendation_key')}\n"
        f"研究资料摘要: {research_summary[:800]}\n\n"
        "请用JSON格式返回以下三个字段(不要输出任何其他文字,不要用markdown代码块):\n"
        '{"subtitle": "一句话副标题,概括本期研报核心观点,15-25字",'
        '"rating": "投资观点标签,从[买入/增持/中性/减持/观望]中选择一个",'
        '"rating_reason": "支撑该观点的一句话理由,20字以内"}'
    )
    raw = _chat(prompt, system="你是专业的研报标题生成助手,严格按JSON格式输出。", temperature=0.5)

    import json
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]
    try:
        return json.loads(raw)
    except Exception:
        return {"subtitle": f"{company_name}深度研究报告", "rating": "中性", "rating_reason": "数据解析失败"}
