"""根据 trials-web-api ORM 模型填充 docs/系统功能清单.xlsx 的模块/页面/表名列."""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "trials-web-api" / "app" / "database" / "models"
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

SKIP_FILES = {"base.py", "soft_delete.py", "sync_guid.py", "__init__.py"}

FOLDER_MODULE = {
    "trials_institution": "机构",
    "trials_investigator": "研究者",
    "trials_ethic": "伦理委员会",
    "trials_company": "药企&生物公司",
    "trials_drug": "药品",
    "cde": "CDE",
    "cde_trial": "CDE",
    "chictr": "中国临床",
    "cfdi": "CFDI",
    "region": "行政区划",
    "system": "系统管理",
    "user": "个人中心",
}

PAGE_OVERRIDES: dict[str, str] = {
    "cde_accept": "受理品种表",
    "cde_accept_review": "审评进度表",
    "cde_review_new": "新报品种公示表",
    "cde_review_supplement": "补充申请公示表",
    "cde_review_direct": "直接审批公示表",
    "cde_communication": "沟通交流表",
    "cde_consultation": "附条件批准公示",
    "cde_breakthrough": "突破性治疗",
    "cde_priority": "优先审评",
    "cde_problem": "共性问题公示",
    "cde_default": "临床试验默示许可",
    "cde_chemical_drug": "化学药品目录",
    "cde_material_api": "原料药登记",
    "cde_material_certificate": "药用辅料登记",
    "cde_material_package": "药包材登记数据",
    "cde_market_drug": "上市药品目录",
    "cde_timeline_accept": "受理号时间线",
    "cde_timeline_company": "企业时间线",
    "cde_trial": "临床试验",
    "cde_trial_sponsor": "申办方",
    "cde_trial_institution": "试验机构",
    "cde_trial_investigator": "试验研究者",
    "cde_trial_drug": "试验药物明细",
    "cde_trial_ethic": "伦理委员会审查",
    "cde_trial_change_log": "变更日志",
    "cde_trial_statistic": "试验统计",
    "ctr_trial": "试验项目",
    "ctr_trial_detail": "试验详情",
    "ctr_trial_institution": "试验机构",
    "ctr_trial_investigator": "试验研究者",
    "ctr_trial_disease": "目标疾病",
    "ctr_trial_ethic": "伦理委员会",
    "ctr_trial_change": "变更记录",
    "ctr_trial_change_detail": "变更详情",
    "cfdi_institution": "机构备案信息",
    "cfdi_investigator": "机构备案研究者",
    "cfdi_inspection": "监督检查",
    "cfdi_institution_change": "机构变更记录",
    "region_dmfw_mca": "地名服务区划 MCA",
    "region_xzqh_mca": "行政区划基础 MCA",
    "region_country_code": "国家编码",
    "region_standard_flat": "标准区域平铺",
    "sys_user": "用户管理",
    "sys_role": "角色管理",
    "sys_menu": "菜单管理",
    "sys_dictionary_group": "字典管理",
    "sys_dictionary_item": "字典项",
    "file_record": "文件管理",
    "sys_login_log": "登录日志",
    "sys_operation_log": "操作日志",
    "sys_config": "系统配置",
    "sys_task": "定时任务",
    "user_query_preset": "我的资料",
    "trials_standard_institution": "试验机构",
    "trials_institution_name": "机构项目",
    "trials_institution_similarity": "机构相似度",
    "trials_standard_investigator": "试验研究者",
    "trials_investigator_name": "研究者项目",
    "trials_standard_ethic_committee": "伦理委员会",
    "trials_ethic_committee_approval": "伦理审批",
    "trials_standard_company": "企业名录",
    "trials_company_name": "事件汇总",
    "trials_drug_name": "试验药品",
    "trials_standard_drug": "药品别名",
}

REVIEW_CENTER = [
    ("评审中心", "受理品种目录", "cde_accept"),
    ("评审中心", "在审品种目录", "cde_accept_review"),
]

SKIP_TABLES = {"sys_user_role", "sys_role_menu", "sys_captcha"}

TABLE_ORDER = [
    "trials_standard_institution",
    "trials_institution_name",
    "trials_institution_similarity",
    "trials_standard_investigator",
    "trials_investigator_name",
    "trials_standard_ethic_committee",
    "trials_ethic_committee_approval",
    "trials_standard_company",
    "trials_company_name",
    "trials_drug_name",
    "trials_standard_drug",
    "cde_accept",
    "cde_accept_review",
    "cde_review_new",
    "cde_review_supplement",
    "cde_review_direct",
    "cde_communication",
    "cde_consultation",
    "cde_breakthrough",
    "cde_priority",
    "cde_problem",
    "cde_default",
    "cde_chemical_drug",
    "cde_material_api",
    "cde_material_certificate",
    "cde_material_package",
    "cde_market_drug",
    "cde_timeline_accept",
    "cde_timeline_company",
    "cde_trial",
    "cde_trial_sponsor",
    "cde_trial_institution",
    "cde_trial_investigator",
    "cde_trial_drug",
    "cde_trial_ethic",
    "cde_trial_change_log",
    "cde_trial_statistic",
    "ctr_trial",
    "ctr_trial_detail",
    "ctr_trial_institution",
    "ctr_trial_investigator",
    "ctr_trial_disease",
    "ctr_trial_ethic",
    "ctr_trial_change",
    "ctr_trial_change_detail",
    # 评审中心在 build_rows 中插入
    "cfdi_institution",
    "cfdi_investigator",
    "cfdi_inspection",
    "cfdi_institution_change",
    "region_dmfw_mca",
    "region_xzqh_mca",
    "region_country_code",
    "region_standard_flat",
    # 个人中心在 build_rows 末尾插入
    "sys_user",
    "sys_role",
    "sys_menu",
    "sys_dictionary_group",
    "sys_dictionary_item",
    "file_record",
    "sys_login_log",
    "sys_operation_log",
    "sys_config",
    "sys_task",
]

