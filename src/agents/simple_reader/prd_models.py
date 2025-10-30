"""PRD 数据模型定义模块。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ProductInfo:
    """产品基础信息结构。"""

    name: str = ""
    version: str = ""
    owner: str = ""
    create_date: str = ""
    launch_date: str = ""


@dataclass
class Component:
    """页面组件信息结构。"""

    name: str = ""
    content: str = ""
    display_state: str = ""
    user_interaction: str = ""
    jump_relation: str = ""


@dataclass
class Page:
    """页面信息结构。"""

    name: str = ""
    path: str = ""
    overview: str = ""
    core_functions: List[str] | None = None
    components: List[str] | None = None
    page_components: Dict[str, str] | None = None
    jump_relations: Dict[str, str] | None = None
    component_details: List[Component] | None = None

    def __post_init__(self) -> None:
        if self.core_functions is None:
            self.core_functions = []
        if self.components is None:
            self.components = []
        if self.page_components is None:
            self.page_components = {}
        if self.jump_relations is None:
            self.jump_relations = {}
        if self.component_details is None:
            self.component_details = []


@dataclass
class Module:
    """功能模块信息结构。"""

    name: str = ""
    owner: str = ""
    priority: str = ""
    pages: List[Page] | None = None

    def __post_init__(self) -> None:
        if self.pages is None:
            self.pages = []


__all__ = [
    "Component",
    "Module",
    "Page",
    "ProductInfo",
]


