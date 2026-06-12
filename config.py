# -*- coding: utf-8 -*-
"""
全局配置文件
请在运行前填入你的 DeepSeek API Key,或者设置环境变量 DEEPSEEK_API_KEY
"""
import os

# ========== DeepSeek API 配置 ==========
# 优先从环境变量读取,如果没有则使用下面这个默认值(建议填环境变量更安全)
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-0d0e12f107fc44f1bfb838fb4bc98539")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"        # 一般写作任务
DEEPSEEK_REASONER_MODEL = "deepseek-reasoner"  # 需要更强推理时可切换

# ========== 路径配置 ==========
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

for d in (OUTPUT_DIR, CHARTS_DIR, CACHE_DIR, TEMPLATES_DIR):
    os.makedirs(d, exist_ok=True)

# ========== 联网检索配置 ==========
# 每次研究最多搜索轮数(防止agent无限循环调用工具)
MAX_SEARCH_ROUNDS = 6
# 每次搜索返回的结果条数
SEARCH_RESULTS_PER_QUERY = 5
# 抓取单篇网页正文的最大字符数(防止把整个网页灌进上下文)
MAX_ARTICLE_CHARS = 4000

# ========== LaTeX 配置 ==========
# 你本机的 xelatex / pdflatex 命令名,如果不在PATH里需要写绝对路径
LATEX_ENGINE = "xelatex"

# 中文字体名(需要是你系统里已安装的字体,Windows一般有"SimSun"/"Microsoft YaHei",
# Mac可用"PingFang SC", Linux可用"Noto Sans CJK SC")
CJK_FONT_MAIN = "Noto Serif CJK SC"
CJK_FONT_SANS = "Noto Sans CJK SC"
