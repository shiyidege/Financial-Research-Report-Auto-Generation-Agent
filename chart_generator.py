# -*- coding: utf-8 -*-
"""
chart_generator.py
使用 matplotlib 绘制研报所需图表,统一输出为 PDF 矢量图(方便LaTeX直接嵌入,
缩放不失真),保存到 charts/ 目录下,返回文件路径供 LaTeX 模板引用。

包含:
1. plot_price_history   - 股价走势折线图(含均线)
2. plot_revenue_trend   - 营收/净利润趋势柱状图
3. plot_margin_trend    - 毛利率/净利率趋势折线图
4. plot_segment_pie     - 业务分部收入占比饼图(如有数据)
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

from config import CHARTS_DIR, CJK_FONT_SANS

# 全局样式设置:研报风配色
COLOR_PRIMARY = "#1f4e79"   # 深蓝
COLOR_ACCENT = "#c0392b"    # 强调红
COLOR_GREEN = "#2e7d32"
COLOR_GREY = "#7f8c8d"

plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.color"] = "#eeeeee"
plt.rcParams["grid.linewidth"] = 0.6
plt.rcParams["font.size"] = 10

# 尝试设置中文字体,如果系统没有该字体matplotlib会回退到默认(可能中文乱码,
# 但图表里的文字我们尽量用英文/数字,避免依赖中文字体)
try:
    plt.rcParams["font.sans-serif"] = [CJK_FONT_SANS, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
except Exception:
    pass


def _save(fig, filename: str) -> str:
    path = os.path.join(CHARTS_DIR, filename)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_price_history(ticker: str, hist: pd.DataFrame) -> str:
    """绘制股价走势图,叠加50日和200日均线"""
    if hist is None or hist.empty:
        return ""

    df = hist.copy()
    df["MA50"] = df["Close"].rolling(50).mean()
    df["MA200"] = df["Close"].rolling(200).mean()

    fig, ax1 = plt.subplots(figsize=(7, 3.2))

    ax1.plot(df.index, df["Close"], color=COLOR_PRIMARY, linewidth=1.4, label="Close Price")
    ax1.plot(df.index, df["MA50"], color=COLOR_ACCENT, linewidth=1.0, linestyle="--", label="MA50")
    ax1.plot(df.index, df["MA200"], color=COLOR_GREY, linewidth=1.0, linestyle="--", label="MA200")

    ax1.set_ylabel("Price (USD)")
    ax1.set_title(f"{ticker} Stock Price Trend (Last 2 Years)", fontsize=11, fontweight="bold")
    ax1.legend(loc="upper left", frameon=False, fontsize=8)

    # 副轴:成交量
    ax2 = ax1.twinx()
    ax2.bar(df.index, df["Volume"], color=COLOR_GREY, alpha=0.15, width=1.0)
    ax2.set_yticks([])
    ax2.set_ylabel("")

    return _save(fig, f"{ticker}_price_history.pdf")


def plot_revenue_trend(ticker: str, income_stmt: pd.DataFrame) -> str:
    """绘制营收与净利润趋势柱状图(单位:十亿美元)"""
    if income_stmt is None or income_stmt.empty:
        return ""

    try:
        revenue = income_stmt.loc["Total Revenue"]
        net_income = income_stmt.loc["Net Income"]
    except KeyError:
        return ""

    # 按时间正序排列(yfinance默认是最近的在前)
    years = [str(c)[:4] for c in revenue.index][::-1]
    rev_vals = (revenue.values / 1e9)[::-1]
    ni_vals = (net_income.values / 1e9)[::-1]

    fig, ax = plt.subplots(figsize=(6, 3.2))
    x = range(len(years))
    width = 0.38

    ax.bar([i - width/2 for i in x], rev_vals, width=width, color=COLOR_PRIMARY, label="Total Revenue")
    ax.bar([i + width/2 for i in x], ni_vals, width=width, color=COLOR_ACCENT, label="Net Income")

    ax.set_xticks(list(x))
    ax.set_xticklabels(years)
    ax.set_ylabel("USD Billion")
    ax.set_title(f"{ticker} Revenue & Net Income Trend", fontsize=11, fontweight="bold")
    ax.legend(frameon=False, fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f"))

    return _save(fig, f"{ticker}_revenue_trend.pdf")


def plot_margin_trend(ticker: str, income_stmt: pd.DataFrame) -> str:
    """绘制毛利率/净利率趋势折线图"""
    if income_stmt is None or income_stmt.empty:
        return ""

    try:
        revenue = income_stmt.loc["Total Revenue"]
        gross_profit = income_stmt.loc["Gross Profit"]
        net_income = income_stmt.loc["Net Income"]
    except KeyError:
        return ""

    years = [str(c)[:4] for c in revenue.index][::-1]
    gross_margin = (gross_profit.values / revenue.values * 100)[::-1]
    net_margin = (net_income.values / revenue.values * 100)[::-1]

    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.plot(years, gross_margin, marker="o", color=COLOR_PRIMARY, label="Gross Margin %")
    ax.plot(years, net_margin, marker="o", color=COLOR_ACCENT, label="Net Margin %")

    ax.set_ylabel("Percentage (%)")
    ax.set_title(f"{ticker} Margin Trend", fontsize=11, fontweight="bold")
    ax.legend(frameon=False, fontsize=8)

    return _save(fig, f"{ticker}_margin_trend.pdf")


def plot_segment_pie(ticker: str, segment_data: dict) -> str:
    """
    绘制业务分部收入占比饼图。
    segment_data: {"Data Center": 100.0, "Gaming": 11.4, ...} (单位:十亿美元或任意一致单位)
    如果没有可靠的分部数据,调用方应跳过此图。
    """
    if not segment_data:
        return ""

    labels = list(segment_data.keys())
    values = list(segment_data.values())

    colors_palette = [COLOR_PRIMARY, COLOR_ACCENT, COLOR_GREEN, COLOR_GREY,
                       "#8e44ad", "#f39c12", "#16a085"]

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.pie(
        values, labels=labels, autopct="%1.1f%%", startangle=140,
        colors=colors_palette[:len(values)],
        textprops={"fontsize": 9}
    )
    ax.set_title(f"{ticker} Revenue by Segment", fontsize=11, fontweight="bold")

    return _save(fig, f"{ticker}_segment_pie.pdf")
