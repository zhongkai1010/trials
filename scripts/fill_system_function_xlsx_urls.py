"""根据 menu/defaults.py 为 docs/系统功能清单.xlsx 填充「访问地址」列."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS_PATH = ROOT / "trials-web-api" / "app" / "core" / "seeds" / "menu" / "defaults.py"
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

URL_COL = 6
TABLE_COL = 4
PAGE_COL = 3

# 表名 -> 菜单 seed_key（无独立菜单的表指向承载页）
TABLENAME_TO_SEED_KEY: dict[str, str] = {
    "trials_standard_institution": "trials_institution_list",
    "trials_institution_name": "trials_institution_name",
    "trials_institution_similarity": "trials_institution_similarity",
    "trials_standard_investigator": "trials_investigator_list",
    "trials_investigator_name": "trials_investigator_name",
    "trials_standard_ethic_committee": "trials_ethic_committee_standard",
    "trials_ethic_committee_approval": "trials_ethic_committee_approval",
    "trials_standard_company": "trials_company_standard",
    "trials_company_name": "trials_company_name",
    "trials_standard_drug": "trials_drug_standard",
    "trials_drug_name": "trials_drug_name",
    "cde_accept": "cde_accept",
    "cde_accept_review": "cde_accept_review",
    "cde_review_new": "cde_review_new",
    "cde_review_supplement": "cde_review_supplement",
    "cde_review_direct": "cde_review_direct",
    "cde_communication": "cde_communication",
    "cde_consultation": "cde_consultation",
    "cde_breakthrough": "cde_breakthrough",
    "cde_priority": "cde_priority",
    "cde_problem": "cde_problem",
    "cde_default": "cde_default",
    "cde_chemical_drug": "cde_chemical_drug",
    "cde_material_api": "cde_material_api",
    "cde_material_certificate": "cde_material_certificate",
    "cde_material_package": "cde_material_package",
    "cde_market_drug": "cde_market_drug",
    "cde_timeline_accept": "cde_timeline_accept",
    "cde_timeline_company": "cde_timeline_company",
    "cde_trial": "cde_trials_trial",
    "cde_trial_sponsor": "cde_trials_sponsor",
    "cde_trial_institution": "cde_trials_institution",
    "cde_trial_investigator": "cde_trials_investigator",
    "cde_trial_drug": "cde_trials_drug",
    "cde_trial_ethic": "cde_trials_ethic",
    "cde_trial_change_log": "cde_trials_change_log",
    "cde_trial_statistic": "cde_trials_statistic",
    "ctr_trial": "chictr_trial",
    "ctr_trial_detail": "chictr_trial",
    "ctr_trial_institution": "chictr_institution",
    "ctr_trial_investigator": "chictr_investigator",
    "ctr_trial_disease": "chictr_disease",
    "ctr_trial_ethic": "chictr_ethic",
    "ctr_trial_change": "chictr_change",
    "ctr_trial_change_detail": "chictr_change",
    "cfdi_institution": "cfdi_institution",
    "cfdi_investigator": "cfdi_investigator",
    "cfdi_inspection": "cfdi_inspection",
    "cfdi_institution_change": "cfdi_institution_change",
    "region_dmfw_mca": "region_dmfw_mca",
    "region_xzqh_mca": "region_xzqh_mca",
    "region_country_code": "region_country_code",
    "region_standard_flat": "region_standard_flat",
    "user_query_preset": "user_profile",
    "sys_user": "system_user",
    "sys_role": "system_role",
    "sys_menu": "system_menu",
    "sys_dictionary_group": "system_dictionary",
    "sys_dictionary_item": "system_dictionary",
    "file_record": "system_file",
    "sys_login_log": "system_login_record",
    "sys_operation_log": "system_operation_record",
    "sys_config": "system_config",
    "sys_task": "system_task",
}

# 无表名占位行：页面标题 -> seed_key
PAGE_TO_SEED_KEY: dict[str, str] = {
    "我的消息-系统通知": "user_message",
    "我的消息-用户私信": "user_message",
    "我的消息-待办事项": "user_message",
}


def parse_menu_paths() -> dict[str, str]:
    """解析 defaults.py，返回 seed_key -> 访问路径（仅 component 类路由）。"""
    text = DEFAULTS_PATH.read_text(encoding="utf-8")
    tree = ast.parse(text)
    paths: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name != "get_default_sys_menu_seed_definitions":
            continue
        for stmt in node.body:
            if not isinstance(stmt, ast.Return) or not stmt.value:
                continue
            for item in stmt.value.elts:
                if not isinstance(item, ast.Call):
                    continue
                args = item.args
                if len(args) < 5:
                    continue
                seed_key = _str_lit(args[0])
                menu_type = _str_lit(args[3])
                path = _str_lit(args[4])
                if not seed_key or not path:
                    continue
                if menu_type == "C" and path.startswith("/"):
                    paths[seed_key] = path
    return paths


def _str_lit(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def build_tablename_to_path() -> dict[str, str]:
    seed_paths = parse_menu_paths()
    result: dict[str, str] = {}
    for table, seed_key in TABLENAME_TO_SEED_KEY.items():
        path = seed_paths.get(seed_key)
        if path:
            result[table] = path
    return result


def fill_url_column(ws) -> tuple[int, list[str]]:
    path_map = build_tablename_to_path()
    filled = 0
    missing: list[str] = []
    for r in range(2, ws.max_row + 1):
        table = ws.cell(r, TABLE_COL).value
        page = ws.cell(r, PAGE_COL).value
        path = None
        if table and str(table).strip():
            path = path_map.get(str(table).strip())
        elif page and str(page).strip():
            seed = PAGE_TO_SEED_KEY.get(str(page).strip())
            if seed:
                path_map_all = parse_menu_paths()
                path = path_map_all.get(seed)
        if path:
            cell = ws.cell(r, URL_COL)
            cell.value = path
            cell.alignment = Alignment(horizontal="left", vertical="center")
            filled += 1
        elif (table and str(table).strip()) or (page and str(page).strip()):
            key = str(table or page).strip()
            if key not in missing:
                missing.append(key)
    return filled, missing


def main() -> None:
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb.active
    filled, missing = fill_url_column(ws)
    wb.save(XLSX_PATH)
    print(f"已填充 {filled} 行访问地址 -> {XLSX_PATH}")
    if missing:
        print("未匹配路径:", ", ".join(missing))


if __name__ == "__main__":
    main()
