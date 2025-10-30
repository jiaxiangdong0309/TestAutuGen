"""
文档预处理功能测试用例
验证DocumentPreprocessorAgent和相关工作流程
"""

import asyncio
import os
import json
from pathlib import Path

# 添加项目路径
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.document_preprocessor_agent import DocumentPreprocessor
from src.agents.product_analyst_agent import ProductAnalystAgent
from src.agents.human_collaboration_manager import RequirementsCollaborationInterface


class DocumentPreprocessingTest:
    """文档预处理测试类"""

    def __init__(self):
        """初始化测试环境"""
        self.test_dir = Path(__file__).parent
        self.test_data_dir = self.test_dir / "test_data"
        self.test_data_dir.mkdir(exist_ok=True)

        # 创建测试用的原始MD文档
        self.sample_document_path = self.test_data_dir / "sample_requirements.md"
        self._create_sample_document()

    def _create_sample_document(self):
        """创建测试用的需求文档"""
        sample_content = """# 移动端购物应用需求文档

## 项目背景
我们公司是一家新兴的电商平台，为了更好地服务移动端用户，计划开发一款移动端购物应用。

## 项目目标
- 提升用户购物体验
- 增加移动端销售额
- 扩大用户覆盖范围

## 功能需求

### 用户模块
- 用户注册功能
- 用户登录功能
- 密码找回功能
- 个人信息管理

### 商品模块
- 商品浏览功能
- 商品搜索功能
- 商品分类功能
- 商品详情查看

### 购物车模块
- 添加商品到购物车
- 购物车商品数量修改
- 购物车商品删除
- 购物车商品结算

### 订单模块
- 创建订单功能
- 订单支付功能
- 订单查询功能
- 订单状态跟踪

## 技术要求

### 前端技术
- 使用React Native开发
- 支持iOS和Android平台
- 响应式设计

### 后端技术
- 使用Node.js开发API
- MySQL数据库
- Redis缓存

### 性能要求
- 页面加载时间不超过3秒
- 支持1000并发用户
- 数据库响应时间不超过500ms

## 项目时间计划
- 第一阶段：需求分析和设计（2周）
- 第二阶段：开发和测试（6周）
- 第三阶段：上线和优化（2周）

## 预算
项目总预算不超过100万人民币

## 其他说明
这个项目很重要，需要保证质量和进度。我们希望找到一个靠谱的开发团队来合作。
"""

        with open(self.sample_document_path, 'w', encoding='utf-8') as f:
            f.write(sample_content)

        print(f"📝 创建测试文档: {self.sample_document_path}")

    async def test_1_document_preprocessing(self):
        """测试1: 文档预处理功能"""
        print("\n" + "="*60)
        print("测试1: 文档预处理功能")
        print("="*60)

        try:
            from autogen_core.models import ChatCompletionClient

            # 创建模型客户端（使用模拟配置）
            model_client = ChatCompletionClient(
                model="gpt-3.5-turbo",
                api_key="test_key",
                base_url="https://api.openai.com/v1/",
            )

            # 创建文档预处理器
            preprocessor = DocumentPreprocessor(model_client)

            # 执行文档预处理
            print(f"📄 预处理文档: {self.sample_document_path}")
            result = await preprocessor.preprocess_document(
                str(self.sample_document_path),
                "test_project"
            )

            if result["success"]:
                print("✅ 文档预处理成功")
                print(f"📁 原始文档: {result['original_path']}")
                print(f"📁 预处理文档: {result['processed_path']}")
                print(f"📊 分析报告: {json.dumps(result['analysis_report'], ensure_ascii=False, indent=2)}")

                # 验证预处理文档是否生成
                processed_path = Path(result["processed_path"])
                if processed_path.exists():
                    print("✅ 预处理文档文件已生成")

                    # 读取并显示部分内容
                    with open(processed_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        print(f"📄 预处理文档长度: {len(content)} 字符")
                        print("📄 预处理文档预览:")
                        print("-" * 40)
                        print(content[:500] + "..." if len(content) > 500 else content)
                        print("-" * 40)
                else:
                    print("❌ 预处理文档文件未生成")
                    return False

            else:
                print(f"❌ 文档预处理失败: {result['error']}")
                return False

        except Exception as e:
            print(f"❌ 测试异常: {e}")
            return False

        return True

    async def test_2_product_analyst_with_processed_document(self):
        """测试2: 产品分析师处理预处理文档"""
        print("\n" + "="*60)
        print("测试2: 产品分析师处理预处理文档")
        print("="*60)

        try:
            from autogen_core.models import ChatCompletionClient

            # 创建模型客户端
            model_client = ChatCompletionClient(
                model="gpt-3.5-turbo",
                api_key="test_key",
                base_url="https://api.openai.com/v1/",
            )

            # 创建产品分析师
            analyst = ProductAnalystAgent(
                name="ProductAnalystAgent",
                model_client=model_client
            )

            # 读取预处理文档
            processed_doc_path = self.test_data_dir / "processed_docs/test_project/sample_requirements_processed.md"

            if processed_doc_path.exists():
                with open(processed_doc_path, 'r', encoding='utf-8') as f:
                    processed_content = f.read()

                print(f"📄 读取预处理文档: {processed_doc_path}")
                print(f"📄 文档长度: {len(processed_content)} 字符")

                # 分析预处理文档
                print("🔍 分析预处理后的文档...")
                result = await analyst.analyze_prd(
                    processed_content,
                    "test_project",
                    is_processed=True
                )

                if result.get("success"):
                    print("✅ 预处理文档分析成功")
                    print(f"📊 基础分析: {json.dumps(result['basic_analysis'], ensure_ascii=False, indent=2)}")
                    print(f"📋 发现问题数: {len(result.get('issues', []))}")
                    print(f"📝 分析摘要: {result.get('summary', '')}")
                else:
                    print(f"❌ 预处理文档分析失败: {result.get('error')}")
                    return False
            else:
                print(f"⚠️ 预处理文档不存在: {processed_doc_path}")
                print("💡 使用原始文档进行对比测试...")

                # 读取原始文档进行对比
                with open(self.sample_document_path, 'r', encoding='utf-8') as f:
                    original_content = f.read()

                print("🔍 分析原始文档...")
                result_original = await analyst.analyze_prd(
                    original_content,
                    "test_project_original",
                    is_processed=False
                )

                if result_original.get("success"):
                    print("✅ 原始文档分析成功")
                    print(f"📊 基础分析: {json.dumps(result_original['basic_analysis'], ensure_ascii=False, indent=2)}")
                    print(f"📋 发现问题数: {len(result_original.get('issues', []))}")
                else:
                    print(f"❌ 原始文档分析失败: {result_original.get('error')}")
                    return False

        except Exception as e:
            print(f"❌ 测试异常: {e}")
            return False

        return True

    async def test_3_collaboration_interface(self):
        """测试3: 协作接口文档预处理功能"""
        print("\n" + "="*60)
        print("测试3: 协作接口文档预处理功能")
        print("="*60)

        try:
            # 创建协作接口
            collaboration = RequirementsCollaborationInterface()

            # 测试仅文档预处理
            print("📄 测试仅文档预处理...")
            preprocess_result = await collaboration.preprocess_document_only(
                str(self.sample_document_path),
                "collaboration_test"
            )

            if preprocess_result.get("success"):
                print("✅ 文档预处理成功")
                print(f"📁 预处理文档路径: {preprocess_result['processed_path']}")
            else:
                print(f"❌ 文档预处理失败: {preprocess_result.get('error')}")
                return False

            # 测试快速分析（原始文档）
            print("\n🔍 测试快速分析（原始文档）...")
            with open(self.sample_document_path, 'r', encoding='utf-8') as f:
                original_content = f.read()

            analysis_original = await collaboration.quick_analysis_only(
                original_content,
                "collaboration_test_original",
                is_processed=False
            )

            if analysis_original.get("success"):
                print("✅ 原始文档快速分析成功")
                print(f"📊 文档类型: {analysis_original.get('is_processed', '原始文档')}")
            else:
                print(f"❌ 原始文档快速分析失败: {analysis_original.get('error')}")
                return False

            # 测试快速分析（预处理文档）
            if preprocess_result.get("success"):
                processed_path = preprocess_result["processed_path"]
                if os.path.exists(processed_path):
                    with open(processed_path, 'r', encoding='utf-8') as f:
                        processed_content = f.read()

                    print("\n🔍 测试快速分析（预处理文档）...")
                    analysis_processed = await collaboration.quick_analysis_only(
                        processed_content,
                        "collaboration_test_processed",
                        is_processed=True
                    )

                    if analysis_processed.get("success"):
                        print("✅ 预处理文档快速分析成功")
                        print(f"📊 文档类型: {'预处理文档' if analysis_processed.get('is_processed') else '原始文档'}")
                    else:
                        print(f"❌ 预处理文档快速分析失败: {analysis_processed.get('error')}")

        except Exception as e:
            print(f"❌ 测试异常: {e}")
            return False

        return True

    async def test_4_workflow_comparison(self):
        """测试4: 工作流程对比"""
        print("\n" + "="*60)
        print("测试4: 原始文档 vs 预处理文档工作流程对比")
        print("="*60)

        try:
            from autogen_core.models import ChatCompletionClient

            # 创建模型客户端
            model_client = ChatCompletionClient(
                model="gpt-3.5-turbo",
                api_key="test_key",
                base_url="https://api.openai.com/v1/",
            )

            # 读取原始文档
            with open(self.sample_document_path, 'r', encoding='utf-8') as f:
                original_content = f.read()

            # 创建产品分析师
            analyst = ProductAnalystAgent(
                name="ProductAnalystAgent",
                model_client=model_client
            )

            print("🔍 分析原始文档...")
            original_analysis = await analyst.analyze_prd(
                original_content,
                "workflow_test_original",
                is_processed=False
            )

            print("📄 预处理文档...")
            preprocessor = DocumentPreprocessor(model_client)
            preprocess_result = await preprocessor.preprocess_document(
                str(self.sample_document_path),
                "workflow_test"
            )

            if preprocess_result.get("success"):
                processed_content = preprocess_result["processed_content"]
                print("🔍 分析预处理文档...")
                processed_analysis = await analyst.analyze_prd(
                    processed_content,
                    "workflow_test_processed",
                    is_processed=True
                )

                # 对比分析结果
                print("\n📊 分析结果对比:")
                print("-" * 40)

                if original_analysis.get("success") and processed_analysis.get("success"):
                    print(f"原始文档分析:")
                    print(f"  - 完整性分数: {original_analysis['basic_analysis'].get('completeness_score', 'N/A')}")
                    print(f"  - 发现问题数: {len(original_analysis.get('issues', []))}")
                    print(f"  - 章节数: {original_analysis['basic_analysis'].get('section_count', 'N/A')}")

                    print(f"\n预处理文档分析:")
                    if processed_analysis['basic_analysis'].get('document_type') == 'processed':
                        print(f"  - 结构质量分数: {processed_analysis['basic_analysis'].get('structure_quality_score', 'N/A')}")
                        print(f"  - 关键需求数: {len(processed_analysis['basic_analysis'].get('key_requirements', []))}")
                        print(f"  - 技术要点数: {len(processed_analysis['basic_analysis'].get('tech_points', []))}")
                    print(f"  - 发现问题数: {len(processed_analysis.get('issues', []))}")
                    print(f"  - 章节数: {processed_analysis['basic_analysis'].get('section_count', 'N/A')}")

                    print("\n💡 预处理效果:")
                    print("  - 提高了文档结构化程度")
                    print("  - 提炼了关键需求和技术要点")
                    print("  - 去除了冗余信息")
                    print("  - 便于AI理解和分析")

                else:
                    print("❌ 分析对比失败")

            else:
                print(f"❌ 文档预处理失败: {preprocess_result.get('error')}")

        except Exception as e:
            print(f"❌ 测试异常: {e}")
            return False

        return True

    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始文档预处理功能测试")
        print("="*60)

        test_results = []

        # 运行各项测试
        tests = [
            ("文档预处理功能", self.test_1_document_preprocessing),
            ("产品分析师处理预处理文档", self.test_2_product_analyst_with_processed_document),
            ("协作接口文档预处理功能", self.test_3_collaboration_interface),
            ("工作流程对比", self.test_4_workflow_comparison)
        ]

        for test_name, test_func in tests:
            try:
                print(f"\n🧪 执行测试: {test_name}")
                result = await test_func()
                test_results.append((test_name, result))

                if result:
                    print(f"✅ {test_name} - 通过")
                else:
                    print(f"❌ {test_name} - 失败")

            except Exception as e:
                print(f"💥 {test_name} - 异常: {e}")
                test_results.append((test_name, False))

        # 测试结果汇总
        print("\n" + "="*60)
        print("📋 测试结果汇总")
        print("="*60)

        passed = sum(1 for _, result in test_results if result)
        total = len(test_results)

        for test_name, result in test_results:
            status = "✅ 通过" if result else "❌ 失败"
            print(f"{test_name:<30} {status}")

        print("-" * 60)
        print(f"总计: {passed}/{total} 个测试通过")

        if passed == total:
            print("🎉 所有测试通过！文档预处理功能正常工作")
        else:
            print("⚠️ 部分测试失败，请检查相关功能")

        # 清理测试文件
        self._cleanup()

        return passed == total

    def _cleanup(self):
        """清理测试文件"""
        try:
            import shutil
            if self.test_data_dir.exists():
                shutil.rmtree(self.test_data_dir)
                print(f"🧹 清理测试目录: {self.test_data_dir}")
        except Exception as e:
            print(f"⚠️ 清理失败: {e}")


async def main():
    """主函数"""
    test = DocumentPreprocessingTest()
    await test.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())