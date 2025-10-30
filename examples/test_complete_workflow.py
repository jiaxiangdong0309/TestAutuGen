"""
完整工作流程测试
测试基于GraphRAG的多智能体需求分析系统的端到端功能
"""

import asyncio
import sys
import json
from pathlib import Path

# 添加src目录到Python路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from agents.product_analyst_agent import ProductAnalystAgent
from agents.human_collaboration_manager import RequirementsCollaborationInterface


async def test_product_analyst_only():
    """测试仅AI分析功能"""
    print("🔬 测试1: 产品分析师AI功能")
    print("=" * 60)

    try:
        agent = ProductAnalystAgent()
        await agent.initialize()

        # 示例PRD - 故意设计有一些问题
        prd_with_issues = """
        # 智能家居控制APP需求文档

        ## 项目概述
        我们要做一个智能家居控制APP。

        ## 功能需求
        ### 1. 用户功能
        用户可以登录，控制家电

        ### 2. 设备控制
        能控制灯、空调、电视

        ### 3. 场景模式
        一键切换不同场景

        ## 技术要求
        要快，要安全
        """

        result = await agent.analyze_prd(prd_with_issues, "smart_home_app_test")

        if result.get("success"):
            print("✅ AI分析成功")
            print(f"📊 完整性评分: {result['basic_analysis']['completeness_score']:.1f}/100")
            print(f"👥 用户角色: {len(result['basic_analysis']['user_roles'])} 个")
            print(f"🔧 功能特性: {len(result['basic_analysis']['features'])} 个")
            print(f"📋 需求点: {len(result['basic_analysis']['requirements'])} 个")
            print(f"⚠️ 约束条件: {len(result['basic_analysis']['constraints'])} 个")
            print(f"🚨 发现问题: {len(result['issues'])} 个")

            # 显示问题摘要
            if result['issues']:
                print("\n📋 发现的主要问题:")
                for issue in result['issues'][:3]:  # 显示前3个问题
                    print(f"  • {issue['title']}")
        else:
            print("❌ AI分析失败")
            print(f"错误: {result.get('error')}")

        return result.get("success", False)

    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False


async def test_question_generation():
    """测试问题生成功能"""
    print("\n🤔 测试2: 问题生成功能")
    print("=" * 60)

    try:
        agent = ProductAnalystAgent()
        await agent.initialize()

        # 使用一个更完整的PRD
        complete_prd = """
        # 健身管理APP需求文档

        ## 1. 项目背景
        为了帮助用户更好地管理健身计划，开发一款健身管理APP。

        ## 2. 目标用户
        健身爱好者、健身教练、健身房管理者

        ## 3. 核心功能
        ### 3.1 用户管理
        - 用户注册登录
        - 个人资料管理
        - 健身目标设定

        ### 3.2 训练计划
        - 制定训练计划
        - 记录训练数据
        - 分析训练效果

        ### 3.3 社交功能
        - 好友系统
        - 动态分享
        - 互动评论

        ## 4. 技术要求
        - 支持iOS和Android
        - 数据同步
        - 离线功能

        ## 5. 商业模式
        - 免费版 + 付费会员
        - 健身教练服务
        """

        result = await agent.analyze_prd(complete_prd, "fitness_app_test")

        if result.get("success"):
            # 生成问题清单
            questions = await agent.generate_questions_for_product_manager(result)

            print("✅ 问题生成成功")
            print(f"📝 生成了 {len(questions)} 个问题")
            print("\n💭 示例问题:")
            for i, question in enumerate(questions[:3], 1):
                print(f"  {i}. {question}")

            return len(questions) > 0
        else:
            print("❌ 问题生成失败")
            return False

    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False


async def test_collaboration_interface():
    """测试协作接口（非交互模式）"""
    print("\n🤝 测试3: 协作接口功能")
    print("=" * 60)

    try:
        collaboration = RequirementsCollaborationInterface()

        # 使用一个简单的PRD进行快速分析测试
        simple_prd = """
        # 任务管理工具需求

        ## 功能
        用户可以创建任务、设置截止日期、标记完成状态

        ## 用户
        个人用户、团队用户

        ## 要求
        支持多平台、数据同步
        """

        # 测试快速分析功能
        result = await collaboration.quick_analysis_only(simple_prd, "task_manager_test")

        if result.get("success"):
            print("✅ 快速分析成功")
            print(f"📊 完整性评分: {result['basic_analysis']['completeness_score']:.1f}/100")
            print(f"🚨 发现问题: {len(result['issues'])} 个")
            return True
        else:
            print("❌ 快速分析失败")
            return False

    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False


