"""LLM 直接生成需求文档的提示词与模板工具。"""

from __future__ import annotations

import os


SENTINEL = "==END=="

DEFAULT_PROMPT_SUFFIX = f"""
请逐段对应模板结构输出 Markdown，务必包含：
- 基础信息表格
- 需求概述
- 产品架构图（Mermaid）
- 模块关系思维导图（Mermaid Mindmap）
- 用户流程图（Mermaid Flowchart）
- 逐模块的功能需求细化（含页面路径、核心功能、组件、跳转关系、组件详情表格）
- 需求优先级和文档元信息

输出要求：
1. 仅输出 Markdown 文本，无需额外解释或代码块包装
2. 如果原始 PRD 无某些信息，请结合上下文合理补全，并在文中标注“待确认”
3. 保持专业、清晰、结构化，避免冗余描述
4. 文末单独一行输出标记 `{SENTINEL}`，用于确认内容完整
"""


def load_template_example(template_path: str) -> str:
    """读取需求文档模板示例，失败时返回空字符串。"""

    if not template_path:
        return ""

    if not os.path.exists(template_path):
        print(f"⚠️ 模板文件不存在：{template_path}")
        return ""

    try:
        with open(template_path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as exc:  # pylint: disable=broad-except
        print(f"⚠️ 读取模板示例失败：{exc}")
        return ""


def build_direct_generation_prompt(template_example: str, prd_content: str) -> str:
    """构建直接生成标准化需求文档的提示词。"""

    template_section = (
        f"以下是目标文档的模板示例：\n\n{template_example}\n\n"
        if template_example
        else "您将参考团队约定的结构化需求文档格式。\n\n"
    )

    prompt = (
        "你是资深产品经理兼需求分析专家，负责从初始 PRD 中梳理并输出完整的标准化需求文档。\n\n"
        f"{template_section}"
        f"以下是原始 PRD 文档：\n\n{prd_content}\n\n"
        f"{DEFAULT_PROMPT_SUFFIX}\n"
    )

    return prompt


def build_direct_continuation_prompt(
    template_example: str,
    prd_content: str,
    generated: str,
) -> str:
    """构建续写提示词，指导 LLM 接续输出剩余内容。"""

    tail_fragment = generated[-2000:]
    template_section = (
        f"以下是目标文档的模板示例：\n\n{template_example}\n\n"
        if template_example
        else "请保持与团队约定的需求文档结构完全一致。\n\n"
    )

    prompt = (
        "你刚刚根据 PRD 文档生成了一部分标准化需求文档。"
        "请严格衔接已输出内容，继续补全剩余章节，避免重复。\n\n"
        f"{template_section}"
        "以下是原始 PRD 文档：\n\n"
        f"{prd_content}\n\n"
        "以下是已生成的文档尾部片段（仅供参考，勿重复输出）：\n"
        f"{tail_fragment}\n\n"
        "请从已生成内容中断处继续撰写，保持编号、标题层级、表格格式与模板一致。"
        f"输出末尾请追加单独一行 `{SENTINEL}` 作为结束标记。"
    )

    return prompt


__all__ = [
    "build_direct_generation_prompt",
    "build_direct_continuation_prompt",
    "load_template_example",
    "SENTINEL",
]


