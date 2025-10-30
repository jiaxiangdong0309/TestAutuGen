#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MDReaderAgent 智能总结功能测试示例
演示如何使用增强版的MD文档智能分析器
"""

import asyncio
import sys
import pathlib

# 添加项目根目录到Python路径
project_root = pathlib.Path(__file__).parent.parent
sys.path.append(str(project_root))

from src.agents.simple_reader.md_reader_agent import MarkdownReaderAgent

async def demo_intelligent_reader():
    """演示智能阅读器功能"""
    print("🤖 MDReaderAgent 智能总结功能演示")
    print("=" * 50)

    # 创建两个不同模型的智能体
    agents = {
        "GLM模型": MarkdownReaderAgent(name="GLMReader", model_type="glm"),
        "Kimi模型": MarkdownReaderAgent(name="KimiReader", model_type="kimi")
    }

    # 测试文档
    test_file = "test_sample.md"

    for model_name, agent in agents.items():
        print(f"\n🧪 测试 {model_name}")
        print("-" * 30)

        try:
            # 读取文档
            content = await agent.read_markdown_file(test_file)

            if content and agent.model_client:
                # AI总结
                summary = await agent.summarize_content(content, test_file)

                if summary:
                    print("✅ 智能总结完成")
                    print(f"📋 总结长度: {len(summary)} 字符")
                    print(f"📄 原文长度: {len(content)} 字符")
                    print(f"📊 压缩比: {len(summary)/len(content)*100:.1f}%")
                else:
                    print("❌ 总结失败")
            else:
                print("❌ 文件读取失败或模型未初始化")

        except Exception as e:
            print(f"❌ 测试出错: {e}")

    print("\n🎉 演示完成!")

async def test_different_files():
    """测试不同类型文档"""
    print("\n📁 测试不同类型文档分析")
    print("=" * 50)

    # 查找项目中的一些markdown文件
    test_files = [
        "README.md",
        "CLAUDE.md",
        "requirements.txt"  # 这个会失败，因为我们只处理.md文件
    ]

    agent = MarkdownReaderAgent(name="MultiFileReader", model_type="glm")

    for file_path in test_files:
        print(f"\n📖 测试文件: {file_path}")

        try:
            content = await agent.read_markdown_file(file_path)

            if content and agent.model_client:
                # 对于大文件，只总结前2000字符
                summary_text = content[:2000] if len(content) > 2000 else content
                summary = await agent.summarize_content(summary_text, file_path)

                if summary:
                    print("✅ 分析成功")
                    # 只显示总结的前150字符
                    print(f"📋 预览: {summary[:150]}...")
                else:
                    print("❌ 分析失败")
            else:
                print("⚠️ 文件无法读取（可能是非.md文件或不存在）")

        except Exception as e:
            print(f"❌ 处理出错: {e}")

async def main():
    """主演示函数"""
    try:
        # 演示智能阅读功能
        await demo_intelligent_reader()

        # 测试不同文件
        await test_different_files()

        print("\n🌟 MDReaderAgent 增强版功能总结:")
        print("1. ✅ 支持GLM和Kimi双模型")
        print("2. ✅ 智能文档内容总结")
        print("3. ✅ 结构化分析输出")
        print("4. ✅ 完善的错误处理")
        print("5. ✅ 友好的用户界面")

    except Exception as e:
        print(f"❌ 演示过程中发生错误: {e}")

if __name__ == "__main__":
    asyncio.run(main())