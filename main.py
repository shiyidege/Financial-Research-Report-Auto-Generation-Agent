# -*- coding: utf-8 -*-
"""
main.py
交互式入口程序。

运行: python main.py

使用流程:
1. 程序启动后会提示输入公司名称或股票代码(如"英伟达"、"NVDA"、"AMD"、"美光"等)
2. 程序自动:
   - 拉取财务数据(yfinance)
   - 驱动DeepSeek联网研究该公司的产品动态与竞品格局
   - 生成各章节文字内容
   - 绘制图表
   - 渲染LaTeX并编译为PDF
3. 生成完成后,PDF会保存在 output/ 目录下,并打印完整路径

输入"退出"或"exit"结束程序。
"""

import os
import sys
import datetime

from config import DEEPSEEK_API_KEY, OUTPUT_DIR

# 常见公司名 -> 股票代码 映射,方便用户用中文/常用名输入
COMPANY_ALIASES = {
    "英伟达": "NVDA", "nvidia": "NVDA", "nvda": "NVDA",
    "超微半导体": "AMD", "amd": "AMD",
    "美光": "MU", "美光科技": "MU", "micron": "MU", "mu": "MU",
    "台积电": "TSM", "tsmc": "TSM", "tsm": "TSM",
    "高通": "QCOM", "qualcomm": "QCOM", "qcom": "QCOM",
    "博通": "AVGO", "broadcom": "AVGO", "avgo": "AVGO",
    "英特尔": "INTC", "intel": "INTC", "intc": "INTC",
    "苹果": "AAPL", "apple": "AAPL", "aapl": "AAPL",
    "微软": "MSFT", "microsoft": "MSFT", "msft": "MSFT",
    "谷歌": "GOOGL", "google": "GOOGL", "alphabet": "GOOGL", "googl": "GOOGL",
    "亚马逊": "AMZN", "amazon": "AMZN", "amzn": "AMZN",
    "特斯拉": "TSLA", "tesla": "TSLA", "tsla": "TSLA",
    "meta": "META", "facebook": "META",
}


def resolve_ticker(user_input: str) -> str:
    """把用户输入(中文名/英文名/代码)解析成股票代码"""
    key = user_input.strip().lower()
    if key in COMPANY_ALIASES:
        return COMPANY_ALIASES[key]
    # 假设用户直接输入的就是股票代码,转大写
    return user_input.strip().upper()


def check_environment():
    """启动前检查关键依赖是否就位"""
    problems = []

    if not DEEPSEEK_API_KEY or "请在这里" in DEEPSEEK_API_KEY:
        problems.append(
            "未配置 DeepSeek API Key。请设置环境变量 DEEPSEEK_API_KEY,"
            "或直接编辑 config.py 中的 DEEPSEEK_API_KEY。"
        )

    import shutil
    from config import LATEX_ENGINE
    if not shutil.which(LATEX_ENGINE):
        problems.append(
            f"未检测到 {LATEX_ENGINE} 命令。请安装 TeX 发行版"
            f"(Windows: MiKTeX, Mac: MacTeX, Linux: sudo apt install texlive-xetex "
            f"texlive-lang-chinese)并确保已加入系统 PATH。"
        )

    if problems:
        print("=" * 60)
        print("环境检查未通过,以下问题需要先解决:")
        for p in problems:
            print(f"  - {p}")
        print("=" * 60)
        return False
    return True


