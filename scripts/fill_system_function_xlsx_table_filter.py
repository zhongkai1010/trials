"""根据表字段与前端页面（优先 trials-institution 等已实现页）填充功能清单的表格列、筛选条件."""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
VIEWS = ROOT / "trials-web-admin" / "src" / "views"
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

MODULE_COL = 2
TABLE_COL = 4
FIELDS_COL = 5
URL_COL = 6
COL_TABLE = 7
COL_FILTER = 8

WRAP = Alignment(wrap_text=True, vertical="top", horizontal="left")

SKIP_FIELD = {"主键编号", "是否删除", "同步标识GUID"}
SKIP_COLUMN_LABEL = {"复选框", "selection", "ID"}  # ID 可选保留，见各表覆盖

# 强制按 Vue/规范刷新（机构三页等）
FORCE_TABLES = {
    "trials_standard_institution",
    "trials_institution_name",
    "trials_institution_similarity",
}

# 无独立列表页：按主表承载说明
CHILD_TABLE_NOTE = {
    "ctr_trial_detail": "列表展示字段与「试验项目」主表一致（/chictr/trial），详情字段在弹窗/详情页查看。",
    "cde_trial_drug": "建议在 CDE 临床试验主表行查看；本表为试验药物明细，列表字段见主表或详情。",
    "cde_trial_ethic": "建议在 CDE 临床试验主表行查看；本表为伦理审查明细。",
    "cde_trial_change_log": "建议在 CDE 临床试验主表行查看；本表为变更日志明细。",
    "cde_trial_statistic": "建议在 CDE 临床试验主表行查看；本表为试验统计明细。",
}

# 表名 -> (表格列, 筛选条件) 人工设计（无 Vue 或字段过多时）
MANUAL_UI: dict[str, tuple[list[str], list[str]]] = {}

# 各页「关键字」模糊检索覆盖的字段（系统管理模块不在此列，不强制关键字）
KEYWORD_FIELDS: dict[str, str] = {
    "trials_standard_institution": "机构名称/清洗名/别名/地址",
    "trials_institution_name": "机构名称/清洗名/地址",
    "trials_institution_similarity": "来源机构/目标机构/第三方ID",
    "trials_standard_investigator": "研究者名称/机构名称/别名/地址",
    "trials_investigator_name": "研究者姓名/机构名称/清洗名/地址",
    "trials_standard_ethic_committee": "委员会名称/别名/地址",
    "trials_ethic_committee_approval": "委员会名称/批件号/第三方ID",
    "trials_standard_company": "企业名称/别名/地址",
    "trials_company_name": "企业名称/事件摘要/地址",
    "trials_drug_name": "药品名称/清洗后名称/企业名称",
    "trials_standard_drug": "药品名称/清洗后名称/别名",
    "cde_accept": "受理号/药品名称/企业名称",
    "cde_accept_review": "受理号/药品名称/企业名称",
    "cde_review_new": "受理号/药品名称/企业名称",
    "cde_review_supplement": "受理号/药品名称/企业名称",
    "cde_review_direct": "受理号/药品名称/企业名称",
    "cde_communication": "药品名称/企业名称/会议编号",
    "cde_consultation": "药品名称/企业名称/适应症",
    "cde_breakthrough": "药品名称/企业名称/适应症",
    "cde_priority": "受理号/药品名称/企业名称",
    "cde_problem": "问题标题/问题分类",
    "cde_default": "受理号/药品名称/企业名称",
    "cde_chemical_drug": "药品名称/活性成分/批准文号",
    "cde_material_api": "登记号/品种名称/企业名称",
    "cde_material_certificate": "登记号/辅料名称/企业名称",
    "cde_material_package": "登记号/药包材名称/企业名称",
    "cde_market_drug": "药品名称/批准文号/上市许可持有人",
    "cde_timeline_accept": "受理号/药品名称/节点名称",
    "cde_timeline_company": "企业名称/节点名称",
    "cde_trial": "注册号/药品名称/适应症/申请人名称",
    "cde_trial_sponsor": "注册号/申办方名称",
    "cde_trial_institution": "注册号/机构名称",
    "cde_trial_investigator": "注册号/研究者姓名/机构名称",
    "cde_trial_drug": "注册号/药物名称",
    "cde_trial_ethic": "注册号/伦理委员会名称",
    "cde_trial_change_log": "注册号/变更摘要/变更类型",
    "cde_trial_statistic": "注册号/统计项",
    "ctr_trial_detail": "注册号/公开标题/科学标题/申请方",
    "ctr_trial_institution": "注册号/机构名称",
    "ctr_trial_investigator": "注册号/研究者姓名",
    "ctr_trial_disease": "注册号/目标疾病/疾病编码",
    "ctr_trial_ethic": "注册号/伦理委员会名称",
    "ctr_trial_change": "注册号/变更说明/变更类型",
    "cfdi_institution": "机构名称/备案号/地址",
    "cfdi_investigator": "研究者姓名/机构名称/备案号",
    "cfdi_inspection": "备案号/检查机关/检查结果",
    "cfdi_institution_change": "备案号/变更类型/变更摘要",
    "region_dmfw_mca": "地名/地名编码",
    "region_xzqh_mca": "区划代码/区划名称",
    "region_country_code": "国家编码/国家名称",
    "region_standard_flat": "标准编码/标准名称",
    "user_query_preset": "预设名称/查询条件说明",
}


