"""
GraphRAG v2.7.0 基础功能测试
验证使用CLI接口的GraphRAG工具
"""

import asyncio
import sys
from pathlib import Path

# 添加src目录到Python路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from tools.graphrag_tools_v2 import GraphRAGToolV2


async def test_initialization():
    """测试GraphRAG工具初始化"""
    print("🔧 测试GraphRAG工具v2初始化...")

    try:
        tool = GraphRAGToolV2("data/test_workspace")
        await tool.initialize()

        if tool.is_initialized:
            print("✅ GraphRAG工具v2初始化成功")
            return True
        else:
            print("❌ GraphRAG工具v2初始化失败")
            return False

    except Exception as e:
        print(f"❌ GraphRAG工具v2初始化异常: {e}")
        return False


async def test_config_creation():
    """测试配置文件创建"""
    print("\n📝 测试配置文件创建...")

    try:
        workspace_dir = Path("data/test_workspace")

        # 检查必要文件是否存在
        settings_file = workspace_dir / "settings.yaml"
        env_file = workspace_dir / ".env"
        prompts_dir = workspace_dir / "prompts"

        files_exist = all([
            settings_file.exists(),
            env_file.exists(),
            prompts_dir.exists(),
            (prompts_dir / "extract_graph.txt").exists(),
            (prompts_dir / "summarize_descriptions.txt").exists()
        ])

        if files_exist:
            print("✅ 配置文件创建成功")
            print(f"📁 工作空间: {workspace_dir.absolute()}")
            return True
        else:
            print("❌ 配置文件创建不完整")
            return False

    except Exception as e:
        print(f"❌ 配置文件创建测试异常: {e}")
        return False


async def test_prd_processing():
    """测试PRD文档处理"""
    print("\n📄 测试PRD文档处理...")

    try:
        tool = GraphRAGToolV2("data/test_workspace")

        # 示例PRD内容
        sample_prd = """
# 电商购物车功能需求文档

## 1. 功能概述
为电商平台添加购物车功能，支持商品添加、数量修改、删除等操作。

## 2. 用户角色
- 普通用户：可以使用购物车功能
- VIP用户：享受购物车相关优惠

## 3. 核心功能
### 3.1 添加商品到购物车
用户可以浏览商品时点击"加入购物车"按钮

### 3.2 购物车管理
- 查看购物车商品列表
- 修改商品数量
- 删除购物车商品
- 清空购物车

### 3.3 购物车结算
支持从购物车直接进入结算流程

## 4. 技术约束
- 购物车数据需要持久化存储
- 需要支持移动端和PC端
- 响应时间应小于2秒

## 5. 风险评估
- 购物车数据同步问题
- 库存变化时的价格更新
"""

        # 保存测试PRD
        input_dir = Path("data/test_workspace/input")
        input_dir.mkdir(parents=True, exist_ok=True)

        prd_file = input_dir / "test_cart_prd.txt"
        with open(prd_file, 'w', encoding='utf-8') as f:
            f.write(sample_prd)

        print(f"✅ PRD文档保存成功: {prd_file}")
        print(f"📊 文档字数: {len(sample_prd)} 字符")
        return True

    except Exception as e:
        print(f"❌ PRD文档处理测试异常: {e}")
        return False


async def test_knowledge_base_functions():
    """测试知识库相关函数"""
    print("\n🗄️ 测试知识库函数...")

    try:
        from tools.graphrag_tools_v2 import (
            search_knowledge_graph,
            build_prd_knowledge_graph,
            get_requirement_history
        )

        # 测试搜索函数（即使没有构建知识图谱）
        search_result = await search_knowledge_graph("购物车功能", "local")
        print("✅ search_knowledge_graph 函数测试通过")

        # 测试构建知识图谱函数
        build_result = await build_prd_knowledge_graph("测试PRD内容", "test_project")
        print("✅ build_prd_knowledge_graph 函数测试通过")
        print(f"📝 构建结果: {build_result}")

        # 测试获取历史函数
        history_result = await get_requirement_history("购物车功能")
        print("✅ get_requirement_history 函数测试通过")

        return True

    except Exception as e:
        print(f"❌ 知识库函数测试异常: {e}")
        return False


async def test_workspace_structure():
    """测试工作空间结构"""
    print("\n🏗️ 测试工作空间结构...")

    try:
        workspace_dir = Path("data/test_workspace")

        expected_structure = {
            "input": workspace_dir / "input",
            "output": workspace_dir / "output",
            "cache": workspace_dir / "cache",
            "prompts": workspace_dir / "prompts",
            "settings.yaml": workspace_dir / "settings.yaml",
            ".env": workspace_dir / ".env"
        }

        structure_valid = True
        for name, path in expected_structure.items():
            if path.exists():
                print(f"✅ {name}: 存在")
            else:
                print(f"❌ {name}: 缺失")
                structure_valid = False

        if structure_valid:
            print("✅ 工作空间结构验证通过")
        else:
            print("⚠️ 工作空间结构不完整")

        return structure_valid

    except Exception as e:
        print(f"❌ 工作空间结构测试异常: {e}")
        return False


async def cleanup():
    """清理测试文件"""
    print("\n🧹 清理测试文件...")

    try:
        import shutil
        test_workspace = Path("data/test_workspace")
        if test_workspace.exists():
            shutil.rmtree(test_workspace)
            print("✅ 测试工作空间清理完成")
        else:
            print("📝 测试工作空间不存在，无需清理")

    except Exception as e:
        print(f"⚠️ 清理过程中出现警告: {e}")


async def main():
    """主测试函数"""
    print("🚀 开始GraphRAG v2.7.0基础功能测试\n")

    tests = [
        ("工具初始化", test_initialization),
        ("配置文件创建", test_config_creation),
        ("工作空间结构", test_workspace_structure),
        ("PRD文档处理", test_prd_processing),
        ("知识库函数", test_knowledge_base_functions),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if await test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")

    print(f"\n📊 测试结果: {passed}/{total} 通过")

    if passed == total:
        print("🎉 所有测试通过！GraphRAG v2工具可以正常使用")
        print("\n📋 下一步:")
        print("1. 可以开始集成到AutoGen智能体中")
        print("2. 创建ProductAnalystAgent集成GraphRAG")
        print("3. 实现人机协作对话流程")
    else:
        print("⚠️ 部分测试失败，请检查错误信息")

    # 清理测试文件
    await cleanup()

    return passed == total


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    sys.exit(0 if success else 1)