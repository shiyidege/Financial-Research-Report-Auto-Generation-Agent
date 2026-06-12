# -*- coding: utf-8 -*-
"""
web_research.py
负责"联网检索"能力的底层实现。

DeepSeek API 本身不内置联网搜索,但支持 OpenAI 兼容的 function calling(tool use)。
本模块实现两个工具函数:
  - web_search(query): 用 duckduckgo_search 做关键词搜索,返回标题/链接/摘要
  - fetch_url(url):     抓取网页正文(用 requests + trafilatura 提取纯文本)

然后在 research_agent.py 里,把这两个工具交给 DeepSeek,让它自主决定搜索什么、
抓取哪个链接,实现"自主联网研究"的效果。
"""

import requests
import trafilatura
from ddgs import DDGS

from config import SEARCH_RESULTS_PER_QUERY, MAX_ARTICLE_CHARS

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}


def web_search(query: str, max_results: int = None) -> list[dict]:
    """
    使用 DuckDuckGo 搜索引擎进行关键词搜索。
    返回: [{"title":..., "href":..., "body":...}, ...]
    """
    max_results = max_results or SEARCH_RESULTS_PER_QUERY
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return results
    except Exception as e:
        return [{"title": "搜索失败", "href": "", "body": f"错误: {e}"}]


def fetch_url(url: str, max_chars: int = None) -> str:
    """
    抓取网页正文内容,用 trafilatura 自动提取主要文本(去除导航/广告/页脚等噪音)。
    返回截断后的纯文本,失败时返回错误说明字符串。
    """
    max_chars = max_chars or MAX_ARTICLE_CHARS
    try:
        resp = requests.get(url, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        text = trafilatura.extract(resp.text, favor_recall=True) or ""
        if not text:
            return "(未能提取到正文内容,该页面可能需要JS渲染或有访问限制)"
        text = text.strip()
        if len(text) > max_chars:
            text = text[:max_chars] + "...(内容已截断)"
        return text
    except Exception as e:
        return f"(抓取失败: {e})"


# ========== DeepSeek function-calling 工具定义 ==========
# 这是OpenAI兼容格式,DeepSeek API直接支持
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "使用搜索引擎检索互联网上的最新信息,例如公司新闻、竞品对比、行业动态、"
                "分析师观点等。返回若干条搜索结果(标题、链接、摘要)。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词,建议使用英文以获得更全面的国际财经资讯,"
                                        "也可以混合中文关键词搜索中文报道。"
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": (
                "抓取指定网页的正文内容(自动去除广告、导航等噪音),用于深入阅读"
                "某条搜索结果的详细内容。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "需要抓取正文的网页URL,必须是 web_search 返回结果中的链接。"
                    }
                },
                "required": ["url"],
            },
        },
    },
]


def execute_tool_call(name: str, arguments: dict) -> str:
    """根据DeepSeek返回的tool_call名称和参数,执行对应的本地函数,返回字符串结果"""
    if name == "web_search":
        results = web_search(arguments.get("query", ""))
        if not results:
            return "未搜索到相关结果。"
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(
                f"[{i}] {r.get('title','')}\n链接: {r.get('href','')}\n摘要: {r.get('body','')}"
            )
        return "\n\n".join(lines)

    elif name == "fetch_url":
        return fetch_url(arguments.get("url", ""))

    else:
        return f"未知工具: {name}"