def generate_report(ticker: str):
    """针对一个股票代码,执行完整的研报生成流程"""
    from financial_data import (
        get_company_profile, get_price_history, get_financial_statements
    )
    from chart_generator import (
        plot_price_history, plot_revenue_trend, plot_margin_trend
    )
    from research_agent import run_research
    from report_writer import (
        build_data_summary, write_executive_summary, write_company_overview,
        write_business_analysis, write_financial_analysis,
        write_competitive_landscape, write_valuation_and_risk,
        generate_report_title_and_view,
    )
    from pdf_builder import render_report_tex, compile_pdf

    print(f"\n[1/6] 正在获取 {ticker} 的财务数据(yfinance)...")
    profile = get_company_profile(ticker)
    company_name = profile.get("long_name", ticker)
    print(f"      公司名称: {company_name}")

    hist = get_price_history(ticker)
    statements = get_financial_statements(ticker)

    print(f"\n[2/6] 正在驱动 DeepSeek 联网调研 {company_name} 的产品动态...")
    business_research = run_research(
        f"请调研【{company_name}（{ticker}）】最近6-12个月发布的核心产品、技术路线"
        f"和重大业务进展(例如新产品发布、技术升级、重大合作等)。请给出具体的"
        f"产品名称和时间信息。"
    )

    print(f"\n[3/6] 正在驱动 DeepSeek 联网调研 {company_name} 的竞争格局...")
    competitive_research = run_research(
        f"请调研【{company_name}（{ticker}）】所在行业的主要竞争对手"
        f"(例如同行业的2-4家上市公司),对比各自的市场地位、产品策略与近期动态。"
        f"请给出具体的公司名称和产品名称。"
    )

    print(f"\n[4/6] 正在生成图表...")
    price_chart = plot_price_history(ticker, hist)
    revenue_chart = plot_revenue_trend(ticker, statements.get("income_stmt"))
    margin_chart = plot_margin_trend(ticker, statements.get("income_stmt"))
    print(f"      图表已生成: "
          f"{'股价图 ' if price_chart else ''}"
          f"{'营收图 ' if revenue_chart else ''}"
          f"{'利润率图 ' if margin_chart else ''}")

    print(f"\n[5/6] 正在调用 DeepSeek 撰写各章节正文(预计需要1-3分钟)...")
    data_summary = build_data_summary(profile, statements)

    print("      - 核心摘要...")
    executive_summary = write_executive_summary(company_name, data_summary, business_research)
    print("      - 公司概况...")
    company_overview = write_company_overview(company_name, data_summary)
    print("      - 核心产品与业务分析...")
    business_analysis = write_business_analysis(company_name, business_research)
    print("      - 财务表现分析...")
    financial_analysis = write_financial_analysis(company_name, data_summary)
    print("      - 行业竞争格局...")
    competitive_landscape = write_competitive_landscape(company_name, competitive_research)
    print("      - 估值与风险提示...")
    valuation_and_risk = write_valuation_and_risk(company_name, data_summary, competitive_research)
    print("      - 标题与投资观点...")
    title_info = generate_report_title_and_view(company_name, profile, business_research)

    print(f"\n[6/6] 正在渲染并编译PDF(需要本机已安装xelatex)...")

    def fmt_num(x, fmt="{:.2f}"):
        if x is None:
            return "N/A"
        try:
            return fmt.format(x)
        except Exception:
            return str(x)

    market_cap = profile.get("market_cap")
    market_cap_str = f"{market_cap/1e9:,.1f}B {profile.get('currency','USD')}" if market_cap else "N/A"

    context = {
        "company_name": company_name,
        "ticker": ticker,
        "subtitle": title_info.get("subtitle", f"{company_name}深度研究报告"),
        "rating": title_info.get("rating", "中性"),
        "rating_reason": title_info.get("rating_reason", ""),
        "current_price": fmt_num(profile.get("current_price")),
        "currency": profile.get("currency", "USD"),
        "market_cap": market_cap_str,
        "pe_ratio": fmt_num(profile.get("pe_ratio")),
        "sector": profile.get("sector", ""),
        "industry": profile.get("industry", ""),
        "report_date": datetime.date.today().strftime("%Y-%m-%d"),
        "executive_summary": executive_summary,
        "company_overview": company_overview,
        "business_analysis": business_analysis,
        "financial_analysis": financial_analysis,
        "competitive_landscape": competitive_landscape,
        "valuation_and_risk": valuation_and_risk,
        "price_chart": price_chart,
        "revenue_chart": revenue_chart,
        "margin_chart": margin_chart,
        "segment_chart": "",  # 分部数据yfinance不可靠,暂不生成
    }

    tex_content = render_report_tex(context)
    safe_name = f"{ticker}_{datetime.date.today().strftime('%Y%m%d')}"
    pdf_path = compile_pdf(tex_content, safe_name)

    print(f"\n✅ 研报已生成: {pdf_path}")
    return pdf_path


def main():
    print("=" * 60)
    print("  财报/研报自动生成 Agent")
    print("  输入公司名称或股票代码(如: 英伟达 / NVDA / AMD / 美光)")
    print("  输入 退出 或 exit 结束程序")
    print("=" * 60)

    if not check_environment():
        print("\n请解决上述问题后重新运行程序。")
        sys.exit(1)

    while True:
        try:
            user_input = input("\n请输入要分析的公司: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n程序已退出。")
            break

        if not user_input:
            continue
        if user_input.lower() in ("退出", "exit", "quit", "q"):
            print("程序已退出。")
            break

        ticker = resolve_ticker(user_input)
        print(f"\n>>> 已识别股票代码: {ticker}")

        try:
            generate_report(ticker)
        except Exception as e:
            print(f"\n❌ 生成失败: {e}")
            print("   请检查股票代码是否正确,或检查网络/API连接是否正常。")


if __name__ == "__main__":
    main()
