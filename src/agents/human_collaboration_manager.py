"""
人机协作对话流程管理器
管理产品经理与AI智能体之间的协作对话流程
"""

import json
import asyncio
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging

from autogen_agentchat.messages import TextMessage
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.conditions import TextMentionTermination

from .product_analyst_agent import ProductAnalystAgent
from .document_preprocessor_agent import DocumentPreprocessor

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConversationState(Enum):
    """对话状态枚举"""
    INITIALIZING = "initializing"
    ANALYZING = "analyzing"
    QUESTIONING = "questioning"
    ANSWERING = "answering"
    RE_ANALYZING = "re_analyzing"
    FINALIZING = "finalizing"
    COMPLETED = "completed"


@dataclass
class ConversationContext:
    """对话上下文"""
    project_name: str
    prd_content: str
    current_state: ConversationState
    analysis_result: Optional[Dict] = None
    questions_asked: List[str] = None
    answers_received: List[str] = None
    iteration_count: int = 0
    max_iterations: int = 5
    is_processed: bool = False  # 是否为预处理后的文档

    def __post_init__(self):
        if self.questions_asked is None:
            self.questions_asked = []
        if self.answers_received is None:
            self.answers_received = []


class HumanCollaborationManager:
    """
    人机协作对话流程管理器 - 支持文档预处理
    负责协调整个需求分析和确认流程
    """

    def __init__(self, product_analyst: ProductAnalystAgent, document_preprocessor: DocumentPreprocessor):
        """
        初始化协作管理器

        Args:
            product_analyst: 产品分析师智能体
            document_preprocessor: 文档预处理器
        """
        self.product_analyst = product_analyst
        self.document_preprocessor = document_preprocessor
        self.conversation_context = None
        self.conversation_history = []

        # 对话状态处理函数映射
        self.state_handlers = {
            ConversationState.INITIALIZING: self._handle_initializing,
            ConversationState.ANALYZING: self._handle_analyzing,
            ConversationState.QUESTIONING: self._handle_questioning,
            ConversationState.ANSWERING: self._handle_answering,
            ConversationState.RE_ANALYZING: self._handle_re_analyzing,
            ConversationState.FINALIZING: self._handle_finalizing,
            ConversationState.COMPLETED: self._handle_completed
        }

    async def start_collaboration_with_document(
        self,
        document_path: str,
        project_name: str = "current_project",
        use_preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        开始基于文档的人机协作流程（支持预处理）

        Args:
            document_path: 文档路径
            project_name: 项目名称
            use_preprocessing: 是否使用文档预处理

        Returns:
            Dict: 协作结果
        """
        try:
            # 1. 文档预处理（可选）
            if use_preprocessing:
                print("📄 开始文档预处理...")
                preprocess_result = await self.document_preprocessor.preprocess_document(
                    document_path, project_name
                )

                if not preprocess_result["success"]:
                    return {
                        "success": False,
                        "error": f"文档预处理失败: {preprocess_result['error']}",
                        "stage": "preprocessing"
                    }

                processed_content = preprocess_result["processed_content"]
                analysis_type = "预处理文档"
                print(f"✅ 文档预处理完成，生成路径: {preprocess_result['processed_path']}")
            else:
                # 直接读取原始文档
                with open(document_path, 'r', encoding='utf-8') as f:
                    processed_content = f.read()
                analysis_type = "原始文档"
                print(f"📄 直接读取{analysis_type}")

            # 2. 开始协作流程
            return await self.start_collaboration_with_content(
                processed_content, project_name, use_preprocessing
            )

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stage": "document_loading"
            }

    async def start_collaboration_with_content(
        self,
        content: str,
        project_name: str = "current_project",
        is_processed: bool = False
    ) -> Dict[str, Any]:
        """
        开始基于内容的人机协作流程

        Args:
            content: 文档内容
            project_name: 项目名称
            is_processed: 是否为预处理后的内容

        Returns:
            Dict: 协作结果
        """
        # 初始化对话上下文
        self.conversation_context = ConversationContext(
            project_name=project_name,
            prd_content=content,
            current_state=ConversationState.INITIALIZING
        )

        # 添加预处理标识到上下文
        self.conversation_context.is_processed = is_processed

        # 执行协作流程
        return await self._execute_collaboration_flow()

    async def start_collaboration(self, prd_content: str, project_name: str = "current_project") -> Dict[str, Any]:
        """
        开始人机协作流程

        Args:
            prd_content: PRD文档内容
            project_name: 项目名称

        Returns:
            Dict: 协作结果
        """
        # 初始化对话上下文
        self.conversation_context = ConversationContext(
            project_name=project_name,
            prd_content=prd_content,
            current_state=ConversationState.INITIALIZING
        )

        logger.info(f"🚀 开始项目 '{project_name}' 的人机协作需求分析")

        # 开始对话循环
        while self.conversation_context.current_state != ConversationState.COMPLETED:
            await self._process_current_state()

        return self._generate_final_result()

    async def _process_current_state(self):
        """处理当前状态"""
        state = self.conversation_context.current_state
        handler = self.state_handlers.get(state)

        if handler:
            await handler()
        else:
            logger.error(f"未找到状态处理器: {state}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    async def _handle_initializing(self):
        """处理初始化状态"""
        logger.info("🔧 初始化协作环境...")

        # 初始化智能体
        await self.product_analyst.initialize()

        # 转到分析状态
        self.conversation_context.current_state = ConversationState.ANALYZING

    async def _handle_analyzing(self):
        """处理分析状态"""
        logger.info("📊 执行AI需求分析...")

        try:
            # 执行PRD分析（支持预处理文档）
            analysis_result = await self.product_analyst.analyze_prd(
                self.conversation_context.prd_content,
                self.conversation_context.project_name,
                self.conversation_context.is_processed
            )

            self.conversation_context.analysis_result = analysis_result

            if analysis_result.get("success"):
                logger.info("✅ 需求分析完成")
                # 转到提问状态
                self.conversation_context.current_state = ConversationState.QUESTIONING
            else:
                logger.error("❌ 需求分析失败")
                self.conversation_context.current_state = ConversationState.COMPLETED

        except Exception as e:
            logger.error(f"❌ 需求分析过程中发生错误: {e}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    async def _handle_questioning(self):
        """处理提问状态"""
        logger.info("❓ 生成问题清单...")

        try:
            # 生成问题清单
            questions = await self.product_analyst.generate_questions_for_product_manager(
                self.conversation_context.analysis_result
            )

            self.conversation_context.questions_asked = questions

            # 显示问题清单
            await self._present_questions_to_user(questions)

            # 转到回答状态
            self.conversation_context.current_state = ConversationState.ANSWERING

        except Exception as e:
            logger.error(f"❌ 生成问题时发生错误: {e}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    async def _present_questions_to_user(self, questions: List[str]):
        """向用户展示问题清单"""
        print("\n" + "="*80)
        print("🤖 AI需求分析师:")
        print("我已经分析了你的PRD文档，发现了一些需要澄清的问题。")
        print("这些问题有助于我们确保需求的完整性和准确性。")
        print("\n📋 问题清单:")
        print("="*80)

        for i, question in enumerate(questions, 1):
            print(f"\n{i}. {question}")

        print("\n" + "="*80)
        print("💡 回答方式:")
        print("1. 你可以逐一回答每个问题")
        print("2. 也可以一次性回答所有问题")
        print("3. 如果某些问题暂时不确定，可以说'需要后续确认'")
        print("4. 回答完成后，请说'回答完毕'")

    async def _handle_answering(self):
        """处理回答状态"""
        logger.info("👤 等待产品经理回答...")

        try:
            # 获取用户回答
            answers = await self._collect_user_answers()

            self.conversation_context.answers_received = answers

            # 转到重新分析状态
            self.conversation_context.current_state = ConversationState.RE_ANALYZING

        except Exception as e:
            logger.error(f"❌ 收集回答时发生错误: {e}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    async def _collect_user_answers(self) -> List[str]:
        """收集用户回答"""
        print("\n请回答上述问题（回答完毕后请说'回答完毕'）：")

        answers = []
        current_answer = []

        while True:
            try:
                user_input = input("\n> ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ["回答完毕", "完毕", "完成", "done", "finish"]:
                    if current_answer:
                        answers.append(" ".join(current_answer))
                        current_answer = []
                    break

                # 检查是否是新的回答
                if user_input[0].isdigit() and '.' in user_input[:3]:
                    # 保存上一个回答
                    if current_answer:
                        answers.append(" ".join(current_answer))
                        current_answer = []
                    # 开始新回答
                    current_answer.append(user_input)
                else:
                    # 继续当前回答
                    current_answer.append(user_input)

            except KeyboardInterrupt:
                print("\n\n⚠️ 对话被中断")
                break
            except EOFError:
                print("\n\n⚠️ 输入结束")
                break

        # 保存最后一个回答
        if current_answer:
            answers.append(" ".join(current_answer))

        return answers

    async def _handle_re_analyzing(self):
        """处理重新分析状态"""
        logger.info("🔄 基于回答进行二次分析...")

        try:
            # 合并原始PRD和用户回答
            combined_content = self._combine_prd_and_answers()

            # 执行二次分析
            re_analysis_result = await self.product_analyst.analyze_prd(
                combined_content,
                f"{self.conversation_context.project_name}_iteration_{self.conversation_context.iteration_count + 1}"
            )

            # 检查是否还有新问题
            new_issues = re_analysis_result.get("issues", [])

            if len(new_issues) == 0 or self._should_stop_iteration():
                # 没有新问题或达到最大迭代次数，转到完成状态
                logger.info("✅ 需求确认完成")
                self.conversation_context.current_state = ConversationState.FINALIZING
            else:
                # 还有问题需要确认
                logger.info(f"发现 {len(new_issues)} 个新问题，继续确认...")
                self.conversation_context.iteration_count += 1
                self.conversation_context.analysis_result = re_analysis_result
                self.conversation_context.current_state = ConversationState.QUESTIONING

        except Exception as e:
            logger.error(f"❌ 重新分析时发生错误: {e}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    def _combine_prd_and_answers(self) -> str:
        """合并原始PRD和用户回答"""
        combined = self.conversation_context.prd_content
        combined += "\n\n# 产品经理补充说明\n\n"

        for i, answer in enumerate(self.conversation_context.answers_received, 1):
            combined += f"## 补充说明 {i}\n{answer}\n\n"

        return combined

    def _should_stop_iteration(self) -> bool:
        """判断是否应该停止迭代"""
        return (self.conversation_context.iteration_count >=
                self.conversation_context.max_iterations)

    async def _handle_finalizing(self):
        """处理完成状态"""
        logger.info("📋 生成最终报告...")

        try:
            # 生成协作报告
            collaboration_report = await self._generate_collaboration_report()

            self.conversation_context.collaboration_report = collaboration_report

            # 转到完成状态
            self.conversation_context.current_state = ConversationState.COMPLETED

        except Exception as e:
            logger.error(f"❌ 生成最终报告时发生错误: {e}")
            self.conversation_context.current_state = ConversationState.COMPLETED

    async def _generate_collaboration_report(self) -> Dict[str, Any]:
        """生成协作报告"""
        report = {
            "project_name": self.conversation_context.project_name,
            "collaboration_summary": {
                "iterations": self.conversation_context.iteration_count + 1,
                "questions_asked": len(self.conversation_context.questions_asked),
                "answers_received": len(self.conversation_context.answers_received)
            },
            "final_analysis": self.conversation_context.analysis_result,
            "recommendations": await self._generate_final_recommendations(),
            "next_steps": await self._generate_next_steps()
        }

        return report

    async def _generate_final_recommendations(self) -> List[str]:
        """生成最终建议"""
        recommendations = []

        # 基于分析结果生成建议
        if self.conversation_context.analysis_result:
            issues = self.conversation_context.analysis_result.get("issues", [])
            if issues:
                recommendations.append("建议在开发开始前，针对发现的高优先级问题进行详细讨论和确认")

            # 基于迭代次数生成建议
            if self.conversation_context.iteration_count > 2:
                recommendations.append("建议建立更完善的需求管理流程，减少后续的需求变更")

        recommendations.append("建议将确认后的需求文档分享给所有相关利益方，确保理解一致")
        recommendations.append("建议建立需求跟踪机制，监控需求的实现情况")

        return recommendations

    async def _generate_next_steps(self) -> List[str]:
        """生成下一步行动"""
        next_steps = [
            "1. 完善PRD文档，整合本次协作确认的内容",
            "2. 组织需求评审会议，邀请技术、设计、测试等相关方参与",
            "3. 制定详细的项目计划和里程碑",
            "4. 开始技术架构设计和原型开发"
        ]

        # 基于发现的问题类型添加特定步骤
        if self.conversation_context.analysis_result:
            issues = self.conversation_context.analysis_result.get("issues", [])
            has_high_priority = any(issue.get("severity") == "high" for issue in issues)
            if has_high_priority:
                next_steps.insert(0, "0. 优先解决高优先级问题，可能需要额外的调研或讨论")

        return next_steps

    async def _handle_completed(self):
        """处理完成状态"""
        logger.info("🎉 人机协作流程完成")

    def _generate_final_result(self) -> Dict[str, Any]:
        """生成最终结果"""
        if not self.conversation_context:
            return {"success": False, "error": "协作未开始"}

        result = {
            "success": True,
            "project_name": self.conversation_context.project_name,
            "collaboration_completed": True,
            "collaboration_report": getattr(self.conversation_context, 'collaboration_report', None),
            "final_state": self.conversation_context.current_state.value
        }

        return result


# 对话接口类，简化使用
class RequirementsCollaborationInterface:
    """
    需求协作接口
    提供简化的API来启动人机协作流程
    """

    def __init__(self):
        """初始化协作接口"""
        from autogen_core.models import ChatCompletionClient

        # 创建模型客户端
        model_client = ChatCompletionClient(
            model="glm-4-flash",
            api_key="your_api_key_here",
            base_url="https://open.bigmodel.cn/api/paas/v4/",
        )

        # 创建智能体实例
        self.product_analyst = ProductAnalystAgent(
            name="ProductAnalystAgent",
            model_client=model_client
        )
        self.document_preprocessor = DocumentPreprocessor(model_client)
        self.collaboration_manager = HumanCollaborationManager(
            self.product_analyst, self.document_preprocessor
        )

    async def analyze_requirements_with_human(self, prd_content: str,
                                            project_name: str = "current_project") -> Dict[str, Any]:
        """
        启动人机协作需求分析

        Args:
            prd_content: PRD文档内容
            project_name: 项目名称

        Returns:
            Dict: 分析和协作结果
        """
        return await self.collaboration_manager.start_collaboration_with_content(
            prd_content, project_name, is_processed=False
        )

    async def analyze_document_with_human(
        self,
        document_path: str,
        project_name: str = "current_project",
        use_preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        基于文档启动人机协作需求分析（支持预处理）

        Args:
            document_path: 文档路径
            project_name: 项目名称
            use_preprocessing: 是否使用文档预处理

        Returns:
            Dict: 分析和协作结果
        """
        return await self.collaboration_manager.start_collaboration_with_document(
            document_path, project_name, use_preprocessing
        )

    async def quick_analysis_only(self, prd_content: str,
                                project_name: str = "current_project",
                                is_processed: bool = False) -> Dict[str, Any]:
        """
        仅执行AI分析，不进行人机协作

        Args:
            prd_content: PRD文档内容
            project_name: 项目名称
            is_processed: 是否为预处理后的文档

        Returns:
            Dict: 分析结果
        """
        await self.product_analyst.initialize()
        return await self.product_analyst.analyze_prd(
            prd_content, project_name, is_processed
        )

    async def preprocess_document_only(
        self,
        document_path: str,
        project_name: str = "current_project"
    ) -> Dict[str, Any]:
        """
        仅执行文档预处理

        Args:
            document_path: 文档路径
            project_name: 项目名称

        Returns:
            Dict: 预处理结果
        """
        return await self.document_preprocessor.preprocess_document(
            document_path, project_name
        )

    # 删除重复的方法定义


# 使用示例
if __name__ == "__main__":
    async def test_collaboration():
        # 创建协作接口
        collaboration = RequirementsCollaborationInterface()

        # 示例PRD
        sample_prd = """
        # 在线教育平台需求文档

        ## 项目概述
        开发一个在线教育平台，支持视频课程、直播教学、作业管理等功能。

        ## 核心功能
        ### 1. 用户管理
        学生注册、教师注册、管理员管理

        ### 2. 课程管理
        - 课程创建和发布
        - 视频上传和管理
        - 课程分类和搜索

        ### 3. 学习功能
        - 视频播放
        - 作业提交
        - 考试功能

        ## 技术要求
        - 支持大量并发用户
        - 视频流畅播放
        """

        # 启动人机协作
        result = await collaboration.analyze_requirements_with_human(
            sample_prd, "online_education_platform"
        )

        print("协作结果:", json.dumps(result, ensure_ascii=False, indent=2))

    # 运行测试（注意：这会启动交互式对话）
    # asyncio.run(test_collaboration())