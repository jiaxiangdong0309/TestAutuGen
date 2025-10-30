"""将增强后的 PRD 数据渲染为标准化文档。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List


def generate_standardized_document(enhanced_data: Dict[str, Any]) -> str:
    """根据结构化数据生成 Markdown 需求文档。"""

    if not enhanced_data:
        return "❌ 无法生成文档，数据为空"

    doc_content: List[str] = []

    product_info = enhanced_data.get("product_info", {})
    doc_content.append(
        f"# 产品需求文档 - {product_info.get('name', '产品')} {product_info.get('version', 'V1.0.0')}"
    )
    doc_content.append("")

    doc_content.append("## 📋 基础信息")
    doc_content.append("")
    doc_content.append("| 项目 | 内容 |")
    doc_content.append("|------|------|")
    doc_content.append(f"| **产品线** | {product_info.get('name', '产品名称')} |")
    doc_content.append(f"| **版本号** | {product_info.get('version', 'V1.0.0')} |")
    doc_content.append(f"| **产品负责人** | {product_info.get('owner', '待分配')} |")
    doc_content.append(
        f"| **需求文档创建日期** | {product_info.get('create_date', datetime.now().strftime('%Y-%m-%d'))} |"
    )
    doc_content.append(f"| **预计上线时间** | {product_info.get('launch_date', '待确定')} |")
    doc_content.append("")

    doc_content.append("## 🎯 需求概述")
    doc_content.append("")
    overview = enhanced_data.get("requirement_overview", "基于PRD文档分析的产品需求概述")
    doc_content.append(overview)
    doc_content.append("")

    doc_content.append("## 🏗️ 产品架构图")
    doc_content.append("")
    doc_content.append("```mermaid")
    doc_content.append("graph TD")
    doc_content.append(f"    A[{product_info.get('name', '产品')}] --> B[功能模块]")

    modules = enhanced_data.get("modules", [])
    for index, module in enumerate(modules):
        module_name = module.get("name", f"模块{index + 1}")
        doc_content.append(f"    B --> M{index}[{module_name}]")

        pages = module.get("pages", [])
        for page_index, page in enumerate(pages):
            page_name = page.get("name", f"页面{page_index + 1}")
            doc_content.append(f"    M{index} --> P{index}_{page_index}[{page_name}]")

    doc_content.append("```")
    doc_content.append("")

    doc_content.append("## 📊 模块关系思维导图")
    doc_content.append("")
    doc_content.append("```mermaid")
    doc_content.append("mindmap")
    doc_content.append(f"  root(({product_info.get('name', '产品')}))")

    for module in modules:
        module_name = module.get("name", "模块")
        module_owner = module.get("owner", "负责人")
        doc_content.append(f"    {module_name}")
        doc_content.append(f"      产品负责人：{module_owner}")

        pages = module.get("pages", [])
        for page in pages:
            page_name = page.get("name", "页面")
            components = page.get("components", [])
            for component in components[:3]:
                component_name = component.split(" - ")[0] if " - " in component else component
                doc_content.append(f"        {component_name}")

    doc_content.append("```")
    doc_content.append("")

    doc_content.append("## 🔄 用户流程图")
    doc_content.append("")
    doc_content.append("```mermaid")
    doc_content.append("flowchart TD")
    doc_content.append("    A[用户登录] --> B{选择功能}")

    for index, module in enumerate(modules):
        module_name = module.get("name", f"模块{index + 1}")
        doc_content.append(f"    B --> {chr(67 + index)}[{module_name}]")

    doc_content.append("    C1 --> Z[返回首页]")
    doc_content.append("    C2 --> Z")
    doc_content.append("    C3 --> Z")
    doc_content.append("```")
    doc_content.append("")

    doc_content.append("## 🏗️ 需求模块结构")
    doc_content.append("")

    for module_index, module in enumerate(modules):
        module_name = module.get("name", f"模块{module_index + 1}")
        module_owner = module.get("owner", "负责人")
        module_priority = module.get("priority", "P1")

        doc_content.append(f"### 模块{module_index + 1}：{module_name}")
        doc_content.append(f"- **所属产品**: {product_info.get('name', '产品名称')}")
        doc_content.append(f"- **模块负责人**: {module_owner}")
        doc_content.append(f"- **优先级**: {module_priority}")
        doc_content.append("")

        doc_content.append("## 🏗️ 模块架构图")
        doc_content.append("")
        doc_content.append("```mermaid")
        doc_content.append("graph TD")
        doc_content.append(f"    A[{module_name}]")

        pages = module.get("pages", [])
        for page_index, page in enumerate(pages):
            page_name = page.get("name", f"页面{page_index + 1}")
            doc_content.append(f"    A --> P{page_index}[{page_name}]")

            components = page.get("components", [])
            for component_index, component in enumerate(components[:3]):
                component_name = component.split(" - ")[0] if " - " in component else component
                doc_content.append(f"    P{page_index} --> C{page_index}_{component_index}[{component_name}]")

        doc_content.append("```")
        doc_content.append("")

        for page_index, page in enumerate(pages):
            page_name = page.get("name", "页面")
            page_path = page.get("path", "/path")
            page_overview = page.get("overview", "页面功能概述")
            core_functions = page.get("core_functions", [])
            components = page.get("components", [])
            jump_relations = page.get("jump_relations", {})
            component_details = page.get("component_details", [])

            doc_content.append(f"#### 功能需求 {module_index + 1}.{page_index + 1}: {page_name}")
            doc_content.append("")
            doc_content.append(f"**页面路径**: `{page_path}`")
            doc_content.append(f"**页面概述**: {page_overview}")
            doc_content.append("")

            if core_functions:
                doc_content.append("**核心功能**:")
                for func in core_functions:
                    doc_content.append(f"- {func}")
                doc_content.append("")

            if components:
                doc_content.append("**页面组件**:")
                for component in components:
                    doc_content.append(f"- **{component}")
                doc_content.append("")

            if jump_relations:
                doc_content.append("**页面跳转关系**:")
                for button, target in jump_relations.items():
                    doc_content.append(f"- {button} → {target}")
                doc_content.append("")

            if component_details:
                doc_content.append("---")
                doc_content.append("**组件详情**:")
                doc_content.append("")
                doc_content.append("| 组件名称 | 组件内容 | 显示状态 | 用户交互 | 跳转关系 |")
                doc_content.append("|----------|----------|----------|----------|----------|")

                for detail in component_details:
                    name = detail.get("name", "")
                    content = detail.get("content", "")
                    state = detail.get("display_state", "")
                    interaction = detail.get("user_interaction", "")
                    relation = detail.get("jump_relation", "")
                    doc_content.append(
                        f"| {name} | {content} | {state} | {interaction} | {relation} |"
                    )

                doc_content.append("")

    doc_content.append("## 🎯 用户需求优先级")
    doc_content.append("")

    p0_modules = [module for module in modules if module.get("priority") == "P0"]
    p1_modules = [module for module in modules if module.get("priority") == "P1"]
    p2_modules = [module for module in modules if module.get("priority") == "P2"]

    if p0_modules:
        doc_content.append("### 核心需求 (P0)")
        for module in p0_modules:
            doc_content.append(f"- {module.get('name', '模块')}")
        doc_content.append("")

    if p1_modules:
        doc_content.append("### 重要需求 (P1)")
        for module in p1_modules:
            doc_content.append(f"- {module.get('name', '模块')}")
        doc_content.append("")

    if p2_modules:
        doc_content.append("### 优化需求 (P2)")
        for module in p2_modules:
            doc_content.append(f"- {module.get('name', '模块')}")
        doc_content.append("")

    doc_content.append("---")
    doc_content.append("")
    doc_content.append("**文档状态**: ✅ 需求评审通过")
    doc_content.append(f"**最后更新**: {datetime.now().strftime('%Y-%m-%d')}")
    doc_content.append(f"**预计开发完成**: {product_info.get('launch_date', '待确定')}")

    return "\n".join(doc_content)


__all__ = ["generate_standardized_document"]


