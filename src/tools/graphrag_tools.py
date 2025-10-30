"""
GraphRAG 工具模块
为AutoGen智能体提供知识图谱检索和管理功能
"""

import os
import json
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

# GraphRAG imports
import graphrag as gr
from graphrag.index import run_pipeline_with_config
from graphrag.query import build_local_context
from graphrag.vector_stores.lancedb import LanceDBVectorStore

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GraphRAGTool:
    """GraphRAG工具类，提供知识图谱构建和检索功能"""

    def __init__(self, config_path: str = "config/graphrag/settings.yaml"):
        """
        初始化GraphRAG工具

        Args:
            config_path: GraphRAG配置文件路径
        """
        self.config_path = Path(config_path)
        self.data_dir = Path("data")
        self.cache_dir = self.data_dir / "cache"
        self.output_dir = self.data_dir / "output"
        self.input_dir = self.data_dir / "input"

        # 确保目录存在
        self._ensure_directories()

        # 存储配置和状态
        self.config = None
        self.is_initialized = False

    def _ensure_directories(self):
        """确保必要的目录存在"""
        for directory in [self.data_dir, self.cache_dir, self.output_dir, self.input_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    async def initialize(self):
        """初始化GraphRAG系统"""
        try:
            # 加载配置
            if self.config_path.exists():
                import yaml
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = yaml.safe_load(f)
                logger.info("GraphRAG配置加载成功")
            else:
                logger.warning(f"配置文件不存在: {self.config_path}")
                # 使用默认配置
                self.config = self._get_default_config()

            self.is_initialized = True
            logger.info("GraphRAG工具初始化完成")

        except Exception as e:
            logger.error(f"GraphRAG初始化失败: {e}")
            raise

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "encoding_model": "cl100k_base",
            "llm": {
                "api_key": os.getenv("GLM_API_KEY"),
                "type": "openai_chat",
                "model": "glm-4-flash",
                "api_base": "https://open.bigmodel.cn/api/paas/v4/",
                "max_tokens": 4000,
                "temperature": 0.0,
                "request_timeout": 180
            },
            "storage": {"type": "file", "base_dir": str(self.cache_dir)},
            "cache": {"type": "file", "base_dir": str(self.cache_dir)},
            "reporting": {"type": "file", "base_dir": str(self.output_dir)}
        }

    async def build_knowledge_graph(self, prd_text: str, project_name: str = "current_project") -> bool:
        """
        从PRD文本构建知识图谱

        Args:
            prd_text: PRD文档文本内容
            project_name: 项目名称，用于组织数据

        Returns:
            bool: 构建是否成功
        """
        if not self.is_initialized:
            await self.initialize()

        try:
            # 保存输入文档
            input_file = self.input_dir / f"{project_name}_prd.txt"
            with open(input_file, 'w', encoding='utf-8') as f:
                f.write(prd_text)

            # 更新配置中的输入文件路径
            self.config["input"] = {
                "file_type": "text",
                "file_name": str(input_file),
                "file_encoding": "utf-8",
                "chunk_size": 1200,
                "chunk_overlap": 100,
                "chunk_strategy": "by_title"
            }

            # 运行GraphRAG管道
            logger.info(f"开始为项目 '{project_name}' 构建知识图谱...")

            # 创建临时配置文件
            temp_config_path = self.cache_dir / f"{project_name}_config.yaml"
            import yaml
            with open(temp_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False)

            # 运行索引构建
            result = await asyncio.to_thread(
                run_pipeline_with_config,
                str(temp_config_path),
                str(self.cache_dir / project_name)
            )

            if result:
                logger.info(f"项目 '{project_name}' 知识图谱构建成功")
                return True
            else:
                logger.error(f"项目 '{project_name}' 知识图谱构建失败")
                return False

        except Exception as e:
            logger.error(f"构建知识图谱时发生错误: {e}")
            return False

    async def search_knowledge(self, query: str, project_name: str = "current_project",
                             search_type: str = "local") -> List[Dict[str, Any]]:
        """
        在知识图谱中搜索相关信息

        Args:
            query: 搜索查询
            project_name: 项目名称
            search_type: 搜索类型 ("local" 或 "global")

        Returns:
            List[Dict]: 搜索结果列表
        """
        if not self.is_initialized:
            await self.initialize()

        try:
            # 构建搜索上下文
            cache_path = self.cache_dir / project_name

            if not cache_path.exists():
                logger.warning(f"项目 '{project_name}' 的知识图谱不存在")
                return []

            # 执行搜索
            if search_type == "local":
                results = await self._local_search(query, cache_path)
            elif search_type == "global":
                results = await self._global_search(query, cache_path)
            else:
                raise ValueError(f"不支持的搜索类型: {search_type}")

            logger.info(f"搜索 '{query}' 返回 {len(results)} 个结果")
            return results

        except Exception as e:
            logger.error(f"搜索知识时发生错误: {e}")
            return []

    async def _local_search(self, query: str, cache_path: Path) -> List[Dict[str, Any]]:
        """执行本地搜索"""
        try:
            # 构建本地搜索上下文
            context = build_local_context(
                str(cache_path / "output"),
                query,
                community_level=2
            )

            # 提取相关实体和关系
            results = []
            if context and context.get("entities"):
                for entity in context["entities"][:10]:  # 限制返回数量
                    results.append({
                        "type": "entity",
                        "name": entity.get("title", ""),
                        "description": entity.get("description", ""),
                        "relevance": entity.get("rank", 0),
                        "context": entity
                    })

            return results

        except Exception as e:
            logger.error(f"本地搜索失败: {e}")
            return []

    async def _global_search(self, query: str, cache_path: Path) -> List[Dict[str, Any]]:
        """执行全局搜索"""
        try:
            # 这里可以添加全局搜索的实现
            # 目前简化为本地搜索
            return await self._local_search(query, cache_path)

        except Exception as e:
            logger.error(f"全局搜索失败: {e}")
            return []

    async def add_knowledge(self, knowledge_data: Dict[str, Any],
                          project_name: str = "current_project") -> bool:
        """
        向知识图谱添加新知识

        Args:
            knowledge_data: 要添加的知识数据
            project_name: 项目名称

        Returns:
            bool: 添加是否成功
        """
        try:
            # 保存新知识到缓存
            knowledge_file = self.cache_dir / project_name / "additional_knowledge.json"

            existing_knowledge = []
            if knowledge_file.exists():
                with open(knowledge_file, 'r', encoding='utf-8') as f:
                    existing_knowledge = json.load(f)

            existing_knowledge.append({
                "timestamp": str(asyncio.get_event_loop().time()),
                "data": knowledge_data
            })

            with open(knowledge_file, 'w', encoding='utf-8') as f:
                json.dump(existing_knowledge, f, ensure_ascii=False, indent=2)

            logger.info(f"成功向项目 '{project_name}' 添加新知识")
            return True

        except Exception as e:
            logger.error(f"添加知识时发生错误: {e}")
            return False

    async def get_relevant_history(self, current_requirement: str,
                                 project_name: str = "current_project") -> List[Dict[str, Any]]:
        """
        获取与当前需求相关的历史经验

        Args:
            current_requirement: 当前需求描述
            project_name: 项目名称

        Returns:
            List[Dict]: 相关历史经验列表
        """
        # 构建搜索查询
        search_query = f"similar requirements historical solutions {current_requirement}"

        # 执行搜索
        search_results = await self.search_knowledge(search_query, project_name)

        # 过滤和组织历史经验
        history_items = []
        for result in search_results:
            if "solution" in result.get("description", "").lower() or \
               "implementation" in result.get("description", "").lower():
                history_items.append({
                    "type": "historical_solution",
                    "title": result.get("name", ""),
                    "description": result.get("description", ""),
                    "relevance": result.get("relevance", 0)
                })

        return history_items[:5]  # 返回最相关的5个历史经验


