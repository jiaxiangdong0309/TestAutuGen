"""PRD 分析中的 LLM 相关辅助逻辑。"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, List

from .prd_models import Module, ProductInfo
from .prd_parsers import extract_pages_from_content


def build_llm_prompt(product_info: ProductInfo, modules: List[Module], content: str) -> str:
    """构建用于调用 LLM 的提示词。"""

    modules_str = "\n".join(
        [f"- {module.name} (负责人: {module.owner}, 优先级: {module.priority})" for module in modules]
    )

    prompt = f"""你是一个专业的产品需求分析师，请将以下PRD文档内容转换为标准化的需求文档格式。

产品信息：
- 产品名称: {product_info.name or "待确定"}
- 版本号: {product_info.version or "V1.0.0"}
- 负责人: {product_info.owner or "待分配"}

已识别的模块：
{modules_str}

原始PRD文档内容：
{content[:8000]}

请按照以下要求进行分析和转换：

1. **基础信息提取**: 从文档中提取准确的产品名称、版本号、负责人等信息
2. **模块结构分析**: 为每个模块确定负责人和优先级
3. **页面功能分析**: 为每个模块识别包含的页面，并详细描述页面功能
4. **组件提取**: 为每个页面识别主要功能组件
5. **跳转关系**: 分析页面间的跳转关系和组件的交互逻辑

请以JSON格式返回分析结果，格式如下：
{{
    "product_info": {{
        "name": "产品名称",
        "version": "版本号",
        "owner": "产品负责人",
        "create_date": "2024-10-30",
        "launch_date": "预计上线时间"
    }},
    "modules": [
        {{
            "name": "模块名称",
            "owner": "模块负责人",
            "priority": "P0/P1/P2",
            "pages": [
                {{
                    "name": "页面名称",
                    "path": "/path/to/page",
                    "overview": "页面概述",
                    "core_functions": ["功能1", "功能2"],
                    "components": ["组件1 - 描述", "组件2 - 描述"],
                    "jump_relations": {{
                        "按钮1": "跳转目标页面"
                    }},
                    "component_details": [
                        {{
                            "name": "组件名称",
                            "content": "组件内容",
                            "display_state": "显示状态",
                            "user_interaction": "用户交互",
                            "jump_relation": "跳转关系"
                        }}
                    ]
                }}
            ]
        }}
    ],
    "requirement_overview": "需求概述"
}}

注意：
- 如果原始文档中信息不完整，请根据内容进行合理推断和补充
- 页面路径要符合RESTful规范
- 组件描述要具体明确
- 跳转关系要清晰准确
- 优先级要根据功能重要性合理分配

