# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🚨 重要开发约束 (强制遵守)

### 1. 禁止主动生成文档
- **严禁**主动生成 README 文件或其他文档
- 只有在用户**明确要求**时才创建文档
- 优先保持代码简洁，减少文档依赖

### 2. 简单优先原则
- **永远优先简单实现**，快速验证功能
- 避免过度设计和复杂化架构
- 先让代码跑起来，再考虑优化
- 不要为了"扩展性"而增加不必要的复杂性

### 3. 渐进式复杂度原则
- **从最简实现开始**：先用最少代码实现核心功能
- **按需扩展**：只有用户明确提出更高要求时才增加复杂性
- **避免过度抽象**：不要为了"可能以后会用到"而创建通用框架
- **功能优先**：先保证功能可用，再考虑代码组织

### 4. 文件创建决策树
在创建任何文件之前，先问自己：
- 这个文件**立即需要**吗？（如果不能立即删除，就不要创建）
- 能否在**现有文件**中实现？（优先修改现有文件）
- 用户是否**明确要求**？（只有明确要求才创建额外文件）
- 这是**唯一方案**吗？（寻找更简单的替代方案）

### 5. 代码复杂度约束
- **简单任务**：1-2个文件，每个文件不超过100行
- **中等任务**：3-5个文件，核心功能不超过200行
- **复杂任务**：可以更多文件，但每个模块保持单一职责
- **始终遵循**：能10行解决的绝不用50行

**记住**: 优秀的开发者懂得在简单和复杂之间找到平衡点。用户要的是解决问题，不是欣赏代码架构。

## 项目概述

这是一个基于 AutoGen 的多智能体需求分析系统，结合了 Microsoft AutoGen 框架和 GraphRAG 知识图谱技术。该系统专门用于分析产品需求文档（PRD）并促进人机协作进行需求完善。

### 核心组件

- **多智能体架构**: 使用 AutoGen 进行智能体协调
- **知识图谱**: GraphRAG 集成用于构建需求知识库
- **双 AI 模型**: 支持 GLM（智谱AI）和 Kimi（月之暗面）模型
- **人机协作**: 与产品经理的协作工作流

## 开发命令

### 环境设置
```bash
# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 检查环境变量
echo $GLM_API_KEY
echo $KIMI_API_KEY
```

### 运行示例
```bash
# 基础多智能体示例
python example.py

# 简化工作流测试（推荐用于测试）
python examples/test_simplified_workflow.py

# 完整工作流测试
python examples/test_complete_workflow.py

# GraphRAG 功能测试
python examples/test_graphrag_basic.py
python examples/test_graphrag_v2.py
```

### GraphRAG 操作
```bash
# 初始化 GraphRAG（如果需要）
python -m graphrag init --root data

# 强制重新初始化知识库
rm -rf data/cache && rm -rf data/output
python examples/test_simplified_workflow.py
```

## 架构概览

### 核心智能体
- **ProductAnalystAgent** (`src/agents/product_analyst_agent.py`): 集成 GraphRAG 的主要需求分析智能体
- **HumanCollaborationManager** (`src/agents/human_collaboration_manager.py`): 管理人机协作工作流
- **GroupChatManager**: 协调多智能体对话

### GraphRAG 集成
- **Knowledge Builder** (`src/graphrag/builder.py`): 构建和维护需求知识图谱
- **GraphRAG Tools** (`src/tools/graphrag_tools_v2.py`): 提供搜索和知识操作功能
- **配置文件**: `data/settings.yaml` 中的 GraphRAG 设置

### 模型配置
- **GLM 支持**: 免费模型 `glm-4-flash` 用于基础分析
- **Kimi 支持**: `kimi-k2-turbo-preview` 用于长上下文分析
- **统一接口**: 两个模型都可通过 `model_config.py` 访问

## 关键配置文件

### 环境变量 (`.env`)
```
GLM_API_KEY=your_glm_api_key
KIMI_API_KEY=your_kimi_api_key
GRAPHRAG_API_KEY=your_glm_api_key  # GraphRAG 使用
```

### GraphRAG 配置 (`data/settings.yaml`)
- 针对需求分析优化
- 实体类型: feature, requirement, stakeholder, constraint, assumption, dependency, risk, issue, decision, version
- 使用 GLM 模型进行聊天和嵌入

### 模型客户端 (`model_config.py`)
- `get_glm_client()`: 返回 GLM 模型客户端
- `get_kimi_client()`: 返回 Kimi 模型客户端
- 两个都使用 OpenAI 兼容接口

## 使用模式

### 快速需求分析
```python
from src.agents.human_collaboration_manager import RequirementsCollaborationInterface

collaboration = RequirementsCollaborationInterface()
result = await collaboration.quick_analysis_only(prd_content, "project_name")
```

### 完整协作分析
```python
result = await collaboration.analyze_requirements_with_human(prd_content, "project_name")
```

### 直接使用智能体
```python
from src.agents.product_analyst_agent import ProductAnalystAgent

agent = ProductAnalystAgent()
analysis = await agent.analyze_requirements(prd_content)
```

## 数据结构

### 输入数据位置
- `data/input/`: PRD 文档和源材料
- `data/prompts/`: GraphRAG 提示词模板（15个专业提示词）

### 输出数据位置
- `data/output/`: 生成的知识图谱和分析结果
- `data/cache/`: GraphRAG 缓存和中间文件

### 测试数据
- `data/simplified_test/`: 简化测试数据
- `data/component_test/`: 组件特定测试数据

## 常见问题和解决方案

### GraphRAG 初始化问题
- 确保环境变量中正确设置了 API 密钥
- 检查 `data/settings.yaml` 配置
- 如需要，删除缓存/输出目录并重新初始化

### 模型速率限制
- GLM-4-Flash 是免费的但有速率限制
- Kimi K2 支持更长上下文但也可能有限制
- 根据任务复杂度使用合适的模型

### 内存使用
- 大型 PRD 文档应分块处理
- GraphRAG 对大型知识库可能占用大量内存
- 处理过程中监控系统资源

## 开发注意事项

### 添加新智能体
- 继承 AutoGen 的 `AssistantAgent`
- 遵循 `src/agents/` 中的模式
- 使用 `model_config.py` 中的模型客户端

### 扩展 GraphRAG
- 在 `data/settings.yaml` 中修改实体类型
- 更新 `data/prompts/` 中的提示词模板
- 扩展 `src/tools/graphrag_tools_v2.py` 中的工具

### 测试工作流
- 从 `test_simplified_workflow.py` 开始测试基础功能
- 使用 `test_complete_workflow.py` 进行完整集成测试
- 使用 `test_graphrag_*.py` 单独测试 GraphRAG 组件

## 模型能力

### GLM-4-Flash (免费)
- 适合基础对话和简单分析
- 响应时间更快
- 可能有使用限制

### Kimi K2-Turbo-Preview
- 长上下文支持（最多 128k tokens）
- 更适合复杂文档分析
- 更昂贵但分析质量更高

两个模型都针对中文优化，能很好地处理中文 PRD 文档。