def _init_manual_ui() -> None:
    """初始化各表 UI 设计（临床试验业务 + 表字段）。"""
    if MANUAL_UI:
        return

    def m(table: str, cols: list[str], filters: list[str]) -> None:
        MANUAL_UI[table] = (cols, filters)

    # —— 机构（与 trials-institution Vue 对齐）——
    m(
        "trials_standard_institution",
        [
            "序号",
            "标准机构名称",
            "清洗名",
            "国家",
            "省份",
            "城市",
            "区县",
            "详细地址",
            "人工维护",
            "更新时间",
            "操作",
        ],
        [
            "关键字（模糊，机构名称/清洗名/别名/地址）",
            "标准名称（模糊）",
            "清洗名（模糊）",
            "国家",
            "省份",
            "城市",
            "区县",
            "人工维护",
        ],
    )
    m(
        "trials_institution_name",
        [
            "序号",
            "第三方 ID",
            "机构名称",
            "清洗名",
            "省份",
            "城市",
            "来源",
            "分类",
            "人工维护",
            "更新时间",
            "操作",
        ],
        [
            "关键字（模糊，机构名称/清洗名/地址）",
            "机构名称（精确）",
            "机构名称（模糊）",
            "清洗名（精确）",
            "清洗名（模糊）",
            "分类",
            "数据来源",
            "第三方 ID（精确）",
            "国家",
            "省份",
            "城市",
            "区县",
            "人工维护",
        ],
    )
    m(
        "trials_institution_similarity",
        [
            "序号",
            "第三方 ID",
            "来源机构",
            "目标机构",
            "相似度",
            "数据来源",
            "来源省",
            "来源市",
            "目标省",
            "目标市",
            "创建时间",
        ],
        [
            "关键字（模糊，来源机构/目标机构/第三方ID）",
            "主键 ID（精确）",
            "第三方 ID（精确）",
            "来源机构（模糊）",
            "目标机构（模糊）",
            "数据来源（精确）",
            "来源省（精确）",
            "来源市（精确）",
            "来源区县（精确）",
            "目标省（精确）",
            "目标市（精确）",
            "目标区县（精确）",
            "最小相似度（>=）",
        ],
    )

    # —— 研究者 ——
    m(
        "trials_standard_investigator",
        [
            "序号",
            "标准名称",
            "清洗名",
            "机构名称",
            "机构清洗名",
            "别名",
            "省份",
            "城市",
            "人工维护",
            "创建时间",
        ],
        [
            "关键字（模糊，姓名/机构/别名/地址）",
            "标准名称（模糊）",
            "清洗名（模糊）",
            "机构名称（模糊）",
            "国家",
            "省份",
            "城市",
            "人工维护",
        ],
    )
    m(
        "trials_investigator_name",
        [
            "序号",
            "第三方 ID",
            "研究者姓名",
            "清洗名",
            "机构名称",
            "机构清洗名",
            "分类",
            "省份",
            "城市",
            "数据来源",
            "人工维护",
            "更新时间",
        ],
        [
            "关键字（模糊，研究者姓名/机构名称/清洗名/地址）",
            "研究者姓名（精确/模糊）",
            "清洗名（精确/模糊）",
            "机构名称（模糊）",
            "分类",
            "数据来源",
            "第三方 ID（精确）",
            "国家/省/市/区县",
            "人工维护",
        ],
    )

    # —— 伦理 ——
    m(
        "trials_standard_ethic_committee",
        [
            "序号",
            "伦理委员会名称",
            "清洗后名称",
            "省份",
            "城市",
            "区县",
            "地址",
            "人工维护",
            "更新时间",
        ],
        [
            "关键字（模糊，委员会名称/别名/地址）",
            "委员会名称（模糊）",
            "清洗后名称（模糊）",
            "省份",
            "城市",
            "人工维护",
        ],
    )
    m(
        "trials_ethic_committee_approval",
        [
            "序号",
            "伦理委员会名称",
            "批准日期",
            "审查结论",
            "批件号",
            "数据来源",
            "第三方 ID",
            "语言分类",
            "更新时间",
        ],
        [
            "关键字（模糊，委员会名称/批件号/第三方ID）",
            "委员会名称（模糊）",
            "批件号（模糊）",
            "审查结论",
            "批准日期（范围）",
            "数据来源（cde_trial/ctr_trial）",
            "第三方 ID",
        ],
    )

    # —— 企业 / 药品 ——
    m(
        "trials_standard_company",
        [
            "序号",
            "企业名称",
            "清洗后名称",
            "语言分类",
            "国家",
            "省份",
            "城市",
            "统一社会信用代码",
            "许可证编号",
            "许可证状态",
            "NMPA匹配状态",
            "人工维护",
            "更新时间",
        ],
        [
            "关键字（模糊，企业名称/别名/地址）",
            "企业名称（模糊）",
            "清洗后名称（模糊）",
            "国家/省/市",
            "许可证状态",
            "NMPA匹配状态",
            "人工维护",
        ],
    )
    m(
        "trials_company_name",
        [
            "序号",
            "企业名称",
            "清洗后名称",
            "事件日期",
            "事件摘要",
            "数据来源",
            "第三方 ID",
            "省份",
            "城市",
            "人工维护",
        ],
        [
            "关键字（模糊，企业名称/事件摘要/地址）",
            "企业名称（模糊）",
            "事件摘要（模糊）",
            "事件日期（范围）",
            "数据来源（cde/cde_trial/ctr_trial/cfdi）",
            "第三方 ID",
            "省/市",
        ],
    )
    m(
        "trials_drug_name",
        [
            "序号",
            "药品名称",
            "清洗后名称",
            "药品类型",
            "剂型",
            "规格",
            "注册分类",
            "企业名称",
            "事件日期",
            "数据来源",
            "人工维护",
        ],
        [
            "关键字（模糊，药品名称/清洗后名称/企业名称）",
            "药品名称（模糊）",
            "清洗后名称（模糊）",
            "药品类型",
            "企业名称（模糊）",
            "事件日期（范围）",
            "数据来源",
        ],
    )
    m(
        "trials_standard_drug",
        [
            "序号",
            "药品名称",
            "清洗后名称",
            "别名",
            "药品类型",
            "人工维护",
            "更新时间",
        ],
        [
            "关键字（模糊，药品名称/清洗后名称/别名）",
            "药品名称（模糊）",
            "清洗后名称（模糊）",
            "药品类型",
            "人工维护",
        ],
    )

    # —— CDE 公示类（按受理/审评业务）——
    cde_public = [
        ("cde_accept", ["受理号", "药品名称", "药品类型", "申请类型", "注册分类", "企业名称", "承办日期"]),
        ("cde_accept_review", ["受理号", "药品名称", "企业名称", "审评状态", "承办日期"]),
        ("cde_review_new", ["受理号", "药品名称", "企业名称", "公示类型", "公示日期"]),
        ("cde_review_supplement", ["受理号", "药品名称", "企业名称", "补充事项", "公示日期"]),
        ("cde_review_direct", ["受理号", "药品名称", "企业名称", "审批结论", "公示日期"]),
        ("cde_communication", ["会议编号", "药品名称", "企业名称", "会议日期", "会议类型"]),
        ("cde_consultation", ["药品名称", "企业名称", "适应症", "公示日期"]),
        ("cde_breakthrough", ["药品名称", "企业名称", "适应症", "纳入日期"]),
        ("cde_priority", ["受理号", "药品名称", "企业名称", "优先理由", "公示日期"]),
        ("cde_problem", ["问题标题", "问题分类", "发布日期"]),
        ("cde_default", ["受理号", "药品名称", "企业名称", "默示许可日期"]),
        ("cde_chemical_drug", ["药品名称", "活性成分", "剂型", "规格", "上市许可持有人", "批准文号"]),
        ("cde_material_api", ["登记号", "品种名称", "企业名称", "登记状态"]),
        ("cde_material_certificate", ["登记号", "辅料名称", "企业名称", "登记状态"]),
        ("cde_material_package", ["登记号", "药包材名称", "企业名称", "登记状态"]),
        ("cde_market_drug", ["药品名称", "批准文号", "剂型", "规格", "上市许可持有人"]),
        ("cde_timeline_accept", ["受理号", "药品名称", "节点名称", "节点日期"]),
        ("cde_timeline_company", ["企业名称", "节点名称", "节点日期"]),
    ]
    cde_filters_extra: dict[str, list[str]] = {
        "cde_accept": ["受理号（精确）", "药品类型", "申请类型", "承办日期（范围）"],
        "cde_accept_review": ["受理号（精确）", "审评状态", "承办日期（范围）"],
        "cde_review_new": ["受理号（精确）", "公示类型", "公示日期（范围）"],
        "cde_review_supplement": ["受理号（精确）", "补充事项", "公示日期（范围）"],
        "cde_review_direct": ["受理号（精确）", "审批结论", "公示日期（范围）"],
        "cde_communication": ["会议类型", "会议日期（范围）"],
        "cde_consultation": ["公示日期（范围）"],
        "cde_breakthrough": ["纳入日期（范围）"],
        "cde_priority": ["受理号（精确）", "优先理由", "公示日期（范围）"],
        "cde_problem": ["问题分类", "发布日期（范围）"],
        "cde_default": ["受理号（精确）", "默示许可日期（范围）"],
        "cde_chemical_drug": ["剂型", "规格", "上市许可持有人（模糊）"],
        "cde_material_api": ["登记号（精确）", "登记状态"],
        "cde_material_certificate": ["登记号（精确）", "登记状态"],
        "cde_material_package": ["登记号（精确）", "登记状态"],
        "cde_market_drug": ["剂型", "规格"],
        "cde_timeline_accept": ["受理号（精确）", "节点日期（范围）"],
        "cde_timeline_company": ["节点日期（范围）"],
    }
    for table, cols in cde_public:
        kw = KEYWORD_FIELDS[table]
        filt = [f"关键字（模糊，{kw}）", *cde_filters_extra.get(table, [])]
        m(table, ["序号", *cols, "更新时间"], filt)

    # —— CDE 试验登记 ——
    m(
        "cde_trial",
        [
            "序号",
            "注册号",
            "药品名称",
            "申请人名称",
            "适应症",
            "试验阶段",
            "试验状态",
            "首次公开信息日期",
            "创建时间",
        ],
        [
            "关键字（模糊，注册号/药品名称/适应症/申请人名称）",
            "注册号（精确）",
            "注册号模糊",
            "试验阶段",
            "试验状态",
            "是否已解析",
        ],
    )
    cde_trial_filters_extra: dict[str, list[str]] = {
        "cde_trial_sponsor": ["注册号（精确）", "申办方类型"],
        "cde_trial_institution": ["注册号（精确）", "机构角色", "省份", "城市"],
        "cde_trial_investigator": ["注册号（精确）", "职称"],
        "cde_trial_drug": ["注册号（精确）", "药物类型"],
        "cde_trial_ethic": ["注册号（精确）", "审查结论", "批准日期（范围）"],
        "cde_trial_change_log": ["注册号（精确）", "变更类型", "变更日期（范围）"],
        "cde_trial_statistic": ["注册号（精确）", "统计日期（范围）"],
    }
    for sub, cols in [
        ("cde_trial_sponsor", ["注册号", "申办方名称", "申办方类型", "联系人"]),
        ("cde_trial_institution", ["注册号", "机构名称", "机构角色", "省份", "城市"]),
        ("cde_trial_investigator", ["注册号", "研究者姓名", "机构名称", "职称"]),
        ("cde_trial_drug", ["注册号", "药物名称", "药物类型", "用法用量"]),
        ("cde_trial_ethic", ["注册号", "伦理委员会名称", "审查结论", "批准日期"]),
        ("cde_trial_change_log", ["注册号", "变更类型", "变更日期", "变更摘要"]),
        ("cde_trial_statistic", ["注册号", "统计项", "统计值", "统计日期"]),
    ]:
        kw = KEYWORD_FIELDS[sub]
        filt = [f"关键字（模糊，{kw}）", *cde_trial_filters_extra.get(sub, [])]
        m(sub, ["序号", *cols], filt)

    # —— 中国临床 ChiCTR ——
    m(
        "ctr_trial_detail",
        [
            "序号",
            "注册号",
            "公开标题",
            "注册状态",
            "研究类型",
            "研究阶段",
            "主要申办方",
            "注册日期",
            "已下载",
            "有更新",
            "更新时间",
        ],
        [
            "关键字（模糊，注册号/公开标题/科学标题/申请方）",
            "注册号（精确）",
            "注册号模糊",
            "研究类型",
            "已下载",
            "有更新",
        ],
    )
    ctr_filters_extra: dict[str, list[str]] = {
        "ctr_trial_institution": ["注册号（精确）", "机构国家", "机构省份", "机构城市"],
        "ctr_trial_investigator": ["注册号（精确）", "所属机构（模糊）"],
        "ctr_trial_disease": ["注册号（精确）", "疾病编码"],
        "ctr_trial_ethic": ["注册号（精确）", "批准日期（范围）", "审查结论"],
        "ctr_trial_change": ["注册号（精确）", "变更类型", "变更日期（范围）"],
    }
    for sub, cols in [
        ("ctr_trial_institution", ["注册号", "机构名称", "机构国家", "机构省份", "机构城市"]),
        ("ctr_trial_investigator", ["注册号", "研究者姓名", "所属机构"]),
        ("ctr_trial_disease", ["注册号", "目标疾病", "疾病编码"]),
        ("ctr_trial_ethic", ["注册号", "伦理委员会名称", "批准日期", "审查结论"]),
        ("ctr_trial_change", ["注册号", "变更日期", "变更类型", "变更说明"]),
    ]:
        kw = KEYWORD_FIELDS[sub]
        filt = [f"关键字（模糊，{kw}）", *ctr_filters_extra.get(sub, [])]
        m(sub, ["序号", *cols], filt)

    # —— CFDI ——
    m(
        "cfdi_institution",
        [
            "序号",
            "备案号",
            "机构名称",
            "机构级别",
            "备案状态",
            "省份",
            "城市",
            "备案日期",
            "更新时间",
        ],
        [
            "关键字（模糊，机构名称/备案号/地址）",
            "备案状态",
            "省份",
            "城市",
        ],
    )
    m(
        "cfdi_investigator",
        ["序号", "备案号", "研究者姓名", "机构名称", "职称", "备案状态"],
        [
            "关键字（模糊，研究者姓名/机构名称/备案号）",
            "备案状态",
        ],
    )
    m(
        "cfdi_inspection",
        ["序号", "备案号", "检查日期", "检查结果", "处理状态", "检查机关"],
        [
            "关键字（模糊，备案号/检查机关/检查结果）",
            "检查日期（范围）",
            "处理状态",
        ],
    )
    m(
        "cfdi_institution_change",
        ["序号", "备案号", "变更类型", "变更时间", "变更前", "变更后"],
        [
            "关键字（模糊，备案号/变更类型/变更摘要）",
            "变更时间（范围）",
        ],
    )

    # —— 行政区划 ——
    m(
        "region_dmfw_mca",
        ["序号", "地名", "地名编码", "行政级别", "上级区划", "更新时间"],
        ["关键字（模糊，地名/地名编码）", "行政级别"],
    )
    m(
        "region_xzqh_mca",
        ["序号", "区划代码", "区划名称", "级别", "上级代码", "更新时间"],
        ["关键字（模糊，区划代码/区划名称）", "级别"],
    )
    m(
        "region_country_code",
        ["序号", "国家编码", "国家名称", "英文名称", "更新时间"],
        ["关键字（模糊，国家编码/国家名称）"],
    )
    m(
        "region_standard_flat",
        ["序号", "标准编码", "标准名称", "层级", "父级编码", "更新时间"],
        ["关键字（模糊，标准编码/标准名称）", "层级"],
    )

    m(
        "user_query_preset",
        ["序号", "预设名称", "查询类型", "是否默认", "创建时间"],
        ["关键字（模糊，预设名称/查询条件说明）", "查询类型"],
    )

