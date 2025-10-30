# AutoGen 多智能体项目

基于 Microsoft AutoGen 框架的多智能体开发项目，支持 GLM 和 Kimi 模型。

## 快速开始

### 1. 激活环境
```bash
source .venv/bin/activate
```

### 2. 运行示例
```bash
python example.py
```

## 项目结构

```
AutoGen/
├── .env                    # API 密钥配置
├── .venv/                  # Python 虚拟环境
├── model_config.py         # 模型配置管理
├── example.py              # 多智能体示例
├── requirements.txt        # 项目依赖
└── README.md              # 项目说明
```

## API 配置

项目支持两个 AI 提供商：

### GLM (智谱AI)
- **模型**: glm-4-flash (免费)
- **端点**: https://open.bigmodel.cn/api/paas/v4

### Kimi (月之暗面)
- **模型**: kimi-k2-turbo-preview
- **端点**: https://api.moonshot.cn/v1

## 使用方法

### 创建 GLM 智能体
```python
from model_config import get_glm_client
from autogen_agentchat.agents import AssistantAgent

agent = AssistantAgent(
    name="assistant",
    model_client=get_glm_client(),
    system_message="你是一个智能助手。"
)
```

### 创建 Kimi 智能体
```python
from model_config import get_kimi_client
from autogen_agentchat.agents import AssistantAgent

agent = AssistantAgent(
    name="assistant",
    model_client=get_kimi_client(),
    system_message="你是一个智能助手。"
)
```

### 创建多智能体团队
```python
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.conditions import TextMentionTermination

team = RoundRobinGroupChat(
    [agent1, agent2],
    termination_condition=TextMentionTermination("完成")
)

result = await team.run(task="讨论一个主题")
```

## 环境变量配置

在 `.env` 文件中配置 API 密钥：

```env
GLM_API_KEY=your_glm_api_key
KIMI_API_KEY=your_kimi_api_key
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 注意事项

- GLM-4-Flash 是免费模型，适合基础对话
- Kimi K2 支持长上下文和更复杂的分析
- 遇到 API 限制时请稍后重试

## 参考资料

- [AutoGen 官方文档](https://microsoft.github.io/autogen/)
- [智谱AI API](https://open.bigmodel.cn/)
- [Moonshot API](https://platform.moonshot.cn/)