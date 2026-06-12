# -*- coding: utf-8 -*-
"""
research_agent.py
驱动 DeepSeek 进行"自主联网研究"的 agent 循环。

工作方式:
1. 给 DeepSeek 一个研究任务(例如"调研英伟达在AI芯片市场的竞争格局,
   对比AMD MI300、Google TPU等竞品")
2. DeepSeek 可以自主决定调用 web_search / fetch_url 工具
3. 我们执行工具调用,把结果喂回去,直到 DeepSeek 给出最终的研究总结文本
4. 限制最大轮数(MAX_SEARCH_ROUNDS),避免无限循环、消耗过多token
"""

from openai import OpenAI

from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, MAX_SEARCH_ROUNDS
)
from web_research import TOOLS_SCHEMA, execute_tool_call


def get_client() -> OpenAI:
    """DeepSeek API兼容OpenAI SDK,直接用openai库 + 自定义base_url"""
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def run_research(task_prompt: str, system_prompt: str = None, verbose: bool = True) -> str:
    """
    执行一次"研究任务"。

    参数:
        task_prompt: 研究任务描述,例如"调研XXX公司近期的产品发布与竞品动态"
        system_prompt: 系统提示词,可自定义研究角色设定
        verbose: 是否在终端打印进度(方便用户看到agent在搜什么)

    返回:
        DeepSeek最终生成的研究总结文本(字符串)
    """
    client = get_client()

    if system_prompt is None:
        system_prompt = (
            "你是一名专业的金融研究分析师,擅长通过网络搜索调研上市公司的最新动态、"
            "产品信息、竞争格局和行业趋势。你可以使用 web_search 工具搜索信息,"
            "使用 fetch_url 工具阅读具体网页的详细内容。\n"
            "工作要求:\n"
            "1. 至少进行2-3次不同关键词的搜索,确保信息全面;\n"
            "2. 对于重要信息,使用 fetch_url 抓取原文核实细节;\n"
            "3. 最终请输出一份结构化的中文研究总结,包含具体的数据、产品名称、"
            "公司名称等事实信息,并在每条关键信息后用括号标注信息来源的网站域名;\n"
            "4. 不要编造你没有搜索到的信息,如果某方面信息搜索不到,直接说明信息有限。"
        )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": task_prompt},
    ]

    for round_idx in range(MAX_SEARCH_ROUNDS):
        if verbose:
            print(f"  [研究Agent] 第 {round_idx + 1} 轮思考中...")

        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            temperature=0.3,
        )

        msg = response.choices[0].message
        tool_calls = msg.tool_calls

        if not tool_calls:
            # 没有工具调用了,说明模型给出了最终答案
            final_text = msg.content or ""
            if verbose:
                print("  [研究Agent] 研究完成。")
            return final_text

        # 把assistant的消息(包含tool_calls)加入历史
        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in tool_calls
            ],
        })

        # 执行每个工具调用,并把结果作为 tool 角色消息加入历史
        import json as _json
        for tc in tool_calls:
            func_name = tc.function.name
            try:
                args = _json.loads(tc.function.arguments)
            except Exception:
                args = {}

            if verbose:
                arg_preview = args.get("query") or args.get("url") or ""
                print(f"    -> 调用工具 {func_name}({arg_preview})")

            tool_result = execute_tool_call(func_name, args)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": tool_result[:6000],  # 防止单个工具结果过大撑爆上下文
            })

    # 超过最大轮数,强制要求模型总结当前已有信息
    messages.append({
        "role": "user",
        "content": "请基于以上已经搜索到的信息,直接给出最终的中文研究总结,不要再调用工具。"
    })
    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=messages,
        temperature=0.3,
    )
    return response.choices[0].message.content or ""
