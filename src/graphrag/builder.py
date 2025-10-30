"""
知识图谱构建器
负责从PRD文档构建和管理知识图谱
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import logging
import re

from graphrag.index import run_pipeline_with_config
import yaml

from ..tools.graphrag_tools import GraphRAGTool

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KnowledgeGraphBuilder:
    """知识图谱构建器，专门处理PRD文档的知识提取和图谱构建"""

    def __init__(self, config_path: str = "config/graphrag/settings.yaml"):
        """
        初始化知识图谱构建器

        Args:
            config_path: GraphRAG配置文件路径
        """
        self.config_path = Path(config_path)
        self.graphrag_tool = GraphRAGTool(config_path)
        self.projects_dir = Path("data/projects")

        # 确保项目目录存在
        self.projects_dir.mkdir(parents=True, exist_ok=True)

        # PRD文档处理相关
        self.prd_keywords = [
            "需求", "功能", "用户", "角色", "权限", "接口", "数据", "流程",
            "约束", "假设", "依赖", "风险", "验收", "测试", "部署", "维护"
        ]

    async def build_from_prd(self, prd_content: str, project_name: str,
                           version: str = "1.0") -> Dict[str, Any]:
        """
        从PRD内容构建完整知识图谱

        Args:
            prd_content: PRD文档内容
            project_name: 项目名称
            version: 版本号

        Returns:
            Dict: 构建结果和统计信息
        """
        try:
            logger.info(f"开始为项目 '{project_name}' v{version} 构建知识图谱")

            # 1. 预处理PRD文档
            processed_content = await self._preprocess_prd(prd_content)

            # 2. 文档分段和分析
            segments = await self._segment_document(processed_content)

            # 3. 构建基础知识图谱
            graph_result = await self._build_base_graph(processed_content, project_name, version)

            # 4. 提取需求特定实体和关系
            requirement_entities = await self._extract_requirement_entities(segments)

            # 5. 构建需求关系网络
            relationships = await self._build_requirement_relationships(requirement_entities)

            # 6. 保存项目元数据
            metadata = await self._save_project_metadata(project_name, version, {
                "segments_count": len(segments),
                "entities_count": len(requirement_entities),
                "relationships_count": len(relationships),
                "build_timestamp": str(asyncio.get_event_loop().time())
            })

            result = {
                "success": True,
                "project_name": project_name,
                "version": version,
                "graph_result": graph_result,
                "entities": requirement_entities,
                "relationships": relationships,
                "metadata": metadata
            }

            logger.info(f"项目 '{project_name}' 知识图谱构建完成")
            return result

        except Exception as e:
            logger.error(f"构建知识图谱时发生错误: {e}")
            return {
                "success": False,
                "error": str(e),
                "project_name": project_name,
                "version": version
            }

    async def _preprocess_prd(self, content: str) -> str:
        """预处理PRD文档内容"""
        # 清理文本
        content = re.sub(r'\s+', ' ', content)  # 合并多余空白
        content = content.strip()

        # 识别章节标题
        content = self._enhance_section_headers(content)

        # 标记关键术语
        content = self._mark_key_terms(content)

        return content

    def _enhance_section_headers(self, content: str) -> str:
        """增强章节标题识别"""
        # 常见的PRD章节标题模式
        section_patterns = [
            r'(?:^|\n)(\d+\.\s*[^\n]+)',  # 数字开头的标题
            r'(?:^|\n)([一二三四五六七八九十]+、[^\n]+)',  # 中文数字标题
            r'(?:^|\n)([A-Z][A-Z\s]+:)',  # 大写英文标题
            r'(?:^|\n)(#+\s*[^\n]+)',  # Markdown标题
        ]

        for pattern in section_patterns:
            content = re.sub(pattern, r'\n# \1\n', content)

        return content

    def _mark_key_terms(self, content: str) -> str:
        """标记关键术语"""
        # 为关键词添加标记，便于GraphRAG识别
        for keyword in self.prd_keywords:
            content = re.sub(f'({keyword})', r'[KEYWORD]\1[/KEYWORD]', content)

        return content

    async def _segment_document(self, content: str) -> List[Dict[str, Any]]:
        """将文档分段并分析每段内容"""
        segments = []

        # 按章节分割
        sections = re.split(r'\n#+\s*([^\n]+)\n', content)

        current_section = "概述"
        current_content = ""

        for i, part in enumerate(sections):
            if i == 0:
                current_content = part
                continue

            if i % 2 == 1:  # 章节标题
                if current_content.strip():
                    segment = await self._analyze_segment(current_section, current_content)
                    segments.append(segment)

                current_section = part
                current_content = ""
            else:  # 章节内容
                current_content = part

        # 处理最后一个章节
        if current_content.strip():
            segment = await self._analyze_segment(current_section, current_content)
            segments.append(segment)

        return segments

    async def _analyze_segment(self, section_title: str, content: str) -> Dict[str, Any]:
        """分析文档段落"""
        # 提取关键信息
        entities = self._extract_entities_from_text(content)
        requirements = self._extract_requirements_from_text(content)
        constraints = self._extract_constraints_from_text(content)

        return {
            "section": section_title,
            "content": content[:500] + "..." if len(content) > 500 else content,
            "entities": entities,
            "requirements": requirements,
            "constraints": constraints,
            "word_count": len(content.split())
        }

    def _extract_entities_from_text(self, text: str) -> List[str]:
        """从文本中提取实体"""
        entities = []

        # 提取用户角色
        user_roles = re.findall(r'(用户|角色|人员)[:：]\s*([^\n，。；；]+)', text)
        entities.extend([f"用户角色: {role[1]}" for role in user_roles])

        # 提取功能模块
        features = re.findall(r'(功能|模块|组件)[:：]\s*([^\n，。；；]+)', text)
        entities.extend([f"功能模块: {feature[1]}" for feature in features])

        # 提取数据类型
        data_types = re.findall(r'(数据|信息|字段)[:：]\s*([^\n，。；；]+)', text)
        entities.extend([f"数据类型: {data[1]}" for data in data_types])

        return list(set(entities))  # 去重

    def _extract_requirements_from_text(self, text: str) -> List[str]:
        """从文本中提取需求"""
        requirements = []

        # 查找需求相关句子
        requirement_patterns = [
            r'需要[^。；；]*',
            r'应该[^。；；]*',
            r'必须[^。；；]*',
            r'要求[^。；；]*',
            r'支持[^。；；]*',
        ]

        for pattern in requirement_patterns:
            matches = re.findall(pattern, text)
            requirements.extend(matches)

        return [req.strip() for req in requirements if len(req.strip()) > 5]

    def _extract_constraints_from_text(self, text: str) -> List[str]:
        """从文本中提取约束条件"""
        constraints = []

        # 查找约束相关句子
        constraint_patterns = [
            r'限制[^。；；]*',
            r'约束[^。；；]*',
            r'不能[^。；；]*',
            r'禁止[^。；；]*',
            r'最大[^。；；]*',
            r'最小[^。；；]*',
        ]

        for pattern in constraint_patterns:
            matches = re.findall(pattern, text)
            constraints.extend(matches)

        return [const.strip() for const in constraints if len(const.strip()) > 5]

    async def _build_base_graph(self, content: str, project_name: str, version: str) -> bool:
        """构建基础知识图谱"""
        try:
            # 使用GraphRAG工具构建基础图谱
            success = await self.graphrag_tool.build_knowledge_graph(content, f"{project_name}_v{version}")
            return success

        except Exception as e:
            logger.error(f"构建基础图谱失败: {e}")
            return False

    async def _extract_requirement_entities(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """提取需求特定实体"""
        entities = []

        for segment in segments:
            # 从每个段落提取实体
            for entity in segment.get("entities", []):
                entities.append({
                    "name": entity,
                    "type": "extracted_entity",
                    "source_section": segment["section"],
                    "context": segment["content"][:200]
                })

            # 提取需求
            for req in segment.get("requirements", []):
                entities.append({
                    "name": req[:50] + "..." if len(req) > 50 else req,
                    "type": "requirement",
                    "source_section": segment["section"],
                    "context": req
                })

            # 提取约束
            for constraint in segment.get("constraints", []):
                entities.append({
                    "name": constraint[:50] + "..." if len(constraint) > 50 else constraint,
                    "type": "constraint",
                    "source_section": segment["section"],
                    "context": constraint
                })

        return entities

    async def _build_requirement_relationships(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """构建需求间的关系网络"""
        relationships = []

        # 简单的关系识别逻辑
        for i, entity1 in enumerate(entities):
            for j, entity2 in enumerate(entities[i+1:], i+1):
                relationship = await self._identify_relationship(entity1, entity2)
                if relationship:
                    relationships.append(relationship)

        return relationships

    async def _identify_relationship(self, entity1: Dict, entity2: Dict) -> Optional[Dict[str, Any]]:
        """识别两个实体之间的关系"""
        # 基于关键词识别关系
        text1 = entity1.get("name", "") + " " + entity1.get("context", "")
        text2 = entity2.get("name", "") + " " + entity2.get("context", "")

        # 检查依赖关系
        if self._check_dependency(text1, text2):
            return {
                "source": entity1["name"],
                "target": entity2["name"],
                "type": "depends_on",
                "confidence": 0.8
            }

        # 检查冲突关系
        if self._check_conflict(text1, text2):
            return {
                "source": entity1["name"],
                "target": entity2["name"],
                "type": "conflicts_with",
                "confidence": 0.7
            }

        # 检查相似关系
        if self._check_similarity(text1, text2):
            return {
                "source": entity1["name"],
                "target": entity2["name"],
                "type": "similar_to",
                "confidence": 0.6
            }

        return None

    def _check_dependency(self, text1: str, text2: str) -> bool:
        """检查依赖关系"""
        dependency_keywords = ["依赖", "需要", "基于", "前提", "条件"]
        return any(keyword in text1 or keyword in text2 for keyword in dependency_keywords)

    def _check_conflict(self, text1: str, text2: str) -> bool:
        """检查冲突关系"""
        conflict_keywords = ["冲突", "矛盾", "不能", "禁止", "限制"]
        return any(keyword in text1 and keyword in text2 for keyword in conflict_keywords)

    def _check_similarity(self, text1: str, text2: str) -> bool:
        """检查相似关系"""
        # 简单的相似度检查
        words1 = set(text1.split())
        words2 = set(text2.split())
        intersection = words1.intersection(words2)

        # 如果有超过3个共同词汇，认为是相似的
        return len(intersection) > 3

    async def _save_project_metadata(self, project_name: str, version: str,
                                   metadata: Dict[str, Any]) -> Dict[str, Any]:
        """保存项目元数据"""
        project_dir = self.projects_dir / project_name
        project_dir.mkdir(exist_ok=True)

        metadata_file = project_dir / f"metadata_v{version}.json"

        # 添加额外元数据
        metadata.update({
            "project_name": project_name,
            "version": version,
            "build_date": str(asyncio.get_event_loop().time()),
            "config_path": str(self.config_path)
        })

        # 保存到文件
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        # 同时保存为最新版本
        latest_file = project_dir / "latest_metadata.json"
        with open(latest_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        return metadata

    async def get_project_info(self, project_name: str) -> Optional[Dict[str, Any]]:
        """获取项目信息"""
        project_dir = self.projects_dir / project_name
        metadata_file = project_dir / "latest_metadata.json"

        if metadata_file.exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)

        return None

    async def list_projects(self) -> List[str]:
        """列出所有项目"""
        if not self.projects_dir.exists():
            return []

        return [d.name for d in self.projects_dir.iterdir() if d.is_dir()]


# 示例使用代码
if __name__ == "__main__":
    async def test_builder():
        builder = KnowledgeGraphBuilder()

        # 示例PRD内容
        sample_prd = """
        # 用户管理系统需求文档

        ## 1. 项目概述
        开发一个用户管理系统，支持用户注册、登录、权限管理等功能。

        ## 2. 功能需求
        ### 2.1 用户注册
        用户可以通过邮箱注册账号，需要验证邮箱有效性。

        ### 2.2 用户登录
        支持用户名和密码登录，记住登录状态。

        ### 2.3 权限管理
        系统支持三种用户角色：管理员、普通用户、只读用户。

        ## 3. 非功能需求
        ### 3.1 性能要求
        系统响应时间应小于2秒。

        ### 3.2 安全要求
        用户密码必须加密存储。
        """

        result = await builder.build_from_prd(sample_prd, "user_management", "1.0")
        print("构建结果:", json.dumps(result, ensure_ascii=False, indent=2))

    # 运行测试
    asyncio.run(test_builder())