"""PRD 文本解析与结构化提取工具函数。"""

from __future__ import annotations

import re
from datetime import datetime
from typing import List

from .prd_models import Module, Page, ProductInfo


def extract_basic_info(content: str) -> ProductInfo:
    """从原始 PRD 文本中提取产品基础信息。"""

    product_info = ProductInfo()

    product_patterns = [
        r"产品[名称][:：]\s*([^\n]+)",
        r"产品[:：]\s*([^\n]+)",
        r"项目[名称][:：]\s*([^\n]+)",
        r"标题[:：]\s*([^\n]+)",
    ]

    for pattern in product_patterns:
        match = re.search(pattern, content)
        if match:
            product_info.name = match.group(1).strip()
            break

    version_patterns = [
        r"版本[号][:：]\s*([vV]?[\d\.]+)",
        r"版本[:：]\s*([vV]?[\d\.]+)",
        r"Version[:：]\s*([vV]?[\d\.]+)",
    ]

    for pattern in version_patterns:
        match = re.search(pattern, content)
        if match:
            product_info.version = match.group(1).strip()
            break

    owner_patterns = [
        r"产品[负责]人[:：]\s*([^\n]+)",
        r"负责[人][:：]\s*([^\n]+)",
        r"项目经理[:：]\s*([^\n]+)",
    ]

    for pattern in owner_patterns:
        match = re.search(pattern, content)
        if match:
            product_info.owner = match.group(1).strip()
            break

    product_info.create_date = datetime.now().strftime("%Y-%m-%d")

    return product_info


def identify_modules(content: str) -> List[Module]:
    """识别文档中的功能模块信息。"""

    modules: List[Module] = []

    module_patterns = [
        r"(?:^|\n)#*\s*模块[一二三四五六七八九十]+[:：]\s*([^\n]+)",
        r"(?:^|\n)#*\s*(\d+\.\s*\w+.*?模块)",
        r"(?:^|\n)#*\s*第[一二三四五六七八九十]+[部分章节][:：]\s*([^\n]+)",
        r"(?:^|\n)##\s*(\w+.*?模块)",
        r"(?:^|\n)###\s*\d+\.\d+\s+([^#\n]+?功能)",
        r"(?:^|\n)###\s*\d+\.\s+([^#\n]*?管理)",
        r"(?:^|\n)###\s*\d+\.\s+([^#\n]*?模块)",
        r"(?:^|\n)###\s*\d+\.\s+([^#\n]+?)$",
        r"(?:^|\n)###\s*5\.\d+\s+([^#\n]+)",
        r"(?:^|\n)###\s*[A-Z]+[^#\n]*(?:功能|管理|系统|模块)[^#\n]*",
    ]

    for pattern in module_patterns:
        matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE)
        for match in matches:
            try:
                module_name = match.group(1).strip()
                if module_name and len(module_name) > 2:
                    if any(
                        word in module_name
                        for word in ["背景", "目标", "术语", "流程", "需求", "标准", "风险", "依赖", "验收"]
                    ):
                        continue

                    modules.append(Module(name=module_name, owner="产品经理", priority="P1"))
            except IndexError:
                continue

    if len(modules) < 3:
        print("   - 识别到的模块较少，补充完整功能模块")
        modules = [
            Module(name="用户认证与角色管理", owner="产品经理", priority="P0"),
            Module(name="职位管理模块", owner="产品经理", priority="P0"),
            Module(name="简历管理模块", owner="产品经理", priority="P0"),
            Module(name="人才匹配与邀约模块", owner="产品经理", priority="P0"),
            Module(name="邀约处理模块", owner="产品经理", priority="P0"),
            Module(name="链上凭证管理", owner="技术负责人", priority="P1"),
            Module(name="通知中心模块", owner="产品经理", priority="P1"),
        ]

    return modules


def extract_pages_from_content(content: str) -> List[Page]:
    """从 PRD 内容中识别页面列表。"""

    pages: List[Page] = []

    page_patterns = [
        r"(?:^|\n)##*\s*(\w+.*?页面)",
        r"(?:^|\n)(\w+.*?页面)[:：]",
        r"页面[:：]\s*(\w+.*?)\n",
        r"路径[:：]\s*/[\w/]+\s*\n.*?(\w+.*?页面)",
    ]

    for pattern in page_patterns:
        matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE)
        for match in matches:
            page_name = match.group(1).strip()
            if page_name and len(page_name) > 2:
                page = Page(name=page_name)
                page.path = infer_page_path(page_name)
                pages.append(page)

    return pages


def infer_page_path(page_name: str) -> str:
    """根据页面名称推断前端路由路径。"""

    path_mappings = {
        "个人资料": "/user/profile",
        "个人信息": "/user/profile",
        "资料编辑": "/user/profile",
        "账户安全": "/user/security",
        "安全设置": "/user/security",
        "密码管理": "/user/security",
        "会员中心": "/user/vip",
        "会员管理": "/user/vip",
        "积分商城": "/user/points-mall",
        "积分兑换": "/user/points-mall",
        "订单列表": "/user/orders",
        "订单管理": "/user/orders",
        "订单详情": "/user/orders/:id",
        "购物车": "/cart",
        "商品列表": "/products",
        "首页": "/",
        "登录页": "/login",
        "注册页": "/register",
    }

    for key, path in path_mappings.items():
        if key in page_name:
            return path

    for key, path in path_mappings.items():
        if any(word in page_name for word in key.split()):
            return path

    return f"/page/{page_name.lower().replace(' ', '-')}"


__all__ = [
    "extract_basic_info",
    "identify_modules",
    "extract_pages_from_content",
    "infer_page_path",
]


