---
name: trials-web-admin-table-page-standard
description: 规范基于 ele-admin-plus 的列表表格页面结构。参考 list/basic 与 system/config：单表页用 ele-card 包表 + ele-alert；左右分栏（ele-split-panel 的 #body）内不再嵌 ele-card、提示按需。筛选 *-search.vue（SearchConditionPanel、关键字优先）、openModal、ele-pro-table 边框/toolbar/统一列宽与 tooltip、操作列固定右侧且内容左对齐；含多选列时用 rowClickChecked 支持点击行勾选。批量写库放 #toolbar、单行处置放 #action；行操作 ≤3 个时平铺不用「更多」。 适用于 `trials-web-admin/` 目录。
---

# 表格页面开发规范

本 Skill 规范 `trials-web-admin` 基于 ele-admin-plus 的列表/表格页面。实现优先参考 `trials-web-admin/src/views/list/basic/index.vue` 与 `trials-web-admin/src/views/system/config/index.vue`；当前项目没有合适示例时，可参考 `trials-web-template` 中的 ele-admin 组件与模板写法。

## Quick Start

| 区域 | 规范 |
| --- | --- |
| 页面骨架 | `ele-page :flex-table="true"`；单表页用 `ele-card` 包裹 `ele-pro-table` |
| 分栏页 | `ele-split-panel` 的 `#body` 内不再嵌套表格 `ele-card` |
| 提示区 | 单表页默认在表格上方放 `ele-alert`；多选时展示已选数量 |
| 搜索区 | 有筛选条件时拆 `components/*-search.vue`，统一用 `SearchConditionPanel` |
| 弹窗 | 带表单或写操作的弹窗拆独立组件，细则读 dialog component Skill |
| 表格 | `:border="true"`、`:toolbar="{ theme: 'default' }"`、`:show-overflow-tooltip="true"` |
| 多选 | 有 selection + `v-model:selections` 时启用 `:rowClickChecked="true"` |
| 操作 | 批量写库放 `#toolbar`；单行处置放 `#action`；操作列固定右侧，内容统一左对齐 |
| 模板参考 | ele-admin 组件用法可参考 `trials-web-template`，业务结构仍以 `trials-web-admin` 现有约定为准 |

## 按任务读取 Reference

- 页面骨架、提示区、搜索区、迁移旧搜索组件：读 [layout-and-search.md](references/layout-and-search.md)。
- `<script setup>` 分区和 `<template>` 区块注释：读 [script-template-regions.md](references/script-template-regions.md)。
- `ele-pro-table`、列宽、toolbar、action、rowClickChecked：读 [table-columns-actions.md](references/table-columns-actions.md)。
- 列表页弹窗接入方式：读 [dialog-integration.md](references/dialog-integration.md)，写操作弹窗再读 [trials-web-admin-dialog-component-standard](../trials-web-admin-dialog-component-standard/SKILL.md)。

## 必须遵守

1. 默认业务列表页不要用 script 变量包一层 `flex-table` 布尔；模板写字面量 `:flex-table="true"`。
2. 单表页表格外层 `ele-card` 与搜索区间距用模板 `:style` 对象字面量表达，不维护 `tableCardOuterStyle` 等 script 常量。
3. 有搜索条件时拆 `components/*-search.vue`，搜索组件对外 `emit('search', where)`。
4. 列表页 `index.vue` 保持骨架为主，不堆复杂弹窗表单。
5. `<script setup>` 使用 `// #region` / `// #endregion` 按职责分区。
6. `<template>` 用 `<!-- 搜索区 -->`、`<!-- 表格 -->`、`<!-- 弹窗 -->` 等注释标注功能区。
7. 表格工具栏按钮和行操作按钮都带图标，操作列设置 `fixed: 'right'`，操作列内容统一左对齐，避免不同行按钮数量不一致时起始位置错位。
8. 同性质列宽优先使用统一对照表，不随意新定义宽度。
9. `ele-pro-table` 统一配置 `:loading-props` 加载遮罩样式。
10. 打开详情弹框的行操作按钮统一叫「查看」，不叫「详情」。

## 自检清单

- [ ] `ele-page`、单表页表格 `ele-card` 均为 `:flex-table="true"` 字面量。
- [ ] 单表页表格 `ele-card` 未在 script 中定义样式变量；间距、`minHeight` 用模板 `:style` 字面量。
- [ ] 分栏页 `#body` 内不再嵌套一层 `ele-card` 包 `ele-pro-table`。
- [ ] 单表页 `ele-alert` 在表格 `ele-card` 内、`ele-pro-table` 前；多选批量页展示已选条数。
- [ ] 有搜索：`components/*-search.vue` 且使用 `SearchConditionPanel`。
- [ ] 带表单的行操作弹窗：`components/` 独立组件 + `openModal` / `ele-modal`。
- [ ] `ele-pro-table` 设置 `border`、`toolbar`、`show-overflow-tooltip`、`loading-props`，无分页时设置 `:pagination="false"`。
- [ ] selection + `v-model:selections` 时启用 `:rowClickChecked="true"`，且未重复绑定点行勾选。
- [ ] 批量/全量/多条写库在 `#toolbar`；单行处置与辅助在 `#action`。
- [ ] `#toolbar` 与 `#action` 按钮均带图标，操作列固定右侧且内容左对齐。
- [ ] 行操作 `<= 3` 个且无需折叠时全部直出；超过 3 个或低频项归入 `more`。
- [ ] 打开详情弹框的行操作按钮叫「查看」，不叫「详情」。
- [ ] 同性质列宽与统一列宽对照表一致。
- [ ] 搜索接口有 `keyword` 参数时，筛选面板首位为关键字输入框。
- [ ] `<script setup>` 已按规范分区；`<template>` 已按区块注释。
