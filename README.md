# 财报/研报自动生成 Agent

输入公司名称(如"英伟达"/"NVDA"/"AMD"/"美光"),自动生成一份带图表的精美中文PDF研报。

## 一、目录结构

```
stock_report_agent/
├── main.py              # 交互式入口程序,运行这个
├── config.py            # 配置(API Key、字体、路径等)
├── financial_data.py    # 财务数据采集(yfinance)
├── chart_generator.py   # 图表绘制(matplotlib)
├── web_research.py      # 联网搜索/网页抓取工具
├── research_agent.py    # DeepSeek自主联网研究agent
├── report_writer.py     # DeepSeek撰写各章节正文
├── pdf_builder.py        # LaTeX渲染与PDF编译
├── templates/
│   └── report_template.tex  # 研报LaTeX模板(可自行美化)
├── charts/               # 自动生成的图表(pdf矢量图)
├── output/               # 最终生成的研报PDF
└── cache/                # 财务数据缓存(6小时有效)
```

## 二、环境准备(重要,请按顺序操作)

### 1. 安装 Python 依赖

建议先创建虚拟环境,然后:

```bash
pip install -r requirements.txt
```

### 2. 安装 LaTeX 环境(用于生成PDF,这一步是最容易卡住的地方)

本项目用 `xelatex` 编译PDF(支持中文)。根据你的系统选择:

- **Windows**: 安装 [MiKTeX](https://miktex.org/download)。安装时选择"按需自动安装缺失包"。
  安装完成后,在 CMD 中输入 `xelatex --version` 确认能识别。

- **macOS**: 安装 [MacTeX](https://tug.org/mactex/)(体积较大,约4GB)。

- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt install texlive-xetex texlive-lang-chinese texlive-fonts-recommended
  ```

### 3. 确认中文字体

模板默认使用字体 `Noto Serif CJK SC` / `Noto Sans CJK SC`。

- **Linux**: `sudo apt install fonts-noto-cjk`
- **Windows**: 如果没有Noto字体,可以打开 `config.py`,把
  `CJK_FONT_MAIN` 和 `CJK_FONT_SANS` 改成系统自带字体,例如:
  ```python
  CJK_FONT_MAIN = "SimSun"
  CJK_FONT_SANS = "Microsoft YaHei"
  ```
- **macOS**: 可改成 `"PingFang SC"`

> 字体名必须和系统里实际安装的字体名一致,否则编译会报错或中文显示为方块。
> Windows下可在"设置 -> 字体"里查看已安装字体的确切名称。

### 4. 配置 DeepSeek API Key

两种方式任选一种:

**方式A(推荐): 设置环境变量**

Windows (CMD):
```
set DEEPSEEK_API_KEY=sk-你的key
```
Windows (PowerShell):
```
$env:DEEPSEEK_API_KEY="sk-你的key"
```
Mac/Linux:
```bash
export DEEPSEEK_API_KEY=sk-你的key
```

**方式B: 直接修改 `config.py`**

把 `DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "请在这里填入你的DeepSeek API Key")`
中的默认值替换为你的真实key。

## 三、运行

```bash
python main.py
```

程序会先做环境自检(检查API Key和xelatex是否配置好),通过后进入交互界面:

```
请输入要分析的公司: 英伟达
```

支持的常用别名见 `main.py` 中的 `COMPANY_ALIASES` 字典(英伟达/超微半导体/美光/台积电/
高通/博通/英特尔/苹果/微软/谷歌/亚马逊/特斯拉/Meta等),也可以直接输入任意股票代码
(如港股/A股代码格式需符合yfinance规范,如 "0700.HK")。

生成过程大约需要1-4分钟(主要耗时在DeepSeek联网研究和分章节撰写),
完成后会在 `output/` 目录下生成 `<代码>_<日期>.pdf`。

输入 `退出` 或 `exit` 结束程序。

## 四、常见问题

**Q: 报错"未找到 xelatex 命令"**
A: 说明TeX发行版没装好或没加入PATH,重新检查第二步安装,并重启终端。

**Q: PDF里中文显示为方框/乱码**
A: 字体名配置不对,按第三步检查 `config.py` 里的字体名是否为系统中实际存在的字体。

**Q: yfinance 报错或拿不到数据**
A: 部分股票代码在yfinance中可能不可用,或网络访问雅虎财经受限,可尝试更换网络环境。

**Q: DeepSeek联网研究部分结果质量一般**
A: 这部分依赖 `ddgs`(DuckDuckGo搜索)的搜索结果质量,如果搜索结果较差,
可以在 `research_agent.py` 中调整 `MAX_SEARCH_ROUNDS`(增加搜索轮数)
或在 `web_research.py` 中更换为其他搜索源。

**Q: 编译失败,日志在哪里?**
A: `output/_build/<代码>_<日期>.log`,LaTeX的报错信息会在里面,
通常是特殊字符未转义或字体缺失导致。

## 五、自定义与扩展

- **修改报告样式**: 编辑 `templates/report_template.tex`,可调整配色
  (`PrimaryBlue`/`AccentRed` 等变量)、字号、封面布局等。
- **新增图表**: 在 `chart_generator.py` 中新增绘图函数,并在 `main.py` 的
  `context` 字典和模板中加入对应字段。
- **更换LLM**: `report_writer.py` 和 `research_agent.py` 中的 `DEEPSEEK_MODEL`
  可在 `config.py` 中切换为 `deepseek-reasoner`(推理能力更强但更慢更贵)。
- **数据来源**: 当前竞品/新闻信息完全依赖DeepSeek自主联网搜索的结果,
  如果你有更专业的数据源(如Bloomberg/Wind API),可以在 `financial_data.py`
  中新增对应的采集函数,并把结果加入 `build_data_summary`。
