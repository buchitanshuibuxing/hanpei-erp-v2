"""角色 × 模块 × 动作 权限矩阵（唯一事实来源）。

new-erp 原有 `see_cost` / `see_all` 两个开关只覆盖「成本脱敏 / 数据隔离」，
这里补齐模块级动作矩阵，供新接口用 `deps.require(module, action)` 校验。
保持渐进式：不替换现有 172 条路由的鉴权，避免破坏业务界面。

角色取值为 User.role 的中文值（管理员/老板/业务员/跟单/采购/财务/仓管）。
`settings.role_permissions` 的可视化配置优先级仍高于本矩阵（见 deps.py）。
"""
MODULES = {
    "product": "产品中心", "crm": "客户关系", "quotation": "询报价",
    "order": "销售订单", "purchase": "采购管理", "inventory": "库存管理",
    "shipment": "出运跟单", "document": "单证管理", "finance": "财务管理",
    "report": "报表看板", "system": "系统管理", "material": "素材管理",
    "lead": "获客名录", "portal": "客户门户", "claim": "售后索赔",
    "mail": "邮件归档",
}
ACTIONS = {"view": "查看", "create": "新增", "edit": "编辑", "delete": "删除",
           "approve": "审批", "export": "导出", "cost": "成本可见"}
ROLES = {"管理员": "系统管理员", "老板": "老板/主管", "业务员": "业务员",
         "跟单": "跟单员", "采购": "采购员", "财务": "财务", "仓管": "仓管"}
ALL = set(ACTIONS)

_MATRIX = {
    "业务员": {
        "product": {"view", "export"}, "crm": {"view", "create", "edit"},
        "quotation": {"view", "create", "edit", "export"},
        "order": {"view", "create", "edit", "export"},
        "shipment": {"view"}, "document": {"view", "export"},
        "report": {"view", "export"}, "material": {"view", "create", "edit", "export"},
        "lead": {"view", "create", "edit"}, "portal": {"view"},
        "claim": {"view", "create"}, "mail": {"view"},
    },
    "跟单": {
        "product": {"view"}, "crm": {"view"}, "quotation": {"view"},
        "order": {"view", "edit"}, "purchase": {"view"}, "inventory": {"view"},
        "shipment": {"view", "create", "edit"},
        "document": {"view", "create", "edit", "export"},
        "report": {"view"}, "material": {"view"},
    },
    "采购": {
        "product": {"view", "edit", "cost"}, "crm": {"view"}, "order": {"view"},
        "purchase": ALL, "inventory": {"view", "cost"}, "shipment": {"view"},
        "report": {"view", "export"},
    },
    "财务": {
        "product": {"view", "cost"}, "crm": {"view"},
        "quotation": {"view", "export"}, "order": {"view", "export"},
        "purchase": {"view", "cost"}, "inventory": {"view", "cost"},
        "shipment": {"view"}, "document": {"view", "export"},
        "finance": ALL, "report": ALL, "system": {"view"},
        "portal": {"view", "edit"}, "claim": {"view", "edit", "approve"},
    },
    "仓管": {
        "product": {"view"}, "purchase": {"view", "edit"},
        "inventory": ALL, "shipment": {"view"}, "report": {"view"},
    },
}

ADMIN_ROLES = {"管理员", "老板"}
# 成本字段可见 / 跨业务员数据可见的角色（与矩阵保持一致）
COST_ROLES = {"采购", "财务"}
SEE_ALL_ROLES = {"管理员", "老板", "财务", "跟单", "采购", "仓管"}


def can(role: str, module: str, action: str) -> bool:
    if role in ADMIN_ROLES:
        return True
    return action in _MATRIX.get(role, {}).get(module, set())


def cost_visible(role: str) -> bool:
    return role in ADMIN_ROLES or role in COST_ROLES


def see_all(role: str) -> bool:
    return role in ADMIN_ROLES or role in SEE_ALL_ROLES


def matrix() -> dict:
    """供系统管理界面/验收读取的完整矩阵。"""
    return {
        "modules": MODULES,
        "actions": ACTIONS,
        "roles": ROLES,
        "by_role": {
            role: ({m: sorted(ALL) for m in MODULES} if role in ADMIN_ROLES
                   else {m: sorted(a) for m, a in _MATRIX.get(role, {}).items()})
            for role in ROLES
        },
        "cost_visible": sorted(role for role in ROLES if cost_visible(role)),
        "see_all": sorted(role for role in ROLES if see_all(role)),
    }
