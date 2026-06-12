# -*- coding: utf-8 -*-
"""
pdf_builder.py
将报告各章节内容渲染进 LaTeX 模板,然后调用 xelatex 编译为 PDF。

注意:
- 需要本机安装 TeX 发行版(Windows: MiKTeX / TeX Live; Mac: MacTeX; Linux: TeX Live),
  并确保 xelatex 命令在 PATH 中。
- 需要本机安装支持中文的字体(如 Noto Sans/Serif CJK SC, 或 Windows 自带的
  "Microsoft YaHei"/"SimSun"),并在 config.py 中正确填写字体名。
- LaTeX 对特殊字符敏感(如 % & # _ 等),本模块会自动转义正文中的这些字符,
  避免编译失败。
"""

import os
import re
import shutil
import subprocess

import jinja2

from config import TEMPLATES_DIR, OUTPUT_DIR, LATEX_ENGINE, CJK_FONT_MAIN, CJK_FONT_SANS


# LaTeX 特殊字符转义表
_LATEX_SPECIAL_CHARS = {
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
}


def escape_latex(text: str) -> str:
    """转义文本中的LaTeX特殊字符,同时保留我们自己生成的 **粗体** 标记转换为 \\textbf{}"""
    if text is None:
        return ""

    # 先处理 **粗体** -> 占位符,避免被转义破坏
    bold_pattern = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)
    placeholders = []

    def _store_bold(m):
        placeholders.append(m.group(1))
        return f"@@BOLD{len(placeholders)-1}@@"

    text = bold_pattern.sub(_store_bold, text)

    # 转义特殊字符
    escaped_chars_pattern = re.compile("|".join(re.escape(k) for k in _LATEX_SPECIAL_CHARS.keys()))
    text = escaped_chars_pattern.sub(lambda m: _LATEX_SPECIAL_CHARS[m.group(0)], text)

    # 还原粗体(对内容也做转义)
    def _restore_bold(m):
        idx = int(m.group(1))
        content = placeholders[idx]
        content_escaped = escaped_chars_pattern.sub(lambda mm: _LATEX_SPECIAL_CHARS[mm.group(0)], content)
        return r"\textbf{" + content_escaped + "}"

    text = re.sub(r"@@BOLD(\d+)@@", _restore_bold, text)

    # 段落之间空一行 -> LaTeX中保留空行作为换段
    return text


def get_jinja_env() -> jinja2.Environment:
    """创建Jinja2环境,使用自定义定界符避免与LaTeX语法冲突"""
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(TEMPLATES_DIR),
        variable_start_string="<{",
        variable_end_string="}>",
        block_start_string="<%",
        block_end_string="%>",
        comment_start_string="<#",
        comment_end_string="#>",
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env


def to_latex_path(path: str) -> str:
    """把绝对路径转换为LaTeX可识别的路径格式(正斜杠,且做转义)"""
    if not path:
        return ""
    p = path.replace("\\", "/")
    return p


def render_report_tex(context: dict) -> str:
    """渲染模板,返回完整的.tex文本"""
    env = get_jinja_env()
    template = env.get_template("report_template.tex")

    # 对所有正文字段做LaTeX转义
    text_fields = [
        "executive_summary", "company_overview", "business_analysis",
        "financial_analysis", "competitive_landscape", "valuation_and_risk",
        "subtitle", "rating_reason", "company_name", "sector", "industry",
    ]
    ctx = dict(context)
    for f in text_fields:
        if f in ctx:
            ctx[f] = escape_latex(str(ctx[f]))

    # 图表路径转换
    for chart_key in ["price_chart", "revenue_chart", "margin_chart", "segment_chart"]:
        ctx[chart_key] = to_latex_path(ctx.get(chart_key, ""))

    ctx.setdefault("cjk_main_font", CJK_FONT_MAIN)
    ctx.setdefault("cjk_sans_font", CJK_FONT_SANS)

    return template.render(**ctx)


def compile_pdf(tex_content: str, output_name: str) -> str:
    """
    把.tex内容写入临时文件并用xelatex编译两次(保证目录/引用正确),
    返回最终PDF的绝对路径。如果编译失败,会打印日志路径供排查。
    """
    if not shutil.which(LATEX_ENGINE):
        raise RuntimeError(
            f"未找到 {LATEX_ENGINE} 命令,请确认本机已安装 TeX 发行版"
            f"(Windows推荐 MiKTeX, Mac推荐 MacTeX, Linux推荐 texlive-xetex 等),"
            f"并将其加入系统PATH。"
        )

    build_dir = os.path.join(OUTPUT_DIR, "_build")
    os.makedirs(build_dir, exist_ok=True)

    tex_path = os.path.join(build_dir, f"{output_name}.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex_content)

    # 编译两次以生成正确的目录
    for i in range(2):
        result = subprocess.run(
            [LATEX_ENGINE, "-interaction=nonstopmode", "-output-directory", build_dir, tex_path],
            capture_output=True, text=True, timeout=180,
        )
        if result.returncode != 0 and i == 1:
            log_path = os.path.join(build_dir, f"{output_name}.log")
            print(f"[错误] LaTeX编译失败,详细日志见: {log_path}")
            print(result.stdout[-2000:])
            raise RuntimeError("PDF编译失败,请检查上方日志或安装是否完整。")

    src_pdf = os.path.join(build_dir, f"{output_name}.pdf")
    dst_pdf = os.path.join(OUTPUT_DIR, f"{output_name}.pdf")
    shutil.copyfile(src_pdf, dst_pdf)
    return dst_pdf