async def test_end_to_end_simulation():
    """模拟端到端流程测试"""
    print("\n🚀 测试4: 端到端流程模拟")
    print("=" * 60)

    try:
        # 创建一个完整的测试场景
        test_scenarios = [
            {
                "name": "电商购物车功能",
                "prd": """
                # 电商购物车功能需求

                ## 项目概述
                为电商平台添加购物车功能

                ## 核心功能
                - 添加商品到购物车
                - 修改商品数量
                - 删除购物车商品
                - 购物车结算

                ## 用户类型
                普通用户、VIP用户

                ## 技术要求
                - 响应时间 < 2秒
                - 支持移动端
                """,
                "expected_issues": 3  # 预期至少发现3个问题
            },
            {
                "name": "用户权限管理",
                "prd": """
                # 用户权限管理系统

                ## 功能
                用户登录、角色管理、权限控制

                ## 要求
                安全、可靠
                """,
                "expected_issues": 5  # 预期至少发现5个问题（这个PRD很简单）
            }
        ]

        agent = ProductAnalystAgent()
        await agent.initialize()

        success_count = 0

        for scenario in test_scenarios:
            print(f"\n📋 测试场景: {scenario['name']}")
            print("-" * 40)

            result = await agent.analyze_prd(scenario['prd'], f"test_{scenario['name']}")

            if result.get("success"):
                issues_count = len(result.get('issues', []))
                print(f"✅ 分析成功，发现 {issues_count} 个问题")

                if issues_count >= scenario['expected_issues']:
                    print(f"✅ 达到预期（至少{scenario['expected_issues']}个问题）")
                    success_count += 1
                else:
                    print(f"⚠️ 未达到预期（需要至少{scenario['expected_issues']}个问题）")
            else:
                print("❌ 分析失败")

        print(f"\n📊 端到端测试结果: {success_count}/{len(test_scenarios)} 个场景通过")
        return success_count == len(test_scenarios)

    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False


async def test_integration_points():
    """测试集成点"""
    print("\n🔌 测试5: 系统集成点")
    print("=" * 60)

    integration_tests = []

    try:
        # 测试1: 智能体初始化
        agent = ProductAnalystAgent()
        await agent.initialize()
        integration_tests.append(("智能体初始化", True))

        # 测试2: GraphRAG工具
        from tools.graphrag_tools_v2 import GraphRAGToolV2
        graphrag_tool = GraphRAGToolV2("data/integration_test")
        await graphrag_tool.initialize()
        integration_tests.append(("GraphRAG工具", True))

        # 测试3: 协作管理器
        from agents.human_collaboration_manager import HumanCollaborationManager
        manager = HumanCollaborationManager(agent)
        integration_tests.append(("协作管理器", True))

        # 测试4: 协作接口
        interface = RequirementsCollaborationInterface()
        integration_tests.append(("协作接口", True))

        # 显示结果
        passed = sum(1 for _, result in integration_tests if result)
        total = len(integration_tests)

        print(f"📊 集成测试结果: {passed}/{total} 个集成点通过")

        for name, result in integration_tests:
            status = "✅" if result else "❌"
            print(f"  {status} {name}")

        return passed == total

    except Exception as e:
        print(f"❌ 集成测试异常: {e}")
        return False


async def run_all_tests():
    """运行所有测试"""
    print("🧪 基于GraphRAG的多智能体需求分析系统 - 完整测试")
    print("=" * 80)
    print("测试时间:", asyncio.get_event_loop().time())
    print()

    tests = [
        ("产品分析师AI功能", test_product_analyst_only),
        ("问题生成功能", test_question_generation),
        ("协作接口功能", test_collaboration_interface),
        ("端到端流程模拟", test_end_to_end_simulation),
        ("系统集成点", test_integration_points),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            print(f"\n{'='*20} {test_name} {'='*20}")
            if await test_func():
                passed += 1
                print(f"✅ {test_name} - 通过")
            else:
                print(f"❌ {test_name} - 失败")
        except Exception as e:
            print(f"❌ {test_name} - 异常: {e}")

    # 最终结果
    print("\n" + "=" * 80)
    print("🏁 测试完成")
    print(f"📊 总体结果: {passed}/{total} 个测试通过")

    if passed == total:
        print("🎉 所有测试通过！系统准备就绪")
        print("\n✨ 系统功能:")
        print("  ✓ PRD文档智能分析")
        print("  ✓ 问题识别和建议生成")
        print("  ✓ GraphRAG知识图谱集成")
        print("  ✓ 人机协作对话流程")
        print("  ✓ 历史经验检索和复用")
        print("\n🚀 可以开始实际使用了！")
    else:
        print("⚠️ 部分测试失败，请检查相关模块")

    return passed == total


async def demonstrate_usage():
    """演示系统使用"""
    print("\n" + "=" * 80)
    print("📖 系统使用演示")
    print("=" * 80)

    print("""
1. 基础AI分析模式:
   collaboration = RequirementsCollaborationInterface()
   result = await collaboration.quick_analysis_only(prd_content, project_name)

2. 人机协作模式:
   result = await collaboration.analyze_requirements_with_human(prd_content, project_name)
   # 系统会与您进行对话，逐步确认需求细节

3. 独立智能体模式:
   agent = ProductAnalystAgent()
   result = await agent.analyze_prd(prd_content, project_name)
   questions = await agent.generate_questions_for_product_manager(result)

4. 自定义协作流程:
   manager = HumanCollaborationManager(product_analyst)
   result = await manager.start_collaboration(prd_content, project_name)
""")


if __name__ == "__main__":
    # 运行所有测试
    success = asyncio.run(run_all_tests())

    # 演示使用方法
    asyncio.run(demonstrate_usage())

    # 退出
    sys.exit(0 if success else 1)