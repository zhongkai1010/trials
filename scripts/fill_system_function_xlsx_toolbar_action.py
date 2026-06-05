"""为 docs/系统功能清单.xlsx 填充工具栏、操作列、备注（非系统管理模块；结合临床试验业务与已实现 Vue）."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

MODULE_COL = 2
TABLE_COL = 4
COL_TOOLBAR = 9
COL_ACTION = 10
COL_REMARK = 11

WRAP = Alignment(wrap_text=True, vertical="top", horizontal="left")

# 已人工细化过的表：不覆盖工具栏/操作列，仅补备注（若为空）
PRESERVE_TOOLBAR_ACTION = {
    "trials_standard_institution",
    "trials_standard_investigator",
}


def _lines(*parts: str) -> str:
    return "\n".join(parts)


def _remark_multiselect(extra: str = "") -> str:
    base = "表格支持行首多选（勾选或点击行），用于批量删除、批量匹配等工具栏操作。"
    return f"{base}{extra}" if extra else base


def _master_standard(
    entity: str,
    *,
    merge: bool = True,
    match: bool = True,
    copy: bool = True,
) -> dict[str, str]:
    """标准主数据页（机构/研究者/伦理/企业/药品）。"""
    tb = ["新增（维护标准" + entity + "主数据）"]
    if copy:
        tb.append(f"复制（复制勾选行的{entity}名称到剪贴板）")
    if merge:
        tb.append(
            f"合并（至少勾选两条，将别名并入主记录并同步{entity}名称映射，规划/部分已实现）"
        )
    if match:
        tb.extend(
            [
                f"全量匹配（按标准{entity}别名全量回写原始名称表，规划）",
                f"批量匹配（勾选多条执行别名匹配）",
            ]
        )
    tb.append("批量删除（勾选多条物理删除，需二次确认）")
    ac = [
        f"搜索（搜索引擎检索{entity}名称）",
        f"变更（编辑省市区、详细地址等）",
        "别名（维护别名列表并触发匹配，规划）",
        "重置（清除人工维护标记并重新匹配，规划）",
        "删除（单条删除，规划）",
    ]
    rm = _remark_multiselect(
        f" 标准{entity}为临床试验主数据锚点，供 CDE/ChiCTR/CFDI 抓取名称清洗与去重；"
        "行操作超过 3 项时折叠至「更多」。名称列可点击进入详情/别名维护弹窗。"
    )
    return {"toolbar": _lines(*tb), "action": _lines(*ac), "remark": rm}


def _name_mapping(
    entity: str,
    *,
    trial_detail: bool = True,
) -> dict[str, str]:
    tb = [
        "批量匹配（勾选多条，按标准库别名清洗名称并关联标准记录）",
        "批量重置（清除人工维护标记，恢复自动匹配）",
    ]
    ac = []
    if trial_detail:
        ac.extend(
            [
                "查看（CDE/ChiCTR 来源时弹窗展示试验登记详情）",
                "链接（复制名称并打开对应注册中心检索页）",
            ]
        )
    ac.extend(
        [
            f"搜索（检索原始{entity}名称）",
            f"匹配（打开匹配标准{entity}弹窗）",
            "重置（单条清除人工维护状态）",
        ]
    )
    rm = (
        _remark_multiselect(
            f" 本表为各数据源抓取的原始{entity}名称与标准库映射；"
            "第三方 ID 列可跳转试验详情。清洗名列点击进入匹配弹窗。"
        )
    )
    return {"toolbar": _lines(*tb), "action": _lines(*ac), "remark": rm}


def _similarity(entity: str) -> dict[str, str]:
    return {
        "toolbar": _lines(
            "导出（表格工具，导出相似度对列表）",
            "批量标记已处理（对勾选记录标记不再提示，规划）",
        ),
        "action": _lines(
            f"查看来源{entity}",
            f"查看目标{entity}",
            "跳转标准库（打开对应标准主数据行，规划）",
            "确认合并（将来源并入目标标准记录，规划）",
        ),
        "remark": (
            "由算法计算的疑似重复对列表，供数据治理人员审核；"
            "相似度越高越优先处理。当前以只读浏览为主，合并流程在规划中。"
        ),
    }


def _cde_public(page: str, *, id_label: str = "受理号") -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新（按当前筛选重新加载）",
            "导出（表格工具，导出当前页/筛选结果）",
            "打开 CDE 门户（跳转国家药监局药品审评中心相关公示栏目，规划）",
        ),
        "action": _lines(
            "查看详情（弹窗/抽屉展示完整公示字段）",
            f"复制{id_label}（便于在官网或内网检索）",
            "关联临床试验（存在注册号时跳转「CDE 临床试验」主表，规划）",
        ),
        "remark": (
            f"数据来源：CDE 官网爬虫同步的「{page}」公示信息，只读；"
            "用于跟踪药品注册审评进度、沟通交流与目录公示，不参与标准库写操作。"
        ),
    }


def _cde_trial_main() -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新",
            "导出（表格工具）",
            "打开 CDE 药物临床试验登记与信息公示平台（按筛选或选中注册号，规划）",
        ),
        "action": _lines(
            "查看详情（试验方案摘要、入排标准、终点等完整登记信息）",
            "复制注册号",
            "查看申办方（跳转申办方子表并带注册号筛选，规划）",
            "查看机构/研究者（跳转子表，规划）",
        ),
        "remark": (
            "CDE「药物临床试验登记与信息公示」主表；注册号为业务主键。"
            "子表（申办方、机构、研究者、药物、伦理、变更、统计）建议以注册号关联查看。"
        ),
    }


def _cde_trial_child(dim: str) -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新",
            "导出（表格工具）",
            "按注册号筛选（与主表联动，规划）",
        ),
        "action": _lines(
            "查看详情",
            "复制注册号",
            "返回试验主表（带注册号打开 CDE 临床试验列表，规划）",
        ),
        "remark": (
            f"CDE 临床试验登记的「{dim}」明细；建议从主表「临床试验」行进入以保持注册号上下文。"
            "数据只读，由爬虫按公示页面结构同步。"
        ),
    }


def _ctr_public(page: str) -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新",
            "导出（表格工具）",
            "打开 ChiCTR 官网（中国临床试验注册中心，规划）",
        ),
        "action": _lines(
            "查看详情（登记标题、方案、伦理与更新状态等）",
            "复制注册号",
            "返回试验主表（ChiCTR 试验项目，规划）",
        ),
        "remark": (
            f"ChiCTR 爬虫同步的「{page}」数据，只读。"
            "注册号（如 ChiCTRxxxx）为关联键；关注 isDownload/isUpdate 了解附件与修订情况。"
        ),
    }


def _cfdi_public(page: str) -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新",
            "导出（表格工具）",
            "打开 CFDI 备案系统查询页（规划）",
        ),
        "action": _lines(
            "查看详情（备案信息、检查记录、变更明细）",
            "复制备案号",
            "关联标准机构（匹配 trials 标准机构库，规划）",
        ),
        "remark": (
            f"国家药监局「药物临床试验机构备案管理信息平台」同步的{page}；"
            "备案号关联机构与研究者资质，供合规与产能分析，只读。"
        ),
    }


def _region_ref(name: str) -> dict[str, str]:
    return {
        "toolbar": _lines(
            "刷新",
            "导出（表格工具）",
            "触发同步（调用后台爬虫/同步任务，规划）",
        ),
        "action": _lines(
            "查看详情（区划层级、上级关系，规划）",
            "复制编码",
        ),
        "remark": (
            f"基础区划参考数据「{name}」，供机构/试验地址标准化与统计维度使用；"
            "由民政部等公开数据源同步，前台只读，变更走后台任务。"
        ),
    }


# 表名 -> {toolbar, action, remark}
PAGE_UI: dict[str, dict[str, str]] = {
    # —— 机构（行 2、5 保留原工具栏/操作列，此处供备注兜底）——
    "trials_standard_institution": {
        "remark": _remark_multiselect(
            " 前两项行操作外显，别名/重置/删除在「更多」。"
            "标准机构名称列点击打开重置弹窗；清洗名列点击打开别名弹窗。默认每页 20 条。"
        ),
    },
    "trials_institution_name": _name_mapping("机构"),
    "trials_institution_similarity": _similarity("机构"),
    "trials_standard_investigator": {
        "remark": _remark_multiselect(
            " 与标准机构类似：支持新增、机构名变动后的全量/批量匹配、批量删除。"
            "「查看试验」可列出该研究者参与的登记项目（规划关联 CDE/ChiCTR）。"
        ),
    },
    "trials_investigator_name": _name_mapping("研究者"),
    "trials_standard_ethic_committee": _master_standard("伦理委员会", merge=False),
    "trials_ethic_committee_approval": _name_mapping("伦理批件", trial_detail=False),
    "trials_standard_company": _master_standard("企业", merge=True, match=True),
    "trials_company_name": _name_mapping("企业", trial_detail=False),
    "trials_drug_name": _name_mapping("药品", trial_detail=False),
    "trials_standard_drug": _master_standard("药品", merge=False, match=True),
    # —— CDE 公示 ——
    "cde_accept": _cde_public("受理品种"),
    "cde_accept_review": _cde_public("审评进度"),
    "cde_review_new": _cde_public("新报品种"),
    "cde_review_supplement": _cde_public("补充申请"),
    "cde_review_direct": _cde_public("直接审批"),
    "cde_communication": _cde_public("沟通交流", id_label="会议编号"),
    "cde_consultation": _cde_public("附条件批准"),
    "cde_breakthrough": _cde_public("突破性治疗"),
    "cde_priority": _cde_public("优先审评"),
    "cde_problem": {
        "toolbar": _lines("刷新", "导出（表格工具）"),
        "action": _lines(
            "查看详情（问题描述与答复要点）",
            "复制问题标题",
        ),
        "remark": "CDE 共性问题答复库，供审评与申办方参考；只读。",
    },
    "cde_default": _cde_public("临床试验默示许可", id_label="注册号"),
    "cde_chemical_drug": _cde_public("化学药品目录", id_label="批准文号"),
    "cde_material_api": _cde_public("原料药登记", id_label="登记号"),
    "cde_material_certificate": _cde_public("药用辅料登记", id_label="登记号"),
    "cde_material_package": _cde_public("药包材登记", id_label="登记号"),
    "cde_market_drug": _cde_public("上市药品目录", id_label="批准文号"),
    "cde_timeline_accept": {
        **_cde_public("受理号时间线", id_label="受理号"),
        "remark": "按受理号展示审评关键节点时间轴，便于判断停留阶段与周期。",
    },
    "cde_timeline_company": {
        **_cde_public("企业时间线", id_label="企业名称"),
        "remark": "按企业维度聚合 CDE 节点，用于跟踪同一申办方多条受理的并行进度。",
    },
    # —— CDE 试验登记 ——
    "cde_trial": _cde_trial_main(),
    "cde_trial_sponsor": _cde_trial_child("申办方"),
    "cde_trial_institution": _cde_trial_child("试验机构"),
    "cde_trial_investigator": _cde_trial_child("试验研究者"),
    "cde_trial_drug": _cde_trial_child("试验药物"),
    "cde_trial_ethic": _cde_trial_child("伦理审查"),
    "cde_trial_change_log": _cde_trial_child("变更日志"),
    "cde_trial_statistic": _cde_trial_child("试验统计"),
    # —— ChiCTR ——
    "ctr_trial_detail": _ctr_public("试验项目"),
    "ctr_trial_institution": _ctr_public("试验机构"),
    "ctr_trial_investigator": _ctr_public("试验研究者"),
    "ctr_trial_disease": _ctr_public("目标疾病"),
    "ctr_trial_ethic": _ctr_public("伦理委员会"),
    "ctr_trial_change": _ctr_public("变更记录"),
    # —— CFDI ——
    "cfdi_institution": _cfdi_public("机构备案"),
    "cfdi_investigator": _cfdi_public("研究者备案"),
    "cfdi_inspection": _cfdi_public("监督检查"),
    "cfdi_institution_change": _cfdi_public("机构变更记录"),
    # —— 行政区划 ——
    "region_dmfw_mca": _region_ref("地名服务区划（MCA）"),
    "region_xzqh_mca": _region_ref("行政区划基础（MCA）"),
    "region_country_code": _region_ref("国家编码"),
    "region_standard_flat": _region_ref("标准区域平铺"),
    # —— 个人中心 ——
    "user_query_preset": {
        "toolbar": _lines(
            "新增预设（保存当前列表筛选条件与列偏好）",
            "删除（批量删除勾选预设）",
        ),
        "action": _lines(
            "编辑（修改预设名称与条件）",
            "设为默认（登录后自动应用该筛选）",
            "删除",
            "复制（基于当前预设另存）",
        ),
        "remark": (
            "用户级查询方案，便于反复执行同一批试验/机构检索；"
            "与业务主数据无关，仅存于用户配置表。"
        ),
    },
}


def _unmerge_row_cells(ws, row: int, cols: list[int]) -> None:
    to_unmerge = []
    for merged in ws.merged_cells.ranges:
        if merged.min_row <= row <= merged.max_row:
            for c in cols:
                if merged.min_col <= c <= merged.max_col:
                    to_unmerge.append(str(merged))
                    break
    for ref in to_unmerge:
        ws.unmerge_cells(ref)


def _set_cell(ws, row: int, col: int, text: str) -> None:
    _unmerge_row_cells(ws, row, [col])
    cell = ws.cell(row, col)
    cell.value = text
    cell.alignment = WRAP
    lines = max(1, text.count("\n") + 1)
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
    filled_tb = filled_ac = filled_rm = 0
    skipped_preserve = 0

    for r in range(2, ws.max_row + 1):
        table = ws.cell(r, TABLE_COL).value
        if not table:
            continue
        key = str(table).strip()
        if _row_module(ws, r) == "系统管理":
            continue
        ui = PAGE_UI.get(key)
        if not ui:
            continue

        preserve = key in PRESERVE_TOOLBAR_ACTION
        cur_tb = ws.cell(r, COL_TOOLBAR).value
        cur_ac = ws.cell(r, COL_ACTION).value
        cur_rm = ws.cell(r, COL_REMARK).value

        if preserve:
            skipped_preserve += 1
            if ui.get("remark") and not cur_rm:
                _set_cell(ws, r, COL_REMARK, ui["remark"])
                filled_rm += 1
            continue

        if ui.get("toolbar"):
            _set_cell(ws, r, COL_TOOLBAR, ui["toolbar"])
            filled_tb += 1
        if ui.get("action"):
            _set_cell(ws, r, COL_ACTION, ui["action"])
            filled_ac += 1
        if ui.get("remark"):
            _set_cell(ws, r, COL_REMARK, ui["remark"])
            filled_rm += 1

    wb.save(XLSX_PATH)
    print(
        f"工具栏 {filled_tb} 行，操作列 {filled_ac} 行，备注 {filled_rm} 行；"
        f"保留已填主数据 {skipped_preserve} 表 -> {XLSX_PATH}"
    )


if __name__ == "__main__":
    main()
