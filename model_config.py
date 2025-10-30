"""
模型配置管理
支持 GLM 和 Kimi 模型
"""
import os
from dotenv import load_dotenv

load_dotenv()

from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.models import ModelInfo

def get_glm_client(model="glm-4-flash"):
    """获取 GLM 模型客户端"""
    api_key = os.getenv("GLM_API_KEY")
    if not api_key:
        raise ValueError("未找到 GLM_API_KEY 环境变量")

    return OpenAIChatCompletionClient(
        model=model,
        api_key=api_key,
        base_url="https://open.bigmodel.cn/api/paas/v4",
        model_info=ModelInfo(
            function_calling=True,
            json_output=True,
            vision=False,
            family="glm",
            structured_output=True
        )
    )

def get_kimi_client(model="kimi-k2-turbo-preview"):
    """获取 Kimi 模型客户端"""
    api_key = os.getenv("KIMI_API_KEY")
    if not api_key:
        raise ValueError("未找到 KIMI_API_KEY 环境变量")

    return OpenAIChatCompletionClient(
        model=model,
        api_key=api_key,
        base_url="https://api.moonshot.cn/v1",
        model_info=ModelInfo(
            function_calling=True,
            json_output=True,
            vision=True,
            family="kimi",
            structured_output=True
        )
    )