PLACEHOLDER_ROWS = [
    ("个人中心", "我的消息-系统通知"),
    ("个人中心", "我的消息-用户私信"),
    ("个人中心", "我的消息-待办事项"),
]


def _parse_docstring_title(text: str) -> str | None:
    m = re.search(r'^"""(.+?)"""', text, re.DOTALL)
    if not m:
        return None
    first = m.group(1).strip().split("\n")[0].strip()
    first = re.sub(r"^CDE\s*药品审评\s*[—\-]\s*", "", first)
    first = re.sub(r"^CDE\s*临床试验\s*[—\-]\s*", "", first)
    first = re.sub(r"^ChiCTR\s*[—\-]\s*", "", first)
    return first or None


def collect_models() -> dict[str, tuple[str, str]]:
    meta: dict[str, tuple[str, str]] = {}
    for py in sorted(MODELS_DIR.rglob("*.py")):
        if py.name in SKIP_FILES:
            continue
        rel = py.relative_to(MODELS_DIR)
        if len(rel.parts) < 2:
            continue
        folder = rel.parts[0]
        module = FOLDER_MODULE.get(folder)
        if not module:
            continue
        text = py.read_text(encoding="utf-8")
        tablename = None
        for m in re.finditer(r'__tablename__\s*=\s*["\']([^"\']+)["\']', text):
            tablename = m.group(1)
            break
        if not tablename:
            continue
        page = PAGE_OVERRIDES.get(tablename) or _parse_docstring_title(text)
        if not page:
            cm = re.search(r'class\s+\w+.*?:\s*\n\s+"""([^"]+)"""', text)
            if cm:
                page = cm.group(1).strip().split("\n")[0]
        if not page:
            page = tablename
        meta[tablename] = (module, page)
    return meta


def _append_with_module_style(
    rows: list[tuple[str | None, str, str | None]],
    module: str,
    page: str,
    table: str | None,
    last_module: str | None,
) -> str:
    mod_cell = module if module != last_module else None
    rows.append((mod_cell, page, table))
    return module if mod_cell else last_module or module


def build_rows(
    meta: dict[str, tuple[str, str]],
) -> list[tuple[str | None, str, str | None]]:
    rows: list[tuple[str | None, str, str | None]] = []
    seen: set[str] = set()
    last_module: str | None = None

    def _flush_tables(tables: list[str]) -> None:
        nonlocal last_module
        for table in tables:
            if table in SKIP_TABLES or table not in meta or table in seen:
                continue
            module, page = meta[table]
            last_module = _append_with_module_style(
                rows, module, page, table, last_module
            )
            seen.add(table)

    idx_review = TABLE_ORDER.index("cfdi_institution")
    _flush_tables(TABLE_ORDER[:idx_review])
    last_module = None
    for module, page, table in REVIEW_CENTER:
        if table not in meta:
            continue
        last_module = _append_with_module_style(rows, module, page, table, last_module)
        seen.add(table)
    idx_sys = TABLE_ORDER.index("sys_user")
    _flush_tables(TABLE_ORDER[idx_review:idx_sys])
    seen.add("user_query_preset")
    last_module = None
    if "user_query_preset" in meta:
        module, page = meta["user_query_preset"]
        last_module = _append_with_module_style(
            rows, module, page, "user_query_preset", last_module
        )
    for module, page in PLACEHOLDER_ROWS:
        last_module = _append_with_module_style(rows, module, page, None, last_module)
    _flush_tables(TABLE_ORDER[idx_sys:])

    for table, (module, page) in sorted(meta.items()):
        if table in seen or table in SKIP_TABLES:
            continue
        last_module = _append_with_module_style(rows, module, page, table, last_module)
        seen.add(table)

    return rows


def main() -> None:
    meta = collect_models()
    data_rows = build_rows(meta)

    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb["Sheet1"]

    for merged in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged))

    old_extra: dict[str, list] = {}
    for r in range(2, 191):
        table = str(ws.cell(r, 4).value or "").strip()
        page = str(ws.cell(r, 3).value or "").strip()
        key = table or page
        if key and any(ws.cell(r, c).value for c in range(5, 12)):
            old_extra[key] = [ws.cell(r, c).value for c in range(5, 12)]

    for r in range(2, ws.max_row + 1):
        for c in range(1, 5):
            ws.cell(r, c).value = None

    seq = 4
    for idx, (module, page, table) in enumerate(data_rows):
        r = 2 + idx
        ws.cell(r, 1).value = seq
        ws.cell(r, 2).value = module
        ws.cell(r, 3).value = page
        ws.cell(r, 4).value = table
        seq += 1
        if table and table in old_extra:
            extra = old_extra[table]
        elif page in old_extra:
            extra = old_extra[page]
        else:
            extra = None
        if extra:
            for c, val in enumerate(extra, start=5):
                ws.cell(r, c).value = val

    wb.save(XLSX_PATH)
    with_table = sum(1 for _, _, t in data_rows if t)
    print(f"已写入 {len(data_rows)} 行（含表名 {with_table} 条）-> {XLSX_PATH}")


if __name__ == "__main__":
    main()