# AutoGen工具函数装饰器
def function_tool(func):
    """将函数转换为AutoGen工具函数的装饰器"""
    func.__doc__ = func.__doc__ or "GraphRAG工具函数"
    return func


@function_tool
async def search_knowledge_base(query: str, project_name: str = "current_project") -> str:
    """
    在知识库中搜索相关信息

    Args:
        query: 搜索查询字符串
        project_name: 项目名称，默认为"current_project"

    Returns:
        str: 搜索结果的JSON字符串
    """
    tool = GraphRAGTool()
    results = await tool.search_knowledge(query, project_name)
    return json.dumps(results, ensure_ascii=False, indent=2)


@function_tool
async def get_historical_solutions(requirement: str, project_name: str = "current_project") -> str:
    """
    获取与需求相关的历史解决方案

    Args:
        requirement: 当前需求描述
        project_name: 项目名称，默认为"current_project"

    Returns:
        str: 历史解决方案的JSON字符串
    """
    tool = GraphRAGTool()
    history = await tool.get_relevant_history(requirement, project_name)
    return json.dumps(history, ensure_ascii=False, indent=2)


@function_tool
async def add_project_knowledge(knowledge_type: str, content: str,
                              project_name: str = "current_project") -> str:
    """
    向项目知识库添加新知识

    Args:
        knowledge_type: 知识类型 (entity, relationship, decision, solution等)
        content: 知识内容
        project_name: 项目名称，默认为"current_project"

    Returns:
        str: 操作结果消息
    """
    tool = GraphRAGTool()
    knowledge_data = {
        "type": knowledge_type,
        "content": content,
        "source": "autogen_agent"
    }

    success = await tool.add_knowledge(knowledge_data, project_name)
    if success:
        return f"成功添加{knowledge_type}类型知识到项目'{project_name}'"
    else:
        return f"添加知识失败，请检查错误日志"


if __name__ == "__main__":
    # 测试代码
    async def test_graphrag_tool():
        tool = GraphRAGTool()
        await tool.initialize()

        # 测试搜索功能
        results = await tool.search_knowledge("用户权限管理")
        print("搜索结果:", json.dumps(results, ensure_ascii=False, indent=2))

    # 运行测试
    asyncio.run(test_graphrag_tool())