def _infer_keyword_scope(table: str, fields: list[str]) -> str:
    if table in KEYWORD_FIELDS:
        return KEYWORD_FIELDS[table]
    parts: list[str] = []
    for f in fields:
        if f in SKIP_FIELD or f.startswith("是否删除"):
            continue
        short = f.split("（")[0].strip()
        if any(k in short for k in ("名称", "标题", "号", "摘要", "编码", "关键词", "地址", "适应症")):
            if short not in parts:
                parts.append(short)
        if len(parts) >= 5:
            break
    return "/".join(parts) if parts else "主要业务文本字段"


def _keyword_line_has_fields(line: str) -> bool:
    """关键字行是否已写明检索字段（含 / 分隔）。"""
    if "关键字" not in line:
        return True
    m = re.search(r"关键字（[^）]*，([^）]+)）", line)
    if m and "/" in m.group(1):
        return True
    if re.search(r"关键字（模糊，[^/）]+/", line):
        return True
    return False


def ensure_keyword_filters(
    table: str, filters: list[str], fields_text: str | None = None
) -> list[str]:
    """保证筛选列表首项为带字段说明的关键字（系统管理表名不在 KEYWORD_FIELDS 则不处理）。"""
    if table in KEYWORD_FIELDS:
        scope = KEYWORD_FIELDS[table]
    else:
        fields = [ln.strip() for ln in (fields_text or "").splitlines() if ln.strip()]
        scope = _infer_keyword_scope(table, fields) if fields else "主要业务文本字段"

    kw_line = f"关键字（模糊，{scope}）"
    rest: list[str] = []
    replaced = False
    for line in filters:
        s = line.strip()
        if not s:
            continue
        if s.startswith("关键字"):
            if not replaced:
                if _keyword_line_has_fields(s):
                    rest.append(s if "/" in s else kw_line)
                else:
                    rest.append(kw_line)
                replaced = True
            continue
        rest.append(s)
    if not replaced:
        return [kw_line, *rest]
    return rest