请确保返回有效的JSON格式。"""

    return prompt


def parse_llm_response(response_content: str) -> Dict[str, Any]:
    """解析 LLM 返回的 JSON 数据。"""

    try:
        cleaned_content = response_content.strip()

        json_patterns = [
            r"\{[\s\S]*\}",
            r"```(?:json)?\s*\{[\s\S]*?\}\s*```",
            r"\{(?:(?!\*/)[\s\S])*\}",
        ]

        for pattern in json_patterns:
            matches = re.findall(pattern, cleaned_content, re.MULTILINE | re.DOTALL)
            for match in matches:
                json_str = match.strip()
                json_str = re.sub(r"^```(?:json)?\s*", "", json_str)
                json_str = re.sub(r"\s*```$", "", json_str)
                json_str = _fix_json_format(json_str)

                try:
                    data = json.loads(json_str)
                    print("✅ JSON解析成功")
                    return data
                except json.JSONDecodeError:
                    continue

        print("⚠️ 所有JSON解析模式都失败，尝试使用基础数据")
        return {}

    except Exception as exc:  # pylint: disable=broad-except
        print(f"❌ JSON解析时发生严重错误: {exc}")
        return {}


def basic_enhancement(product_info: ProductInfo, modules: List[Module], content: str) -> Dict[str, Any]:
    """当 LLM 不可用时的降级增强逻辑。"""

    pages = extract_pages_from_content(content)

    print("🔧 基础增强调试信息:")
    print(f"   - 产品信息: name={product_info.name}, version={product_info.version}")
    print(f"   - 识别到的模块数: {len(modules)}")
    print(f"   - 识别到的页面数: {len(pages)}")

    if not modules:
        print("   - ⚠️ 未识别到模块，创建默认模块")
        modules = [
            Module(name="用户认证模块", owner="产品经理", priority="P0"),
            Module(name="职位管理模块", owner="产品经理", priority="P0"),
            Module(name="简历管理模块", owner="产品经理", priority="P0"),
            Module(name="邀约管理模块", owner="产品经理", priority="P0"),
            Module(name="链上凭证模块", owner="产品经理", priority="P1"),
        ]

    enhanced_data: Dict[str, Any] = {
        "product_info": {
            "name": product_info.name or "上链PC客户端",
            "version": product_info.version or "V1.0.0",
            "owner": product_info.owner or "产品经理",
            "create_date": product_info.create_date,
            "launch_date": "待确定",
        },
        "modules": [],
        "requirement_overview": f"基于PRD文档分析，{product_info.name or '上链PC客户端'}主要包含{len(modules)}个核心功能模块",
    }

    print(f"   - 生成的基础数据结构: {list(enhanced_data.keys())}")

    for index, module in enumerate(modules):
        print(f"   - 处理模块: {module.name}")

        module_pages: List[Dict[str, Any]]

        if "认证" in module.name or "角色" in module.name:
            module_pages = [
                {
                    "name": "登录/注册与角色选择页",
                    "path": "/auth",
                    "overview": "完成账号登录/注册，并选择本次会话的角色",
                    "core_functions": ["账号登录", "角色选择", "注册功能"],
                    "components": ["登录表单组件", "角色选择组件", "注册入口组件"],
                    "jump_relations": {"登录成功": "跳转到对应工作台"},
                    "component_details": [
                        {
                            "name": "登录表单组件",
                            "content": "邮箱/手机号 + 密码输入框",
                            "display_state": "默认聚焦邮箱输入框",
                            "user_interaction": "输入账号密码，点击登录",
                            "jump_relation": "登录成功 → 跳转到工作台",
                        }
                    ],
                }
            ]
        elif "职位" in module.name:
            module_pages = [
                {
                    "name": "职位列表页",
                    "path": "/jobs",
                    "overview": "需求方管理职位的页面，支持创建、编辑、发布职位",
                    "core_functions": ["查看职位列表", "创建新职位", "编辑职位信息", "发布职位"],
                    "components": ["职位列表组件", "筛选排序组件", "创建职位按钮组件"],
                    "jump_relations": {"创建职位": "跳转到创建/编辑职位页"},
                    "component_details": [
                        {
                            "name": "职位列表组件",
                            "content": "展示所有职位的列表，包含状态标识",
                            "display_state": "根据状态显示不同颜色",
                            "user_interaction": "点击查看详情，点击编辑",
                            "jump_relation": "点击职位 → 跳转到详情页",
                        }
                    ],
                },
                {
                    "name": "创建/编辑职位页",
                    "path": "/jobs/create",
                    "overview": "创建或编辑职位信息的页面",
                    "core_functions": ["填写职位基本信息", "设置技能标签", "发布职位"],
                    "components": ["职位表单组件", "技能标签组件", "发布操作组件"],
                    "jump_relations": {"发布成功": "返回职位列表"},
                    "component_details": [
                        {
                            "name": "职位表单组件",
                            "content": "标题、类别、地点、薪资等输入字段",
                            "display_state": "必填字段红色标识",
                            "user_interaction": "输入验证，自动保存草稿",
                            "jump_relation": "发布成功 → 跳转到职位列表",
                        }
                    ],
                },
            ]
        elif "简历" in module.name:
            module_pages = [
                {
                    "name": "简历列表页",
                    "path": "/resumes",
                    "overview": "产权方管理人才简历的页面",
                    "core_functions": ["查看简历列表", "创建新简历", "编辑简历信息"],
                    "components": ["简历列表组件", "筛选组件", "创建简历按钮组件"],
                    "jump_relations": {"创建简历": "跳转到创建/编辑简历页"},
                    "component_details": [
                        {
                            "name": "简历列表组件",
                            "content": "展示所有简历的卡片列表",
                            "display_state": "根据上线状态显示不同样式",
                            "user_interaction": "点击查看详情，支持上下线操作",
                            "jump_relation": "点击简历 → 跳转到详情页",
                        }
                    ],
                },
                {
                    "name": "创建/编辑简历页",
                    "path": "/resumes/create",
                    "overview": "创建或编辑人才简历信息的页面",
                    "core_functions": ["填写基础信息", "添加教育经历", "添加工作经历", "设置技能标签"],
                    "components": ["基础信息组件", "经历编辑组件", "技能标签组件", "隐私设置组件"],
                    "jump_relations": {"保存成功": "返回简历列表"},
                    "component_details": [
                        {
                            "name": "基础信息组件",
                            "content": "姓名、城市、联系方式等基础信息",
                            "display_state": "必填字段高亮显示",
                            "user_interaction": "实时验证输入，支持加密存储",
                            "jump_relation": "保存成功 → 生成简历哈希上链",
                        }
                    ],
                },
            ]
        elif "匹配" in module.name or "邀约" in module.name:
            module_pages = [
                {
                    "name": "人才匹配结果页",
                    "path": "/matching",
                    "overview": "展示职位匹配的人才列表，支持发送邀约",
                    "core_functions": ["查看匹配结果", "筛选候选人", "发送邀约", "批量邀约"],
                    "components": ["匹配结果组件", "筛选组件", "邀约操作组件"],
                    "jump_relations": {"发送邀约": "跳转到邀约记录页"},
                    "component_details": [
                        {
                            "name": "匹配结果组件",
                            "content": "显示候选人卡片和匹配度评分",
                            "display_state": "高匹配度候选人优先显示",
                            "user_interaction": "点击查看详情，支持发送邀约",
                            "jump_relation": "发送邀约 → 生成邀约哈希上链",
                        }
                    ],
                }
            ]
        elif "邀约处理" in module.name:
            module_pages = [
                {
                    "name": "邀约收件箱页",
                    "path": "/invitations",
                    "overview": "产权方查看和处理收到的邀约",
                    "core_functions": ["查看邀约列表", "筛选邀约", "接单或拒绝", "查看邀约详情"],
                    "components": ["邀约列表组件", "筛选组件", "操作按钮组件"],
                    "jump_relations": {"接单成功": "生成接单哈希上链"},
                    "component_details": [
                        {
                            "name": "邀约列表组件",
                            "content": "显示收到的邀约信息和状态",
                            "display_state": "不同状态用不同颜色标识",
                            "user_interaction": "点击查看详情，支持接单/拒绝操作",
                            "jump_relation": "接单成功 → 跳转到接单确认页",
                        }
                    ],
                }
            ]
        elif "链上凭证" in module.name:
            module_pages = [
                {
                    "name": "链上凭证展示页",
                    "path": "/blockchain",
                    "overview": "展示业务对象的链上凭证和交易记录",
                    "core_functions": ["查看交易哈希", "跳转区块浏览器", "验证链上记录"],
                    "components": ["凭证列表组件", "交易详情组件", "浏览器链接组件"],
                    "jump_relations": {"查看详情": "跳转到区块浏览器"},
                    "component_details": [
                        {
                            "name": "凭证列表组件",
                            "content": "显示所有业务对象的链上凭证",
                            "display_state": "按时间倒序排列",
                            "user_interaction": "点击查看交易详情，复制哈希",
                            "jump_relation": "点击txHash → 跳转到区块浏览器",
                        }
                    ],
                }
            ]
        elif "通知" in module.name:
            module_pages = [
                {
                    "name": "通知中心页",
                    "path": "/notifications",
                    "overview": "查看系统消息和操作提醒",
                    "core_functions": ["查看消息列表", "标记已读", "跳转到关联对象"],
                    "components": ["消息列表组件", "筛选组件", "批量操作组件"],
                    "jump_relations": {"点击消息": "跳转到相关详情页"},
                    "component_details": [
                        {
                            "name": "消息列表组件",
                            "content": "显示系统消息和操作提醒",
                            "display_state": "未读消息高亮显示",
                            "user_interaction": "点击查看详情，批量标记已读",
                            "jump_relation": "点击消息 → 跳转到相关对象页面",
                        }
                    ],
                }
            ]
        elif "订单" in module.name:
            module_pages = [
                {
                    "name": "订单列表页",
                    "path": "/user/orders",
                    "overview": "订单管理主页面，用户可以查看所有订单列表",
                    "core_functions": ["查看所有订单列表", "按状态筛选订单", "搜索特定订单"],
                    "components": ["筛选导航组件", "搜索组件", "订单展示组件"],
                    "jump_relations": {"订单卡片": "跳转到订单详情页面"},
                    "component_details": [
                        {
                            "name": "筛选导航组件",
                            "content": "状态标签、时间筛选器",
                            "display_state": "当前选中筛选条件高亮",
                            "user_interaction": "点击切换筛选条件",
                            "jump_relation": "无",
                        }
                    ],
                },
                {
                    "name": "订单详情页",
                    "path": "/user/orders/:id",
                    "overview": "订单详细信息查看和管理页面",
                    "core_functions": ["查看订单详细状态", "查看商品清单", "执行订单操作"],
                    "components": ["订单状态组件", "商品信息组件", "操作按钮组件"],
                    "jump_relations": {"商品链接": "跳转到商品详情页面"},
                    "component_details": [
                        {
                            "name": "订单状态组件",
                            "content": "状态进度条、物流跟踪号",
                            "display_state": "根据订单状态显示进度",
                            "user_interaction": "点击查看物流详情",
                            "jump_relation": "物流详情 → 跳转到物流跟踪页面",
                        }
                    ],
                },
            ]
        elif "会员" in module.name or "积分" in module.name:
            module_pages = [
                {
                    "name": "会员中心页",
                    "path": "/user/vip",
                    "overview": "会员等级和权益展示中心",
                    "core_functions": ["查看会员等级和进度", "浏览会员权益", "查看积分明细"],
                    "components": ["会员信息组件", "权益展示组件", "积分管理组件"],
                    "jump_relations": {"积分明细": "跳转到积分明细页面"},
                    "component_details": [
                        {
                            "name": "会员信息组件",
                            "content": "会员等级卡片、成长进度条",
                            "display_state": "根据用户等级显示不同样式",
                            "user_interaction": "点击查看等级特权说明",
                            "jump_relation": "等级特权 → 跳转到等级说明页面",
                        }
                    ],
                }
            ]
        else:
            module_pages = [
                {
                    "name": f"{module.name}主页面",
                    "path": f"/module{index + 1}",
                    "overview": f"{module.name}的主要功能页面",
                    "core_functions": [f"{module.name}功能1", f"{module.name}功能2"],
                    "components": ["基础组件", "操作组件"],
                    "jump_relations": {"返回": "上一页"},
                    "component_details": [
                        {
                            "name": "基础组件",
                            "content": "基础功能展示",
                            "display_state": "默认显示",
                            "user_interaction": "点击操作",
                            "jump_relation": "无",
                        }
                    ],
                }
            ]

        module_data = {
            "name": module.name,
            "owner": module.owner if module.owner != "待分配" else f"负责人{index + 1}",
            "priority": module.priority,
            "pages": module_pages,
        }
        enhanced_data["modules"].append(module_data)

    return enhanced_data


def _fix_json_format(json_str: str) -> str:
    """修复常见的 JSON 格式问题。"""

    try:
        json_str = re.sub(r"//.*?\n", "\n", json_str)
        json_str = re.sub(r"/\*.*?\*/", "", json_str, flags=re.DOTALL)
        json_str = re.sub(r",(\s*[}\]])", r"\1", json_str)
        json_str = re.sub(r'"\s*\n\s*"', '",\n"', json_str)
        json_str = re.sub(r"'([^']*)'", r'"\1"', json_str)
        return json_str
    except Exception:  # pylint: disable=broad-except
        return json_str


__all__ = [
    "basic_enhancement",
    "build_llm_prompt",
    "parse_llm_response",
]


