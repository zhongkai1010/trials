"""根据 trials-web-admin system 视图填充功能清单中系统管理模块的 UI 说明列."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

MODULE_COL = 2
TABLE_COL = 4
COL_TABLE = 7
COL_FILTER = 8
COL_TOOLBAR = 9
COL_ACTION = 10
COL_REMARK = 11

WRAP = Alignment(wrap_text=True, vertical="top", horizontal="left")

# 表名 -> 四列文案（与 views/system 下 index.vue、*-search.vue 一致）
SYSTEM_UI: dict[str, dict[str, str]] = {
    "sys_user": {
        "remark": "表格行首支持多选用户（点击行或勾选），用于批量删除、导入等批量操作。",
        "table": "\n".join(
            [
                "序号",
                "头像",
                "用户名",
                "账号",
                "昵称",
                "性别",
                "手机号",
                "邮箱",
                "管理员",
                "创建时间",
                "状态",
                "操作",
            ]
        ),
        "filter": "\n".join(
            [
                "用户账号",
                "用户名",
                "状态（正常/停用/锁定）",
            ]
        ),
        "toolbar": "\n".join(
            [
                "新增",
                "批量删除",
                "导入",
                "导出（表格工具）",
                "打印（表格工具）",
            ]
        ),
        "action": "\n".join(
            [
                "查看",
                "编辑",
                "变更状态（更多）",
                "查看角色（更多）",
                "分配角色（更多）",
                "重置密码（更多）",
                "删除用户（更多）",
            ]
        ),
    },
    "sys_role": {
        "remark": "表格行首支持多选角色（点击行或勾选），用于批量删除。",
        "table": "\n".join(
            [
                "序号",
                "角色名称",
                "角色标识",
                "权重",
                "用户数量（可点击查看已分配用户）",
                "是否系统",
                "状态（非系统角色为开关）",
                "更新时间",
                "操作",
            ]
        ),
        "filter": "\n".join(
            [
                "角色名称",
                "角色标识",
                "状态（正常/停用）",
            ]
        ),
        "toolbar": "\n".join(["新增", "批量删除", "导出（表格工具）", "打印（表格工具）"]),
        "action": "\n".join(
            [
                "修改",
                "分配权限",
                "分配用户（更多）",
                "删除（更多，系统内置角色不可删）",
            ]
        ),
    },
    "sys_menu": {
        "table": "\n".join(
            [
                "序号",
                "菜单名称（含图标）",
                "路由或外链地址",
                "组件路径",
                "权限标识",
                "菜单类型（目录/菜单/按钮）",
                "排序",
                "可见",
                "操作",
            ]
        ),
        "filter": "\n".join(["菜单名称", "菜单地址", "权限标识"]),
        "toolbar": "\n".join(["新增", "展开全部", "折叠全部", "导出（表格工具）"]),
        "action": "\n".join(["添加子级", "修改", "删除"]),
    },
    "sys_dictionary_group": {
        "table": "\n".join(
            [
                "（左侧字典组树）字典名称、字典类型编码",
                "（右侧字典项表见「字典项」行）",
            ]
        ),
        "filter": "\n".join(["输入字典名称搜索（左侧树筛选）"]),
        "toolbar": "\n".join(["新增字典组", "修改字典组", "删除字典组"]),
        "action": "\n".join(["点击树节点加载右侧字典项列表"]),
    },
    "sys_dictionary_item": {
        "remark": "表格行首支持多选字典项（点击行或勾选），用于批量删除。",
        "table": "\n".join(
            [
                "序号",
                "字典名",
                "字典值",
                "排序号",
                "默认",
                "创建时间",
                "操作",
            ]
        ),
        "filter": "\n".join(["字典名（模糊）", "字典值（模糊）"]),
        "toolbar": "\n".join(["新增", "批量添加", "删除", "导出（表格工具）", "打印（表格工具）"]),
        "action": "\n".join(["修改", "删除"]),
    },
    "file_record": {
        "remark": "表格行首支持多选文件记录（勾选），用于批量删除。",
        "table": "\n".join(
            [
                "序号",
                "原始文件名",
                "业务类型",
                "业务 UID",
                "存储路径",
                "MIME",
                "文件大小",
                "上传人",
                "上传 IP",
                "是否公开（列内开关）",
                "创建时间",
                "操作",
            ]
        ),
        "filter": "\n".join(
            [
                "原始文件名（模糊）",
                "业务 UID（精确）",
                "业务类型",
                "上传人（模糊）",
                "是否公开",
            ]
        ),
        "toolbar": "\n".join(["上传", "批量上传", "批量删除"]),
        "action": "\n".join(["查看（图片预览/其它下载）", "下载", "删除"]),
    },
    "sys_login_log": {
        "table": "\n".join(
            [
                "序号",
                "账号",
                "用户名",
                "IP地址",
                "设备型号",
                "操作系统",
                "浏览器",
                "操作类型",
                "备注",
                "登录时间",
            ]
        ),
        "filter": "\n".join(["用户账号", "登录时间（日期范围）"]),
        "toolbar": "\n".join(["导出"]),
        "action": "—（只读列表，无行操作）",
    },
    "sys_operation_log": {
        "table": "\n".join(
            [
                "序号",
                "账号",
                "用户名",
                "操作模块",
                "操作功能",
                "请求地址",
                "请求方式",
                "状态",
                "耗时",
                "操作时间",
                "操作",
            ]
        ),
        "filter": "\n".join(
            [
                "用户账号",
                "操作模块",
                "操作时间（日期时间范围）",
                "用户名（展开）",
                "请求地址（展开）",
                "返回结果（展开）",
                "状态（展开，成功/失败）",
            ]
        ),
        "toolbar": "\n".join(["导出"]),
        "action": "\n".join(["详情"]),
    },
    "sys_config": {
        "table": "\n".join(
            [
                "序号",
                "配置键",
                "配置描述",
                "值类型",
                "敏感（列内开关）",
                "配置值（敏感项显示****）",
                "是否公开（列内开关）",
                "更新时间",
                "操作",
            ]
        ),
        "filter": "\n".join(["配置键", "值类型", "描述", "是否公开"]),
        "toolbar": "\n".join(["同步配置"]),
        "action": "\n".join(["修改配置值", "解码（敏感项）"]),
    },
    "sys_task": {
        "table": "—（前端 views/system 下暂无对应页面，待实现后补充）",
        "filter": "—",
        "toolbar": "—",
        "action": "—",
    },
}


def _set_cell(ws, row: int, col: int, text: str) -> None:
    cell = ws.cell(row, col)
    cell.value = text
    cell.alignment = WRAP
    lines = text.count("\n") + 1
    height = min(409, max(15, lines * 15))
    if ws.row_dimensions[row].height is None or (ws.row_dimensions[row].height or 0) < height:
        ws.row_dimensions[row].height = height


def _row_module(ws, row: int) -> str | None:
    for rr in range(row, 1, -1):
        val = ws.cell(rr, MODULE_COL).value
        if val:
            return str(val).strip()
    return None


def main() -> None:
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb.active
    filled = 0
    for r in range(2, ws.max_row + 1):
        table = ws.cell(r, TABLE_COL).value
        if not table:
            continue
        key = str(table).strip()
        ui = SYSTEM_UI.get(key)
        if not ui:
            continue
        if _row_module(ws, r) != "系统管理":
            continue
        _set_cell(ws, r, COL_TABLE, ui["table"])
        _set_cell(ws, r, COL_FILTER, ui["filter"])
        _set_cell(ws, r, COL_TOOLBAR, ui["toolbar"])
        _set_cell(ws, r, COL_ACTION, ui["action"])
        remark = ui.get("remark", "")
        if remark:
            _set_cell(ws, r, COL_REMARK, remark)
        filled += 1
    wb.save(XLSX_PATH)
    print(f"已填充系统管理 UI 说明 {filled} 行 -> {XLSX_PATH}")


if __name__ == "__main__":
    main()