def _finalize_manual_ui() -> None:
    """MANUAL_UI 构建完成后统一规范关键字行。"""
    for table, (cols, filters) in list(MANUAL_UI.items()):
        MANUAL_UI[table] = (cols, ensure_keyword_filters(table, filters, None))


def url_to_view_dir(url: str | None) -> Path | None:
    if not url or not str(url).startswith("/"):
        return None
    parts = str(url).strip("/").split("/")
    d = VIEWS.joinpath(*parts)
    return d if (d / "index.vue").exists() else None


def _parse_columns_from_vue(text: str) -> list[str]:
    m = re.search(r"const columns = ref<Columns>\(\[(.*?)\]\s*\)", text, re.DOTALL)
    if not m:
        return []
    block = m.group(1)
    labels: list[str] = []
    if re.search(r"type:\s*['\"]index['\"]", block):
        labels.append("序号")
    for label in re.findall(r"label:\s*['\"]([^'\"]+)['\"]", block):
        if label in SKIP_COLUMN_LABEL:
            continue
        labels.append(label)
    return labels


def _parse_filters_from_search_vue(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    items: list[str] = []
    for m in re.finditer(
        r"label:\s*['\"]([^'\"]+)['\"].*?placeholder:\s*['\"]([^'\"]+)['\"]",
        text,
        re.DOTALL,
    ):
        label, ph = m.group(1), m.group(2)
        if label == "主键 ID" or label == "主键编号":
            items.append(f"{label}（{ph}）")
        elif ph in ("模糊", "精确", ">= 数值", ">=", "全部", "数值", "精确数字"):
            items.append(f"{label}（{ph}）" if ph not in ("全部",) else label)
        else:
            items.append(label)
    return items


def parse_vue_ui(url: str | None) -> tuple[list[str], list[str]] | None:
    view_dir = url_to_view_dir(url)
    if not view_dir:
        return None
    index = view_dir / "index.vue"
    cols = _parse_columns_from_vue(index.read_text(encoding="utf-8"))
    filters: list[str] = []
    for search in sorted(view_dir.glob("**/components/*search*.vue")):
        filters = _parse_filters_from_search_vue(search)
        if filters:
            break
    if not cols and not filters:
        return None
    return cols, filters


def _column_priority(field: str) -> int:
    if any(k in field for k in ("注册号", "受理号", "登记号", "备案号", "批件号")):
        return 5
    if "名称" in field or "标题" in field:
        return 10
    if "清洗" in field:
        return 15
    if any(k in field for k in ("药品", "企业", "申办", "申请", "机构", "研究者", "适应症")):
        return 20
    if any(k in field for k in ("相似度", "结论", "状态", "类型", "阶段", "分类")):
        return 30
    if any(k in field for k in ("国家", "省", "市", "区", "地址")):
        return 40
    if "日期" in field or "时间" in field:
        return 50
    if "人工维护" in field:
        return 55
    if field in ("创建时间", "更新时间"):
        return 80
    if "英文" in field or "列表" in field or "JSON" in field:
        return 90
    return 45


def design_from_fields(fields: list[str]) -> tuple[list[str], list[str]]:
    usable = [f for f in fields if f not in SKIP_FIELD and not f.startswith("是否删除")]
    usable.sort(key=_column_priority)
    cols = ["序号"] + usable[:12]
    if len(usable) > 12:
        if "更新时间" in fields and "更新时间" not in cols:
            cols.append("更新时间")
    filt = []
    for f in usable:
        if _column_priority(f) <= 30 or "名称" in f or "号" in f:
            hint = "模糊" if "名称" in f or "标题" in f or "摘要" in f else "精确"
            filt.append(f"{f}（{hint}）")
        if len(filt) >= 10:
            break
    if not filt and usable:
        filt = [f"{usable[0]}（模糊）"]
    return cols, filt


def resolve_ui(table: str, url: str | None, fields_text: str | None) -> tuple[str, str]:
    if table in MANUAL_UI:
        cols, filters = MANUAL_UI[table]
    else:
        vue = parse_vue_ui(url)
        if vue and vue[0]:
            cols, filters = vue
        else:
            fields = [ln.strip() for ln in (fields_text or "").splitlines() if ln.strip()]
            cols, filters = design_from_fields(fields)
            note = CHILD_TABLE_NOTE.get(table)
            if note:
                cols = [note, *cols[:8]]
    filters = ensure_keyword_filters(
        table,
        filters if isinstance(filters, list) else [],
        fields_text,
    )
    return "\n".join(cols), "\n".join(filters)


def _set_cell(ws, row: int, col: int, text: str) -> None:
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
    if not MANUAL_UI:
        _init_manual_ui()
        _finalize_manual_ui()
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb.active
    filled_filter = 0
    filled_full = 0
    for r in range(2, ws.max_row + 1):
        table = ws.cell(r, TABLE_COL).value
        if not table:
            continue
        key = str(table).strip()
        mod = _row_module(ws, r)
        if mod == "系统管理":
            continue

        url = ws.cell(r, URL_COL).value
        fields_text = ws.cell(r, FIELDS_COL).value
        cur7 = ws.cell(r, COL_TABLE).value
        force = key in FORCE_TABLES

        cols, filters = resolve_ui(
            key, str(url) if url else None, str(fields_text) if fields_text else None
        )
        _set_cell(ws, r, COL_FILTER, filters)
        filled_filter += 1
        if not cur7 or force:
            _set_cell(ws, r, COL_TABLE, cols)
            filled_full += 1

    wb.save(XLSX_PATH)
    print(
        f"已更新筛选条件（含关键字字段说明）{filled_filter} 行，"
        f"同步表格列 {filled_full} 行 -> {XLSX_PATH}"
    )


if __name__ == "__main__":
    main()
