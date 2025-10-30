"""
GraphRAG v2.7.0 工具模块
使用CLI接口为AutoGen智能体提供知识图谱功能
"""

import os
import json
import asyncio
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
import tempfile
import shutil

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GraphRAGToolV2:
    """GraphRAG v2.7.0工具类，使用CLI接口"""

    def __init__(self, workspace_dir: str = "data"):
        """
        初始化GraphRAG工具

        Args:
            workspace_dir: GraphRAG工作目录
        """
        self.workspace_dir = Path(workspace_dir)
        self.input_dir = self.workspace_dir / "input"
        self.output_dir = self.workspace_dir / "output"
        self.cache_dir = self.workspace_dir / "cache"
        self.prompts_dir = self.workspace_dir / "prompts"

        # 确保目录存在
        self._ensure_directories()

        # 配置文件路径
        self.settings_file = self.workspace_dir / "settings.yaml"
        self.env_file = self.workspace_dir / ".env"

        # 初始化状态
        self.is_initialized = False

    def _ensure_directories(self):
        """确保必要的目录存在"""
        for directory in [self.workspace_dir, self.input_dir, self.output_dir,
                         self.cache_dir, self.prompts_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    async def initialize(self):
        """初始化GraphRAG工作空间"""
        try:
            if not self.settings_file.exists():
                # 初始化GraphRAG配置
                await self._run_graphrag_command(["init", "--root", "."])
                logger.info("GraphRAG配置初始化完成")

            # 配置环境变量
            await self._setup_environment()

            self.is_initialized = True
            logger.info("GraphRAG工具初始化完成")

        except Exception as e:
            logger.error(f"GraphRAG初始化失败: {e}")
            raise

    async def _setup_environment(self):
        """设置环境变量"""
        # 更新.env文件，使用GLM API
        env_content = f"""# GraphRAG环境变量
GRAPHRAG_API_KEY={os.getenv('GLM_API_KEY', '')}
"""

        with open(self.env_file, 'w', encoding='utf-8') as f:
            f.write(env_content)

        # 更新settings.yaml以使用GLM模型
        await self._update_settings_for_glm()

    async def _update_settings_for_glm(self):
        """更新settings.yaml以使用GLM模型"""
        settings_content = f"""### GraphRAG配置文件 - 针对需求分析优化

### LLM settings ###
models:
  default_chat_model:
    type: chat
    model_provider: openai
    auth_type: api_key
    api_key: ${{GRAPHRAG_API_KEY}}
    model: glm-4-flash
    api_base: https://open.bigmodel.cn/api/paas/v4/
    model_supports_json: true
    concurrent_requests: 5
    async_mode: threaded
    retry_strategy: exponential_backoff
    max_retries: 5
    tokens_per_minute: 10000
    requests_per_minute: 60
    temperature: 0.0
    max_tokens: 4000
  default_embedding_model:
    type: embedding
    model_provider: openai
    auth_type: api_key
    api_key: ${{GRAPHRAG_API_KEY}}
    model: text-embedding-3-small
    api_base: https://open.bigmodel.cn/api/paas/v4/
    concurrent_requests: 5
    async_mode: threaded
    retry_strategy: exponential_backoff
    max_retries: 5
    tokens_per_minute: 10000
    requests_per_minute: 60

### Input settings ###
input:
  storage:
    type: file
    base_dir: "input"
  file_type: text
  file_pattern: ".*\\.txt$"

chunks:
  size: 1200
  overlap: 100
  group_by_columns: [id]

### Output/storage settings ###
output:
  type: file
  base_dir: "output"

cache:
  type: file
  base_dir: "cache"

reporting:
  type: file
  base_dir: "logs"

vector_store:
  default_vector_store:
    type: lancedb
    db_uri: output/lancedb
    container_name: default

### Workflow settings ###
embed_text:
  model_id: default_embedding_model
  vector_store_id: default_vector_store

extract_graph:
  model_id: default_chat_model
  prompt: "prompts/extract_graph.txt"
  entity_types: [feature,requirement,stakeholder,constraint,assumption,dependency,risk,issue,decision,version]
  max_gleanings: 1

summarize_descriptions:
  model_id: default_chat_model
  prompt: "prompts/summarize_descriptions.txt"
  max_length: 500

extract_graph_nlp:
  text_analyzer:
    extractor_type: regex_english
  async_mode: threaded

cluster_graph:
  max_cluster_size: 10

community_reports:
  model_id: default_chat_model
  graph_prompt: "prompts/community_report_graph.txt"
  text_prompt: "prompts/community_report_text.txt"
  max_length: 2000
  max_input_length: 8000

embed_graph:
  enabled: false

umap:
  enabled: false

snapshots:
  graphml: false
  embeddings: false

### Query settings ###
local_search:
  chat_model_id: default_chat_model
  embedding_model_id: default_embedding_model
  prompt: "prompts/local_search_system_prompt.txt"

global_search:
  chat_model_id: default_chat_model
  map_prompt: "prompts/global_search_map_system_prompt.txt"
  reduce_prompt: "prompts/global_search_reduce_system_prompt.txt"
  knowledge_prompt: "prompts/global_search_knowledge_system_prompt.txt"
"""

        with open(self.settings_file, 'w', encoding='utf-8') as f:
            f.write(settings_content)

        # 创建自定义的提取prompt
        await self._create_custom_prompts()

    async def _create_custom_prompts(self):
        """创建针对需求分析的自定义prompts"""
        # 实体提取prompt
        extract_prompt = """# 实体提取提示词
你是一个专业的需求分析师，专门从产品需求文档(PRD)中提取实体。

从以下文本中提取以下类型的实体：
- feature: 产品功能或特性
- requirement: 具体的业务或技术需求
- stakeholder: 相关人员、角色或团队
- constraint: 限制或约束条件
- assumption: 假设或前提条件
- dependency: 依赖关系
- risk: 潜在风险
- issue: 当前问题或缺陷
- decision: 决策事项
- version: 版本信息

请仔细分析文本，识别所有相关实体，并按照GraphRAG要求的格式输出。

{{input_text}}
"""

        # 摘要生成prompt
        summary_prompt = """# 描述摘要提示词
你是一个专业的技术文档撰写者，专门为需求分析文档生成简洁清晰的摘要。

你的任务是为实体描述生成简洁、清晰的摘要。

摘要指南：
1. 简洁：保持描述在100词以内
2. 清晰：使用简单直接的语言
3. 准确：保留原始含义
4. 完整：包含重要信息
5. 一致：使用相似的文体和术语

重点关注：
- 实体是什么或做什么
- 为什么对项目很重要
- 与其他实体的关系
- 关键细节或约束

实体名称: {{entity_name}}
实体类型: {{entity_type}}
原始描述: {{description}}
上下文: {{context}}

请提供一个清晰的摘要，捕捉这个实体的本质及其与项目的相关性。
"""

        # 保存自定义prompts
        prompts = {
            "extract_graph.txt": extract_prompt,
            "summarize_descriptions.txt": summary_prompt
        }

        for filename, content in prompts.items():
            prompt_file = self.prompts_dir / filename
            with open(prompt_file, 'w', encoding='utf-8') as f:
                f.write(content)

    async def _run_graphrag_command(self, args: List[str], cwd: Optional[str] = None) -> bool:
        """运行GraphRAG CLI命令"""
        try:
            cmd = ["python", "-m", "graphrag"] + args
            work_dir = cwd or str(self.workspace_dir)

            logger.info(f"运行GraphRAG命令: {' '.join(cmd)}")

            # 设置环境变量
            env = os.environ.copy()
            env_file = self.workspace_dir / ".env"
            if env_file.exists():
                with open(env_file, 'r') as f:
                    for line in f:
                        if '=' in line and not line.startswith('#'):
                            key, value = line.strip().split('=', 1)
                            env[key] = value

            result = subprocess.run(
                cmd,
                cwd=work_dir,
                capture_output=True,
                text=True,
                env=env,
                timeout=300  # 5分钟超时
            )

            if result.returncode == 0:
                logger.info("GraphRAG命令执行成功")
                if result.stdout:
                    logger.debug(f"输出: {result.stdout}")
                return True
            else:
                logger.error(f"GraphRAG命令执行失败: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error("GraphRAG命令执行超时")
            return False
        except Exception as e:
            logger.error(f"运行GraphRAG命令时发生错误: {e}")
            return False

    async def build_knowledge_graph(self, prd_text: str, project_name: str = "current_project") -> bool:
        """
        从PRD文本构建知识图谱

        Args:
            prd_text: PRD文档文本内容
            project_name: 项目名称

        Returns:
            bool: 构建是否成功
        """
        if not self.is_initialized:
            await self.initialize()

        try:
            # 保存输入文档
            input_file = self.input_dir / f"{project_name}.txt"
            with open(input_file, 'w', encoding='utf-8') as f:
                f.write(prd_text)

            logger.info(f"开始为项目 '{project_name}' 构建知识图谱...")

            # 运行GraphRAG索引构建
            success = await self._run_graphrag_command(["index", "--root", "."])

            if success:
                logger.info(f"项目 '{project_name}' 知识图谱构建成功")
                return True
            else:
                logger.error(f"项目 '{project_name}' 知识图谱构建失败")
                return False

        except Exception as e:
            logger.error(f"构建知识图谱时发生错误: {e}")
            return False

    async def search_knowledge(self, query: str, search_method: str = "local") -> List[Dict[str, Any]]:
        """
        在知识图谱中搜索相关信息

        Args:
            query: 搜索查询
            search_method: 搜索方法 ("local", "global", "basic")

        Returns:
            List[Dict]: 搜索结果列表
        """
        if not self.is_initialized:
            await self.initialize()

        try:
            # 检查输出目录是否存在
            if not self.output_dir.exists():
                logger.warning("知识图谱尚未构建，请先运行build_knowledge_graph")
                return []

            # 运行搜索查询
            success = await self._run_graphrag_command([
                "query",
                "--method", search_method,
                "--root", ".",
                "--query", query
            ])

            if success:
                # 从输出中解析结果（这里需要根据实际的GraphRAG输出格式来解析）
                results = await self._parse_query_results(query, search_method)
                return results
            else:
                logger.error("搜索查询执行失败")
                return []

        except Exception as e:
            logger.error(f"搜索知识时发生错误: {e}")
            return []

    async def _parse_query_results(self, query: str, method: str) -> List[Dict[str, Any]]:
        """解析查询结果"""
        # 这里是简化的结果解析，实际需要根据GraphRAG的输出格式来调整
        # 目前返回模拟结果
        return [
            {
                "type": "entity",
                "name": f"搜索结果示例 - {method}",
                "description": f"针对查询'{query}'的{method}搜索结果",
                "relevance": 0.8,
                "method": method
            }
        ]

    async def add_knowledge(self, knowledge_data: Dict[str, Any]) -> bool:
        """
        向知识库添加新知识

        Args:
            knowledge_data: 知识数据

        Returns:
            bool: 添加是否成功
        """
        try:
            # 保存知识到缓存
            knowledge_file = self.cache_dir / "additional_knowledge.json"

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

            logger.info("成功添加新知识到缓存")
            return True

        except Exception as e:
            logger.error(f"添加知识时发生错误: {e}")
            return False

    async def get_relevant_history(self, current_requirement: str) -> List[Dict[str, Any]]:
        """
        获取与当前需求相关的历史经验

        Args:
            current_requirement: 当前需求描述

        Returns:
            List[Dict]: 相关历史经验列表
        """
        # 构建搜索查询
        search_query = f"similar requirements historical solutions {current_requirement}"

        # 执行搜索
        search_results = await self.search_knowledge(search_query, "local")

        # 过滤和组织历史经验
        history_items = []
        for result in search_results:
            if any(keyword in result.get("description", "").lower()
                   for keyword in ["solution", "implementation", "previous", "historical"]):
                history_items.append({
                    "type": "historical_solution",
                    "title": result.get("name", ""),
                    "description": result.get("description", ""),
                    "relevance": result.get("relevance", 0)
                })

        return history_items[:5]  # 返回最相关的5个历史经验


# AutoGen工具函数
def function_tool(func):
    """将函数转换为AutoGen工具函数的装饰器"""
    func.__doc__ = func.__doc__ or "GraphRAG工具函数"
    return func


@function_tool
async def search_knowledge_graph(query: str, method: str = "local") -> str:
    """
    在知识图谱中搜索相关信息

    Args:
        query: 搜索查询字符串
        method: 搜索方法 (local, global, basic)，默认为"local"

    Returns:
        str: 搜索结果的JSON字符串
    """
    tool = GraphRAGToolV2()
    results = await tool.search_knowledge(query, method)
    return json.dumps(results, ensure_ascii=False, indent=2)


@function_tool
async def build_prd_knowledge_graph(prd_content: str, project_name: str = "current_project") -> str:
    """
    从PRD内容构建知识图谱

    Args:
        prd_content: PRD文档内容
        project_name: 项目名称，默认为"current_project"

    Returns:
        str: 构建结果消息
    """
    tool = GraphRAGToolV2()
    success = await tool.build_knowledge_graph(prd_content, project_name)

    if success:
        return f"成功为项目 '{project_name}' 构建知识图谱"
    else:
        return "知识图谱构建失败，请检查错误日志"


@function_tool
async def get_requirement_history(requirement: str) -> str:
    """
    获取与需求相关的历史解决方案

    Args:
        requirement: 当前需求描述

    Returns:
        str: 历史解决方案的JSON字符串
    """
    tool = GraphRAGToolV2()
    history = await tool.get_relevant_history(requirement)
    return json.dumps(history, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # 测试代码
    async def test_graphrag_v2():
        tool = GraphRAGToolV2()
        await tool.initialize()

        # 测试搜索功能
        results = await tool.search_knowledge("用户权限管理")
        print("搜索结果:", json.dumps(results, ensure_ascii=False, indent=2))

    # 运行测试
    asyncio.run(test_graphrag_v2())