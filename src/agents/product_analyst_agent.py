"""
产品需求分析师智能体
集成GraphRAG知识图谱功能，实现深度需求分析
"""

import json
import asyncio
from typing import List, Dict, Any, Optional
import re

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_core.models import ChatCompletionClient

from ..tools.graphrag_tools_v2 import GraphRAGToolV2


class ProductAnalystAgent(AssistantAgent):
    """
    产品需求分析师智能体
    专门负责分析PRD文档，识别问题和不完善之处，并利用知识图谱提供深度洞察
    """

    def __init__(self, name: str = "ProductAnalystAgent", model_client=None):
        """
        初始化产品需求分析师智能体

        Args:
            name: 智能体名称
            model_client: 语言模型客户端
        """
        # 如果没有提供模型客户端，使用默认配置
        if model_client is None:
            model_client = ChatCompletionClient(
                model="glm-4-flash",
                api_key="your_api_key_here",
                base_url="https://open.bigmodel.cn/api/paas/v4/",
            )

        # 初始化基类
        super().__init__(
            name=name,
            model_client=model_client,
            system_message=self._get_system_message(),
            tools=[self._create_analysis_tools()]
        )

        # GraphRAG工具
        self.graphrag_tool = GraphRAGToolV2("data/product_analysis")
        self.is_initialized = False

    def _get_system_message(self) -> str:
        """获取系统消息"""
        return """你是一个资深的产品需求分析师，专门负责深入分析产品需求文档(PRD)，识别潜在问题、风险和不完善之处。

你的核心职责：
1. **深度需求分析**：基于历史经验和最佳实践，系统性地分析PRD文档
2. **问题识别**：识别模糊表述、缺失信息、逻辑漏洞和潜在风险
3. **知识检索**：利用知识图谱查找相关历史经验和解决方案
4. **建议生成**：基于分析结果提供具体的改进建议

分析维度：
- **完整性**：需求信息是否完整，是否存在遗漏
- **清晰性**：表述是否明确无歧义，是否容易被理解
- **一致性**：各部分需求是否存在冲突或矛盾
- **可行性**：技术实现是否可行，是否存在技术障碍
- **用户体验**：是否考虑了用户实际使用场景
- **业务价值**：是否明确了业务价值和成功标准

输出格式：
1. 首先总结PRD的核心内容和目标
2. 系统性地列出发现的问题（按优先级排序）
3. 每个问题包含：问题描述、影响分析、改进建议
4. 提供相关的历史经验或最佳实践参考

你具备丰富的产品分析和项目管理经验，善于发现那些容易被忽视但至关重要的问题。"""

    async def initialize(self):
        """初始化GraphRAG工具"""
        if not self.is_initialized:
            await self.graphrag_tool.initialize()
            self.is_initialized = True

    async def analyze_prd(self, prd_content: str, project_name: str = "current_project", is_processed: bool = False) -> Dict[str, Any]:
        """
        深度分析PRD文档（支持原始文档和预处理文档）

        Args:
            prd_content: PRD文档内容（原始或预处理后）
            project_name: 项目名称
            is_processed: 是否为预处理后的文档

        Returns:
            Dict: 分析结果
        """
        await self.initialize()

        try:
            # 根据是否预处理调整分析策略
            if is_processed:
                print("📋 分析预处理后的结构化文档...")
                # 对于预处理文档，直接进行结构化分析
                basic_analysis = await self._analyze_processed_document(prd_content)
            else:
                print("🔍 分析原始文档...")
                # 对于原始文档，先进行基础分析
                basic_analysis = await self._perform_basic_analysis(prd_content)

            # 1. 构建知识图谱（对两种类型文档都适用）
            print("🔍 构建需求知识图谱...")
            await self.graphrag_tool.build_knowledge_graph(prd_content, project_name)

            # 2. 检索相关知识
            print("🔎 检索相关历史经验...")
            knowledge_context = await self._retrieve_knowledge(prd_content)

            # 3. 综合分析
            print("🧠 进行综合分析...")
            comprehensive_analysis = await self._perform_comprehensive_analysis(
                prd_content, basic_analysis, knowledge_context, is_processed
            )

            # 4. 生成问题清单
            print("📝 生成问题清单...")
            issues = await self._generate_issues_list(comprehensive_analysis)

            result = {
                "success": True,
                "project_name": project_name,
                "is_processed": is_processed,
                "basic_analysis": basic_analysis,
                "knowledge_context": knowledge_context,
                "comprehensive_analysis": comprehensive_analysis,
                "issues": issues,
                "summary": self._generate_analysis_summary(issues)
            }

            print("✅ PRD分析完成")
            return result

        except Exception as e:
            print(f"❌ PRD分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "project_name": project_name
            }

    async def _analyze_processed_document(self, processed_content: str) -> Dict[str, Any]:
        """分析预处理后的结构化文档"""
        # 统计分析
        word_count = len(processed_content)
        sections = re.findall(r'#+\s*([^\n]+)', processed_content)
        section_count = len(sections)

        # 提取预处理文档中的结构化信息
        structured_sections = self._extract_structured_sections(processed_content)
        key_requirements = self._extract_key_requirements_from_processed(processed_content)
        tech_points = self._extract_tech_points_from_processed(processed_content)

        # 计算结构化质量分数
        structure_quality_score = self._calculate_structure_quality(
            structured_sections, key_requirements, tech_points
        )

        return {
            "word_count": word_count,
            "section_count": section_count,
            "sections": sections,
            "structured_sections": structured_sections,
            "key_requirements": key_requirements,
            "tech_points": tech_points,
            "structure_quality_score": structure_quality_score,
            "document_type": "processed"
        }

    def _extract_structured_sections(self, content: str) -> List[Dict[str, Any]]:
        """提取结构化章节"""
        lines = content.split('\n')
        sections = []
        current_section = None
        current_content = []

        for line in lines:
            if re.match(r'^#{1,6}\s+', line):
                # 保存上一个section
                if current_section and current_content:
                    sections.append({
                        "title": current_section["title"],
                        "level": current_section["level"],
                        "content": '\n'.join(current_content).strip(),
                        "has_list": any(l.strip().startswith(('-', '*', '+')) for l in current_content),
                        "has_code": any('```' in l for l in current_content)
                    })

                # 开始新的section
                current_section = {
                    "title": line.strip('#').strip(),
                    "level": len(line) - len(line.lstrip('#'))
                }
                current_content = []
            else:
                if line.strip():
                    current_content.append(line)

        # 保存最后一个section
        if current_section and current_content:
            sections.append({
                "title": current_section["title"],
                "level": current_section["level"],
                "content": '\n'.join(current_content).strip(),
                "has_list": any(l.strip().startswith(('-', '*', '+')) for l in current_content),
                "has_code": any('```' in l for l in current_content)
            })

        return sections

    def _extract_key_requirements_from_processed(self, content: str) -> List[str]:
        """从预处理文档中提取关键需求"""
        requirements = []

        # 查找"核心需求点"部分
        core_req_section = re.search(r'### 核心需求点\s*\n(.*?)(?=\n###|\n---|\n#|$)', content, re.DOTALL)
        if core_req_section:
            req_lines = core_req_section.group(1).split('\n')
            for line in req_lines:
                if line.strip().startswith('-'):
                    req = line.strip().lstrip('-').strip()
                    if req:
                        requirements.append(req)

        # 如果没有找到核心需求点，从整体内容中提取
        if not requirements:
            lines = content.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ['需求', '功能', '实现', '支持', '提供', '用户']):
                    req = line.strip().lstrip('-*+').strip()
                    if req and len(req) > 5:
                        requirements.append(req)

        return requirements[:10]  # 最多10个关键需求

    def _extract_tech_points_from_processed(self, content: str) -> List[str]:
        """从预处理文档中提取技术要点"""
        tech_points = []

        # 查找"技术要点"部分
        tech_section = re.search(r'### 技术要点\s*\n(.*?)(?=\n###|\n---|\n#|$)', content, re.DOTALL)
        if tech_section:
            tech_lines = tech_section.group(1).split('\n')
            for line in tech_lines:
                if line.strip().startswith('-'):
                    point = line.strip().lstrip('-').strip()
                    if point:
                        tech_points.append(point)

        # 如果没有找到技术要点，从整体内容中提取
        if not tech_points:
            lines = content.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ['技术', 'API', '数据库', '前端', '后端', '框架', '接口', '性能', '安全']):
                    point = line.strip().lstrip('-*+').strip()
                    if point and len(point) > 5:
                        tech_points.append(point)

        return tech_points[:8]  # 最多8个技术要点

    def _calculate_structure_quality(self, sections: List, requirements: List, tech_points: List) -> float:
        """计算结构化质量分数"""
        score = 0.0

        # 章节结构 (40分)
        if sections:
            score += min(len(sections) * 8, 40)

        # 关键需求 (40分)
        if requirements:
            score += min(len(requirements) * 4, 40)

        # 技术要点 (20分)
        if tech_points:
            score += min(len(tech_points) * 2.5, 20)

        return min(score, 100.0)

    async def _perform_basic_analysis(self, prd_content: str) -> Dict[str, Any]:
        """执行基础需求分析"""
        # 统计分析
        word_count = len(prd_content)
        sections = re.findall(r'#+\s*([^\n]+)', prd_content)
        section_count = len(sections)

        # 提取关键元素
        user_roles = self._extract_user_roles(prd_content)
        features = self._extract_features(prd_content)
        requirements = self._extract_requirements(prd_content)
        constraints = self._extract_constraints(prd_content)

        # 完整性检查
        completeness_score = self._calculate_completeness_score(
            user_roles, features, requirements, constraints
        )

        return {
            "word_count": word_count,
            "section_count": section_count,
            "sections": sections,
            "user_roles": user_roles,
            "features": features,
            "requirements": requirements,
            "constraints": constraints,
            "completeness_score": completeness_score
        }

    def _extract_user_roles(self, content: str) -> List[str]:
        """提取用户角色"""
        patterns = [
            r'用户[角色类型]*[:：]\s*([^\n，。；；]+)',
            r'角色[:：]\s*([^\n，。；；]+)',
            r'人员[:：]\s*([^\n，。；；]+)'
        ]

        roles = []
        for pattern in patterns:
            matches = re.findall(pattern, content)
            roles.extend(matches)

        return list(set(roles))

    def _extract_features(self, content: str) -> List[str]:
        """提取功能特性"""
        patterns = [
            r'功能[特性模块]*[:：]\s*([^\n，。；；]+)',
            r'模块[:：]\s*([^\n，。；；]+)',
            r'特性[:：]\s*([^\n，。；；]+)'
        ]

        features = []
        for pattern in patterns:
            matches = re.findall(pattern, content)
            features.extend(matches)

        return list(set(features))

    def _extract_requirements(self, content: str) -> List[str]:
        """提取需求点"""
        patterns = [
            r'需要[^。；；]*',
            r'应该[^。；；]*',
            r'必须[^。；；]*',
            r'要求[^。；；]*',
            r'支持[^。；；]*'
        ]

        requirements = []
        for pattern in patterns:
            matches = re.findall(pattern, content)
            requirements.extend([req.strip() for req in matches if len(req.strip()) > 5])

        return requirements

    def _extract_constraints(self, content: str) -> List[str]:
        """提取约束条件"""
        patterns = [
            r'限制[^。；；]*',
            r'约束[^。；；]*',
            r'不能[^。；；]*',
            r'禁止[^。；；]*',
            r'最大[^。；；]*',
            r'最小[^。；；]*'
        ]

        constraints = []
        for pattern in patterns:
            matches = re.findall(pattern, content)
            constraints.extend([const.strip() for const in matches if len(const.strip()) > 5])

        return constraints

    def _calculate_completeness_score(self, roles: List, features: List,
                                    requirements: List, constraints: List) -> float:
        """计算完整性分数"""
        score = 0.0

        # 用户角色 (20分)
        if roles:
            score += min(len(roles) * 5, 20)

        # 功能特性 (30分)
        if features:
            score += min(len(features) * 6, 30)

        # 需求描述 (40分)
        if requirements:
            score += min(len(requirements) * 3, 40)

        # 约束条件 (10分)
        if constraints:
            score += min(len(constraints) * 2, 10)

        return min(score, 100.0)

    async def _retrieve_knowledge(self, prd_content: str) -> Dict[str, Any]:
        """检索相关知识"""
        knowledge = {
            "similar_projects": [],
            "common_issues": [],
            "best_practices": [],
            "historical_solutions": []
        }

        try:
            # 基于内容特征搜索相关知识
            search_queries = []

            if "用户" in prd_content:
                search_queries.append("用户角色设计 用户权限管理")

            if "接口" in prd_content or "API" in prd_content:
                search_queries.append("API设计 接口规范")

            if "数据" in prd_content:
                search_queries.append("数据管理 数据库设计")

            if "安全" in prd_content or "权限" in prd_content:
                search_queries.append("安全设计 权限控制")

            # 执行搜索
            for query in search_queries:
                results = await self.graphrag_tool.search_knowledge(query)
                if results:
                    knowledge["historical_solutions"].extend(results)

        except Exception as e:
            print(f"⚠️ 知识检索时出现警告: {e}")

        return knowledge

    async def _perform_comprehensive_analysis(self, prd_content: str,
                                            basic_analysis: Dict,
                                            knowledge_context: Dict,
                                            is_processed: bool = False) -> Dict[str, Any]:
        """执行综合分析"""
        analysis = {
            "strengths": [],
            "weaknesses": [],
            "opportunities": [],
            "risks": [],
            "recommendations": []
        }

        # 根据文档类型采用不同的分析策略
        if is_processed:
            # 分析预处理文档
            structure_score = basic_analysis.get("structure_quality_score", 0)

            if structure_score > 80:
                analysis["strengths"].append("预处理文档结构清晰，关键信息提炼准确")
            elif structure_score < 50:
                analysis["weaknesses"].append("预处理文档结构不够完整，需要进一步优化")

            # 检查关键需求和技术要点
            key_requirements = basic_analysis.get("key_requirements", [])
            tech_points = basic_analysis.get("tech_points", [])

            if len(key_requirements) >= 5:
                analysis["strengths"].append(f"成功提取了{len(key_requirements)}个关键需求点")
            else:
                analysis["weaknesses"].append("关键需求点提取不足，可能遗漏重要功能")

            if len(tech_points) >= 3:
                analysis["strengths"].append(f"成功提取了{len(tech_points)}个技术要点")
            else:
                analysis["weaknesses"].append("技术要点提取不足，技术实现方向不够明确")

            analysis["strengths"].append("文档经过预处理，去除冗余信息，提高了分析效率")
        else:
            # 分析原始文档
            if basic_analysis["completeness_score"] > 80:
                analysis["strengths"].append("原始文档相对完整，覆盖了主要方面")
            elif basic_analysis["completeness_score"] < 50:
                analysis["weaknesses"].append("原始文档不够完整，缺少关键信息")

            if len(basic_analysis["user_roles"]) == 0:
                analysis["weaknesses"].append("未明确用户角色，可能影响功能设计的针对性")

            if len(basic_analysis["constraints"]) == 0:
                analysis["weaknesses"].append("缺少技术约束和限制条件，可能导致技术选型困难")

        # 基于知识上下文的洞察
        if knowledge_context["historical_solutions"]:
            analysis["opportunities"].append("可以参考历史项目的成功经验")

        # 生成建议
        analysis["recommendations"] = self._generate_recommendations(basic_analysis, analysis, is_processed)

        return analysis

    def _generate_recommendations(self, basic_analysis: Dict, analysis: Dict, is_processed: bool = False) -> List[str]:
        """生成改进建议"""
        recommendations = []

        if is_processed:
            # 针对预处理文档的建议
            key_requirements = basic_analysis.get("key_requirements", [])
            tech_points = basic_analysis.get("tech_points", [])
            structure_score = basic_analysis.get("structure_quality_score", 0)

            if len(key_requirements) < 5:
                recommendations.append("补充关键需求点，确保核心功能都被识别和描述")

            if len(tech_points) < 3:
                recommendations.append("增加技术要点分析，明确技术实现路径和约束条件")

            if structure_score < 70:
                recommendations.append("优化文档结构，增加更多结构化元素如列表、表格等")

            recommendations.append("验证预处理结果的准确性，确保没有遗漏重要信息")
        else:
            # 针对原始文档的建议
            if len(basic_analysis["user_roles"]) == 0:
                recommendations.append("明确目标用户角色，包括用户画像、使用场景和核心需求")

            if len(basic_analysis["requirements"]) < 5:
                recommendations.append("补充详细的功能需求描述，包括正常流程、异常流程和边界条件")

            if len(basic_analysis["constraints"]) < 3:
                recommendations.append("明确技术约束条件，包括性能要求、兼容性要求和安全要求")

            if basic_analysis["completeness_score"] < 70:
                recommendations.append("完善PRD文档结构，确保包含项目概述、用户分析、功能需求、非功能需求等关键章节")

            recommendations.append("建议使用文档预处理功能，提高文档的结构化和分析效率")

        return recommendations

    async def _generate_issues_list(self, analysis: Dict) -> List[Dict[str, Any]]:
        """生成问题清单"""
        issues = []

        # 转换分析结果为问题清单
        issue_id = 1

        for weakness in analysis["weaknesses"]:
            issues.append({
                "id": issue_id,
                "type": "completeness",
                "severity": "high",
                "title": f"完整性问题：{weakness}",
                "description": weakness,
                "impact": "可能导致开发过程中出现需求不明确、返工等问题",
                "suggestion": self._get_suggestion_for_issue(weakness)
            })
            issue_id += 1

        for risk in analysis["risks"]:
            issues.append({
                "id": issue_id,
                "type": "risk",
                "severity": "medium",
                "title": f"风险点：{risk}",
                "description": risk,
                "impact": "可能影响项目进度、质量或成本",
                "suggestion": "建议制定风险应对策略，并在需求设计中充分考虑"
            })
            issue_id += 1

        return issues

    def _get_suggestion_for_issue(self, issue: str) -> str:
        """根据问题类型生成具体建议"""
        if "用户角色" in issue:
            return "建议进行用户调研，创建用户画像，明确不同角色的需求差异"
        elif "需求描述" in issue:
            return "建议采用用户故事格式，按照'作为[用户角色]，我希望[功能]，以便[价值]'的格式描述"
        elif "技术约束" in issue:
            return "建议与架构师和开发团队沟通，明确技术栈限制和性能要求"
        else:
            return "建议与相关利益方沟通，补充完善相关信息"

    def _generate_analysis_summary(self, issues: List[Dict]) -> str:
        """生成分析摘要"""
        if not issues:
            return "🎉 需求文档质量良好，未发现重大问题"

        high_count = len([i for i in issues if i["severity"] == "high"])
        medium_count = len([i for i in issues if i["severity"] == "medium"])
        low_count = len([i for i in issues if i["severity"] == "low"])

        summary = f"""📋 需求分析摘要：
- 共发现 {len(issues)} 个问题
- 高优先级问题：{high_count} 个
- 中优先级问题：{medium_count} 个
- 低优先级问题：{low_count} 个

建议优先处理高优先级问题，确保需求的完整性和准确性。"""

        return summary

    def _create_analysis_tools(self):
        """创建分析工具"""
        return [
            self._search_knowledge_base_tool,
            self._get_historical_solutions_tool
        ]

    async def _search_knowledge_base_tool(self, query: str) -> str:
        """搜索知识库工具"""
        try:
            await self.initialize()
            results = await self.graphrag_tool.search_knowledge(query)
            return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            return f"搜索知识库时发生错误: {e}"

    async def _get_historical_solutions_tool(self, requirement: str) -> str:
        """获取历史解决方案工具"""
        try:
            await self.initialize()
            history = await self.graphrag_tool.get_relevant_history(requirement)
            return json.dumps(history, ensure_ascii=False, indent=2)
        except Exception as e:
            return f"获取历史解决方案时发生错误: {e}"

    async def generate_questions_for_product_manager(self, analysis_result: Dict) -> List[str]:
        """
        为产品经理生成需要确认的问题清单

        Args:
            analysis_result: 分析结果

        Returns:
            List[str]: 问题清单
        """
        if not analysis_result.get("success"):
            return ["分析过程出现问题，请重新分析"]

        questions = []

        # 基于分析结果生成问题
        for issue in analysis_result.get("issues", []):
            if issue["severity"] in ["high", "medium"]:
                question = f"关于{issue['title']}，{issue['suggestion']}。请提供更详细的信息。"
                questions.append(question)

        # 确保有合理数量的问题
        if len(questions) > 10:
            # 保留最重要的10个问题
            questions = questions[:10]
        elif len(questions) < 3:
            # 如果问题太少，添加一些通用问题
            questions.extend([
                "项目的成功标准是什么？如何衡量项目是否成功？",
                "预期的上线时间是什么时候？是否有里程碑节点？",
                "项目的预算范围是多少？是否考虑了维护成本？"
            ])

        return questions


# 使用示例
if __name__ == "__main__":
    async def test_product_analyst():
        agent = ProductAnalystAgent()
        await agent.initialize()

        # 示例PRD
        sample_prd = """
        # 移动端购物应用需求文档

        ## 项目概述
        开发一个移动端购物应用，支持商品浏览、搜索、购买等功能。

        ## 核心功能
        ### 1. 用户注册登录
        支持手机号注册，第三方登录

        ### 2. 商品展示
        - 商品列表浏览
        - 商品详情查看
        - 商品搜索功能

        ### 3. 购物车
        添加商品到购物车，数量修改

        ### 4. 订单管理
        下单、支付、查看订单状态

        ## 技术要求
        - 支持iOS和Android平台
        - 响应时间小于3秒
        """

        result = await agent.analyze_prd(sample_prd, "mobile_shopping_app")
        print("分析结果:", json.dumps(result, ensure_ascii=False, indent=2))

    # 运行测试
    asyncio.run(test_product_analyst())