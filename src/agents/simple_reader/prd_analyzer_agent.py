# -*- coding: utf-8 -*-
"""PRD 文档结构化分析智能体入口。"""

from __future__ import annotations

import asyncio
import os
import pathlib
import sys
from typing import Any, Dict, List, Optional

# 将项目根目录加入 Python 路径，确保命令行运行可用
project_root = pathlib.Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

try:
    from model_config import get_glm_client, get_kimi_client
except ImportError as exc:  # pylint: disable=wrong-import-order
    print(f"❌ 无法导入模型配置: {exc}")
    print("⚠️ 请确保从项目根目录运行，或设置 PYTHONPATH 环境变量")
    sys.exit(1)

from .prd_document_builder import generate_standardized_document
from .prd_llm_utils import basic_enhancement, build_llm_prompt, parse_llm_response
from .prd_models import Module, ProductInfo
from .prd_parsers import extract_basic_info, identify_modules
from .prd_prompt_templates import (
    SENTINEL,
    build_direct_continuation_prompt,
    build_direct_generation_prompt,
    load_template_example,
)


class PRDAnalyzerAgent:
    """PRD 文档结构化分析智能体。"""

    def __init__(
        self,
        name: str = "PRDAnalyzer",
        model_type: str = "glm",
        analysis_mode: str = "structured",
        template_path: Optional[str] = None,
    ):
        """初始化智能体并配置模型客户端。"""

        self.name = name
        self.model_type = model_type
        self.model_client = None
        self.analysis_mode = analysis_mode if analysis_mode in {"structured", "direct"} else "structured"
        default_template = project_root.parent / "需求文档模板示例.md"
        self.template_path = template_path or str(default_template)
        self.template_example = ""

        try:
            if model_type.lower() == "glm":
                self.model_client = get_glm_client()
                print("✅ 已初始化 GLM 模型客户端")
            elif model_type.lower() == "kimi":
                self.model_client = get_kimi_client()
                print("✅ 已初始化 Kimi 模型客户端")
            else:
                print(f"⚠️ 不支持的模型类型: {model_type}，使用默认 GLM 模型")
                self.model_client = get_glm_client()
                self.model_type = "glm"
        except Exception as exc:  # pylint: disable=broad-except
            print(f"❌ 模型客户端初始化失败: {exc}")
            print("⚠️ 将仅提供基础分析功能")

        if self.analysis_mode == "direct":
            self.template_example = load_template_example(self.template_path)
            if not self.template_example:
                print("⚠️ 未能读取模板示例，将使用默认提示要求")

    async def enhance_with_llm(
        self,
        product_info: ProductInfo,
        modules: List[Module],
        content: str,
    ) -> Dict[str, Any]:
        """调用 LLM 对解析结果进行增强，必要时回退到基础逻辑。"""

        if not self.model_client:
            return basic_enhancement(product_info, modules, content)

        try:
            prompt = build_llm_prompt(product_info, modules, content)

            print("🤖 正在使用AI进行需求分析和结构化...")

            from autogen_core.models import UserMessage

            message = UserMessage(content=prompt, source="PRDAnalyzer")
            response = await self.model_client.create([message])

            if hasattr(response, "content"):
                enhanced_data = parse_llm_response(response.content)
                if enhanced_data:
                    print("✅ AI增强分析完成！")
                    return enhanced_data

                print("⚠️ AI增强数据为空，使用基础增强")
                return basic_enhancement(product_info, modules, content)

            print("❌ 无法解析AI响应，使用基础增强")
            return basic_enhancement(product_info, modules, content)

        except Exception as exc:  # pylint: disable=broad-except
            print(f"❌ AI增强时发生错误：{exc}")
            return basic_enhancement(product_info, modules, content)

    async def analyze_prd_document(self, file_path: str) -> Optional[str]:
        """从 PRD Markdown 文档生成标准化需求文档。"""

        content = await self.read_markdown_file(file_path)
        if not content:
            return None

        if self.analysis_mode == "direct" and self.model_client:
            print("🧪 使用模板直出模式进行分析...")
            result = await self._analyze_with_template(content)
            if result:
                print("✅ PRD文档分析完成！")
                return result

            print("⚠️ 模板直出模式失败，回退到结构化流程")

        print("📋 开始分析PRD文档...")

        print("🔍 步骤1: 提取基础信息...")
        product_info = extract_basic_info(content)

        print("🏗️ 步骤2: 识别功能模块...")
        modules = identify_modules(content)

        print("🤖 步骤3: AI增强分析...")
        enhanced_data = await self.enhance_with_llm(product_info, modules, content)

        print("📄 步骤4: 生成标准化需求文档...")
        standardized_doc = generate_standardized_document(enhanced_data)

        print("✅ PRD文档分析完成！")
        return standardized_doc

    async def _analyze_with_template(self, prd_content: str) -> Optional[str]:
        """直接利用模板提示生成需求文档，必要时多轮续写。"""

        try:
            from autogen_core.models import UserMessage

            combined_output = ""
            max_rounds = 3
            prompt = build_direct_generation_prompt(self.template_example, prd_content)

            for round_index in range(max_rounds):
                print(
                    "🤖 正在使用模板示例直接生成需求文档..."
                    if round_index == 0
                    else "🤖 继续补全剩余章节..."
                )

                message = UserMessage(content=prompt, source="PRDAnalyzer")
                response = await self.model_client.create([message])

                if not hasattr(response, "content") or not response.content:
                    print("⚠️ 未获取到有效响应内容")
                    break

                chunk = response.content.strip()
                combined_output += ("\n" if combined_output else "") + chunk

                if SENTINEL in chunk:
                    print("✅ 模板直出内容完整！")
                    cleaned = combined_output.replace(SENTINEL, "").strip()
                    return cleaned

                prompt = build_direct_continuation_prompt(
                    self.template_example,
                    prd_content,
                    combined_output,
                )

            cleaned_output = combined_output.replace(SENTINEL, "").strip()
            if cleaned_output:
                print("⚠️ 模板直出模式未输出结束标记，返回已生成内容")
                return cleaned_output

            print("⚠️ 模板直出模式无有效内容")
            return None

        except Exception as exc:  # pylint: disable=broad-except
            print(f"❌ 模板直出模式异常：{exc}")
            return None

    async def read_markdown_file(self, file_path: str) -> Optional[str]:
        """读取 Markdown 文件内容。"""

        try:
            if not os.path.exists(file_path):
                print(f"❌ 错误：文件 '{file_path}' 不存在")
                return None

            if not file_path.lower().endswith(".md"):
                print(f"⚠️ 警告：文件 '{file_path}' 不是.md文件")

            print(f"📖 正在读取PRD文档：{file_path}")

            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            print("✅ 文档读取成功！")
            return content

        except Exception as exc:  # pylint: disable=broad-except
            print(f"❌ 读取文档时发生错误：{exc}")
            return None

    async def save_analysis_result(self, content: str, original_path: str) -> str:
        """将生成的需求文档写入磁盘。"""

        try:
            original_dir = os.path.dirname(original_path)
            original_name = os.path.splitext(os.path.basename(original_path))[0]
            output_name = f"{original_name}_标准化需求文档.md"
            output_path = os.path.join(original_dir, output_name)

            with open(output_path, "w", encoding="utf-8") as file:
                file.write(content)

            print(f"✅ 分析结果已保存到：{output_path}")
            return output_path

        except Exception as exc:  # pylint: disable=broad-except
            print(f"❌ 保存分析结果时发生错误：{exc}")
            return ""

    async def run(self) -> None:
        """命令行交互主循环。"""

        print(f"🤖 {self.name} PRD文档智能分析器已启动")
        if self.model_client:
            print(f"🧠 使用模型: {self.model_type.upper()}")
        mode_label = "结构化解析模式" if self.analysis_mode == "structured" else "模板直出实验模式"
        print(f"🧪 当前分析模式: {mode_label}")
        print("=" * 60)

        while True:
            try:
                file_path = input("\n请输入PRD文档路径（输入 'quit' 或 'exit' 退出）: ").strip()

                if file_path.lower() in ["quit", "exit", "q"]:
                    print("👋 再见！")
                    break

                if not file_path:
                    print("⚠️ 请输入有效的文件路径")
                    continue

                result = await self.analyze_prd_document(file_path)

                if result:
                    print("\n" + "=" * 60)
                    print("📄 标准化需求文档预览：")
                    print("=" * 60)
                    print(result[:2000] + "\n..." if len(result) > 2000 else result)
                    print("=" * 60)

                    save_choice = input("\n是否保存分析结果？(y/n): ").strip().lower()
                    if save_choice in ["y", "yes", "是"]:
                        output_path = await self.save_analysis_result(result, file_path)
                        if output_path:
                            print(f"🎉 分析完成！结果已保存到：{output_path}")

                    continue_choice = input("\n是否继续分析其他文档？(y/n): ").strip().lower()
                    if continue_choice in ["n", "no", "否"]:
                        print("👋 再见！")
                        break
                else:
                    print("❌ 文档分析失败，请检查文件路径和内容格式。")

            except KeyboardInterrupt:
                print("\n\n👋 用户中断，再见！")
                break
            except Exception as exc:  # pylint: disable=broad-except
                print(f"❌ 发生未知错误：{exc}")


def main() -> None:
    """脚本入口：选择模型并启动智能体。"""

    print("🤖 PRD文档智能结构化分析器")
    print("=" * 40)
    print("请选择AI模型:")
    print("1. GLM (免费，适合基础分析)")
    print("2. Kimi (更强，推荐用于复杂PRD)")

    while True:
        choice = input("请输入选择 (1/2) [默认2]: ").strip()
        if not choice:
            choice = "2"

        if choice == "1":
            model_type = "glm"
            break
        if choice == "2":
            model_type = "kimi"
            break
        print("⚠️ 无效选择，请输入1或2")

    print("\n请选择分析模式:")
    print("1. 结构化提取 + 文档生成 (默认)")
    print("2. 模板直出 (实验性，无中间结构化数据)")

    while True:
        mode_choice = input("请输入选择 (1/2) [默认1]: ").strip()
        if not mode_choice or mode_choice == "1":
            analysis_mode = "structured"
            break
        if mode_choice == "2":
            analysis_mode = "direct"
            break
        print("⚠️ 无效选择，请输入1或2")

    agent = PRDAnalyzerAgent(model_type=model_type, analysis_mode=analysis_mode)
    asyncio.run(agent.run())


if __name__ == "__main__":
    main()


