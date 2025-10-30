"""
GraphRAG基础功能测试
验证知识图谱工具的基本功能
"""

import asyncio
import sys
from pathlib import Path

# 添加src目录到Python路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from tools.graphrag_tools import GraphRAGTool
from graphrag.builder import KnowledgeGraphBuilder


async def test_graphrag_initialization():
    """测试GraphRAG工具初始化"""
    print("🔧 测试GraphRAG工具初始化...")

    tool = GraphRAGTool()
    await tool.initialize()

    if tool.is_initialized:
        print("✅ GraphRAG工具初始化成功")
        return True
    else:
        print("❌ GraphRAG工具初始化失败")
        return False


async def test_basic_search():
    """测试基础搜索功能"""
    print("\n🔍 测试基础搜索功能...")

    tool = GraphRAGTool()
    await tool.initialize()

    # 测试搜索
    results = await tool.search_knowledge("用户权限管理", "test_project")
    print(f"📊 搜索结果数量: {len(results)}")

    if isinstance(results, list):
        print("✅ 搜索功能正常")
        return True
    else:
        print("❌ 搜索功能异常")
        return False


async def test_knowledge_builder():
    """测试知识图谱构建器"""
    print("\n🏗️ 测试知识图谱构建器...")

    builder = KnowledgeGraphBuilder()

    # 示例PRD内容
    sample_prd = """
    # 电商平台需求文档

    ## 1. 项目概述
    开发一个B2C电商平台，支持商品展示、购物车、订单管理等功能。

    ## 2. 用户角色
    - 普通用户：可以浏览商品、下单购买
    - 商家：可以发布商品、管理订单
    - 管理员：可以管理用户和商品

    ## 3. 核心功能
    ### 3.1 商品管理
    支持商品分类、价格管理、库存管理。

    ### 3.2 购物车功能
    用户可以将商品添加到购物车，支持数量修改。

    ### 3.3 订单处理
    支持订单创建、支付、发货、收货确认流程。

    ## 4. 非功能需求
    - 响应时间小于3秒
    - 支持1000并发用户
    - 数据备份频率：每天一次
    """

    try:
        # 测试文档预处理
        processed = await builder._preprocess_prd(sample_prd)
        print("✅ PRD文档预处理成功")

        # 测试文档分段
        segments = await builder._segment_document(processed)
        print(f"✅ 文档分段成功，共 {len(segments)} 个段落")

        # 测试实体提取
        for segment in segments:
            entities = builder._extract_entities_from_text(segment["content"])
            requirements = builder._extract_requirements_from_text(segment["content"])
            print(f"📋 段落 '{segment['section']}': {len(entities)} 个实体, {len(requirements)} 个需求")

        return True

    except Exception as e:
        print(f"❌ 知识图谱构建器测试失败: {e}")
        return False


async def test_project_management():
    """测试项目管理功能"""
    print("\n📁 测试项目管理功能...")

    builder = KnowledgeGraphBuilder()

    try:
        # 测试列出项目
        projects = await builder.list_projects()
        print(f"📂 当前项目列表: {projects}")

        # 测试获取项目信息
        if projects:
            project_info = await builder.get_project_info(projects[0])
            if project_info:
                print(f"✅ 项目信息获取成功: {project_info.get('project_name')}")
            else:
                print("⚠️ 项目信息为空")
        else:
            print("📝 暂无项目")

        print("✅ 项目管理功能正常")
        return True

    except Exception as e:
        print(f"❌ 项目管理功能测试失败: {e}")
        return False


async def test_tool_functions():
    """测试AutoGen工具函数"""
    print("\n🛠️ 测试AutoGen工具函数...")

    try:
        from tools.graphrag_tools import search_knowledge_base, get_historical_solutions, add_project_knowledge

        # 测试搜索知识库函数
        search_result = await search_knowledge_base("用户管理", "test_project")
        print("✅ search_knowledge_base 函数测试通过")

        # 测试获取历史解决方案函数
        history_result = await get_historical_solutions("用户权限控制", "test_project")
        print("✅ get_historical_solutions 函数测试通过")

        # 测试添加项目知识函数
        add_result = await add_project_knowledge("decision", "采用RBAC权限模型", "test_project")
        print("✅ add_project_knowledge 函数测试通过")

        return True

    except Exception as e:
        print(f"❌ AutoGen工具函数测试失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("🚀 开始GraphRAG基础功能测试\n")

    tests = [
        ("GraphRAG工具初始化", test_graphrag_initialization),
        ("基础搜索功能", test_basic_search),
        ("知识图谱构建器", test_knowledge_builder),
        ("项目管理功能", test_project_management),
        ("AutoGen工具函数", test_tool_functions),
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
        print("🎉 所有测试通过！GraphRAG基础功能工作正常")
    else:
        print("⚠️ 部分测试失败，请检查错误信息")

    return passed == total


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    sys.exit(0 if success else 1)