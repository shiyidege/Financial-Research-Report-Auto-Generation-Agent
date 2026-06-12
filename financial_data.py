# -*- coding: utf-8 -*-
"""
financial_data.py
负责从 yfinance 拉取目标公司的:
- 基本信息(公司简介、行业、市值等)
- 历史股价(用于画折线图)
- 利润表/资产负债表/现金流量表(用于财务分析)
- 主要财务指标(PE、PB、毛利率、营收增速等)

所有数据都会原样保留为 pandas 结构,在 report_writer 里转成文本喂给 DeepSeek,
确保 LLM 分析时引用的数字是真实数据,而不是模型自己编的。
"""

import json
import os
import time
import pandas as pd
import yfinance as yf

from config import CACHE_DIR


def _cache_path(ticker: str, name: str) -> str:
    return os.path.join(CACHE_DIR, f"{ticker}_{name}.json")


def _load_cache(ticker: str, name: str, max_age_seconds: int = 3600 * 6):
    """读取缓存,超过有效期返回None"""
    path = _cache_path(ticker, name)
    if not os.path.exists(path):
        return None
    if time.time() - os.path.getmtime(path) > max_age_seconds:
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _save_cache(ticker: str, name: str, data):
    path = _cache_path(ticker, name)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, default=str)
    except Exception as e:
        print(f"[警告] 缓存写入失败 {path}: {e}")


def get_company_profile(ticker: str) -> dict:
    """获取公司基本信息: 名称、行业、简介、市值、PE等"""
    cached = _load_cache(ticker, "profile")
    if cached:
        return cached

    t = yf.Ticker(ticker)
    info = t.info or {}

    profile = {
        "ticker": ticker,
        "long_name": info.get("longName", ticker),
        "sector": info.get("sector", "未知"),
        "industry": info.get("industry", "未知"),
        "summary": info.get("longBusinessSummary", ""),
        "market_cap": info.get("marketCap"),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "currency": info.get("currency", "USD"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "pb_ratio": info.get("priceToBook"),
        "profit_margins": info.get("profitMargins"),
        "gross_margins": info.get("grossMargins"),
        "revenue_growth": info.get("revenueGrowth"),
        "earnings_growth": info.get("earningsGrowth"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        "target_mean_price": info.get("targetMeanPrice"),
        "recommendation_key": info.get("recommendationKey"),
        "employees": info.get("fullTimeEmployees"),
        "website": info.get("website"),
        "country": info.get("country"),
    }

    _save_cache(ticker, "profile", profile)
    return profile


def get_price_history(ticker: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
    """获取历史股价数据,用于绘制折线图。返回 DataFrame,索引为日期"""
    t = yf.Ticker(ticker)
    hist = t.history(period=period, interval=interval)
    return hist


def get_financial_statements(ticker: str) -> dict:
    """
    获取近年财务报表(年度):
    - income_stmt: 利润表(营收、毛利、净利润等)
    - balance_sheet: 资产负债表
    - cashflow: 现金流量表
    返回的 DataFrame 列为各财年(通常最近4年),行为科目名称
    """
    t = yf.Ticker(ticker)

    result = {}
    try:
        result["income_stmt"] = t.income_stmt
    except Exception as e:
        print(f"[警告] 获取利润表失败: {e}")
        result["income_stmt"] = pd.DataFrame()

    try:
        result["balance_sheet"] = t.balance_sheet
    except Exception as e:
        print(f"[警告] 获取资产负债表失败: {e}")
        result["balance_sheet"] = pd.DataFrame()

    try:
        result["cashflow"] = t.cashflow
    except Exception as e:
        print(f"[警告] 获取现金流量表失败: {e}")
        result["cashflow"] = pd.DataFrame()

    try:
        result["quarterly_income_stmt"] = t.quarterly_income_stmt
    except Exception as e:
        print(f"[警告] 获取季度利润表失败: {e}")
        result["quarterly_income_stmt"] = pd.DataFrame()

    return result


def get_analyst_recommendations(ticker: str) -> pd.DataFrame:
    """获取分析师评级历史,可用于估值章节参考"""
    t = yf.Ticker(ticker)
    try:
        return t.recommendations
    except Exception as e:
        print(f"[警告] 获取分析师评级失败: {e}")
        return pd.DataFrame()


def dataframe_to_markdown(df: pd.DataFrame, max_cols: int = 4, max_rows: int = 15) -> str:
    """
    将财务报表DataFrame转成精简的Markdown表格文本,供LLM阅读。
    只取最近 max_cols 个报告期、前 max_rows 个最重要科目(按数值绝对值排序优先级不做特殊处理,
    直接取原始顺序的前N行,因为yfinance通常已经按重要性排列)。
    """
    if df is None or df.empty:
        return "(无数据)"

    df2 = df.iloc[:max_rows, :max_cols].copy()
    # 列名(日期)转字符串,且转成更友好的格式
    df2.columns = [str(c)[:10] for c in df2.columns]

    # 数值格式化:亿/百万 单位,保留两位小数,单位统一为"百万"
    def fmt(x):
        try:
            if pd.isna(x):
                return "-"
            return f"{x/1e6:,.1f}M"
        except Exception:
            return str(x)

    df2 = df2.applymap(fmt)
    return df2.to_markdown()


if __name__ == "__main__":
    # 简单自测
    p = get_company_profile("NVDA")
    print(json.dumps(p, ensure_ascii=False, indent=2))
