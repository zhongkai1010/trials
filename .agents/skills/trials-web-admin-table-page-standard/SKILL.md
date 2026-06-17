---
name: trials-web-admin-table-page-standard
description: 规范基于 ele-admin-plus 的列表表格页面结构。参考 list/basic 与 system/config：单表页用 ele-card 包表 + ele-alert；左右分栏（ele-split-panel 的 #body）内不再嵌 ele-card、提示按需。筛选 *-search.vue（config-search：inline、无 el-row/el-col）、openModal、ele-pro-table 边框/toolbar/列宽与 tooltip；含多选列时用 rowClickChecked 支持点击行勾选。批量写库放 #toolbar、单行处置放 #action；行操作 ≤3 个时平铺不用「更多」。 适用于 `trials-web-admin/` 目录。
---

# 表格页面开发规范

实现细节综合 **`src/views/list/basic/index.vue`**（交互演示）与 **`src/views/system/config/index.vue`**（业务列表推荐骨架：字面量 `flex-table`、无 script 表格卡片样式变量、筛选与表格区间距；搜索区见 **`components/config-search.vue`**）。

## 页面骨架

### 1. `ele-page` 与高度铺满

- 列表页应让表格区域在纵向**尽量占满可视区域**，避免底部大块空白。
- **推荐写法（与 `system/config` 一致）**：**不要**用 `ref` / `computed` 再包一层布尔；`ele-page` 与表格外层 `ele-card` 均写 **`:flex-table="true"`** 字面量。

```vue
<ele-page :flex-table="true" hide-footer :multi-card="false">
  <config-search @search="handleSearch" />
  <ele-card :flex-table="true" :style="{ marginTop: '16px', minHeight: '380px', marginBottom: '0' }">
    <!-- 提示区 + ele-pro-table -->
  </ele-card>
</ele-page>
```

- **`minHeight` / `marginBottom`** 等与铺满相关的样式，写在**表格** `ele-card` 的模板 **`:style` 对象字面量**里即可；按需微调数值。
- 若需与 `list/basic` 一样「可切换是否铺满」，再引入布尔变量；**默认业务列表页不必**。

### 2. 表格外层 `ele-card`（单表页 vs 分栏页）

**典型「筛选 + 单表格」页**（如 `system/config`）：

- 必须用 **`ele-card`** 包裹 **`ele-pro-table`**（及同卡片内的 **`ele-alert`** 提示区，见下节）。
- **`:flex-table="true"`** 与 `ele-page` 保持一致（均为字面量 `true` 即可）。

**左右（或上下）分栏页**（如 **`ele-split-panel`**，左侧树/目录、右侧表格）：

- **整页**仍可用外层 **`ele-card`**（`padding: 0` 等）包住 **`ele-split-panel`**，以保证分割区与 `ele-page` 的 **`flex-table`** 链一致。
- **`#body` 插槽内不要再套一层 `ele-card` 包裹 `ele-pro-table`**：右侧区域由分割面板承担卡片感与内边距，表格应**直接**写在 `#body` 根下，避免双层卡片与多余嵌套。
- 分栏右侧表格上 **`ele-pro-table` 的规范不变**（`:border`、`:toolbar`、`:sticky`、`:show-overflow-tooltip`、无分页时 `:pagination="false"` 等仍须遵守）。

### 3. 筛选区与表格区的间隔

- `ele-page` 使用 **`:multi-card="false"`** 时，子级卡片之间**不会自动留缝**。
- **典型单表页**：在**表格**外层 **`ele-card`** 上用模板内联 **`:style` 设置 `marginTop`**（业务页推荐 **`16px`**），与上方 `*-search` 卡片分隔；**不要**在 script 里定义 `tableCardOuterStyle` 等变量再绑定。
- **分栏页**：右侧 **`#body` 内无「表格 ele-card」`** 时，不适用本节「搜索与表格两卡片之间留缝」；左侧树与右侧表之间的间距由 **`ele-split-panel`** 与 **`#body` 的 `body-style`** 等控制。

## 提示信息（表格上方）

**单表列表页**（表格包在「表格 `ele-card`」内）：

- **默认**在 **`ele-pro-table` 上方**提供 **`ele-alert`**，与 `list/basic/index.vue` 一致。
- 放置位置：**表格 `ele-card` 内、`ele-pro-table` 之前**。
- 推荐写法：`ele-alert` + `show-icon`，`:closable="false"`；与表格工具栏之间 **`marginBottom: '12px'`** 写在模板 **`:style` 字面量**中。

```vue
<ele-alert show-icon :closable="false" :style="{ marginBottom: '12px' }">
  <template #title>...</template>
</ele-alert>
<ele-pro-table ... />
```

- 无勾选场景可用静态说明或查询摘要等；**无产品要求时仍建议保留简短说明**。

### 含多选（`v-model:selections`）时的提示文案

当 **`ele-pro-table`** 绑定 **`v-model:selections`** 且列表依赖勾选做批量操作（删除、导出选中项等）时，**`ele-alert`** 的 **`#title` 内建议同步展示当前勾选数量**，避免用户只记得去工具栏操作、不清楚当前已选几条：

- **数量展示**：用 **`已选择` + 强调数字（如 `ele-text` `strong` `primary`）+ `条`**，与 **`src/views/list/basic/index.vue`**、**`src/views/system/role/index.vue`** 一致。
- **可选交互**：提供 **`清空`** 链接触发表格 **`clearSelection()`**（经 **`tableRef`**），仅清勾选、不触发重新拉数；重新搜索时父页 **`reload`** 仍会清空勾选则另当别论。
- **行为说明（按需）**：若表格已配置 **`:rowClickChecked="true"`**，可在文案中简短说明「行首复选框或点击数据行可勾选」，与多选习惯一致。

**分栏页 `ele-split-panel` 的 `#body` 内仅表格时**：

- **不强制**使用 **`ele-alert`**（无说明需求可不写），避免与单表页规则混淆。

## 表格外观（边框、表头背景）

在 **`ele-pro-table`** 上（与 `list/basic`、`system/config` 一致）：

1. **边框**：`:border="true"`。
2. **表头背景**：`:toolbar="{ theme: 'default' }"`；极简页可 `plain`。
3. **粘性**：铺满高度时 **`:sticky="false"`**（与当前 `system/config` 一致）；若将来做「非铺满」可再改为 `:sticky="true"`。

```vue
<ele-pro-table
  :border="true"
  :toolbar="{ theme: 'default' }"
  :sticky="false"
  :show-overflow-tooltip="true"
  ...
/>
```

## 筛选条件（搜索区）

1. **凡页面带筛选条件，必须拆成独立组件**，放在 `components/`，文件名 **`*-search.vue`**。
2. **所属面板统一使用 `SearchConditionPanel`**，不要再新建基于 `<ele-card search-form> + <el-form inline>` 的手写搜索表单。
3. **参考实现**：`src/views/trials/institution/components/institution-search.vue`（字段 schema + `@search` 出参转换）。
4. **对外协议**：搜索组件统一 `emit('search', where)` 把查询参数交给父页；可重置后再次 `search`。
5. 父页：`<xxx-search @search="handleSearch" />`（分页页按需 `reload(where, 1)`）。

### `SearchConditionPanel` 使用规范（与 `institution-search.vue` 对齐）

- **组件接入**：在 `*-search.vue` 中直接渲染 `<search-condition-panel />`，并通过 `@search` 向外透传。
- **字段声明**：用 `SearchFieldSchemaItem[]` 维护 `searchFieldSchema`；按业务顺序声明 `key/label/placeholder/type`，需要时补 `component/componentProps/controlWidth/order`。
- **复杂控件**：级联、远程选择、自定义输入统一走 `type: 'custom'` + 自定义组件（如国家/地区选择），不要把复杂逻辑堆在父页模板。
- **参数适配**：若面板输出值与接口字段不一致（如级联数组取末级），在 `handleSearch` 中做一次转换后再 `emit('search', q)`。
- **预设能力**：默认沿用 `SearchConditionPanel` 内置查询预设（加载、设默认、保存），业务侧无需重复实现同类 UI。

### 旧 `config-search` 迁移模板（3~5 步）

1. **新建/改造 `*-search.vue`**：移除 `<ele-card search-form>`、`<el-form inline>`、`el-row/el-col` 结构，替换为单个 `<search-condition-panel />` 根节点。
2. **提取字段 schema**：把原 `where` 字段与表单项映射到 `SearchFieldSchemaItem[]`，包含 `key/label/type/placeholder`，下拉选项迁移到 `options`，复杂控件迁移到 `type: 'custom'`。
3. **统一搜索出口**：将原 `search/reset` 内部逻辑收敛为 `handleSearch(where)`，只保留必要参数转换后 `emit('search', where)`；重置由 `SearchConditionPanel` 内部处理。
4. **父页保持不变**：父页继续 `<xxx-search @search="handleSearch" />`，表格 `reload(where, 1)` 等调用链不改，确保迁移影响面最小。
5. **回归检查**：验证回车搜索、重置、复杂字段映射（如级联末级值）、查询预设（选择/保存/设默认）均可用。

## 弹窗与表单（行操作）

1. **凡带表单、多字段或较大编辑区的弹窗，应拆成当前页目录下的独立组件**，放在 **`components/`** 中，与 **`src/views/system/config/components/config-value-edit.vue`** 一类命名一致（如 `*-edit.vue`、`*-detail.vue`、按业务语义命名）。
2. **列表页 `index.vue` 保持骨架为主**：不在主模板里堆整段 `el-dialog` / 大块表单；弹窗组件内使用 **`ele-modal`**（`form`、`useModal`、`v-bind="modalProps"`），与 **`dict-data-edit.vue` / `user-edit.vue`** 同套路。
3. **父页打开方式**：使用 **`useModal` + `openModal`**，`asyncComponent` 懒加载弹窗组件，`componentProps` 传入行数据、**`onDone`** 回调里刷新列表（如 `reload()`）。避免用 **`ElMessageBox.prompt`** 承载复杂编辑（字段少、仅一行确认仍可用 `ElMessageBox.confirm` 等按需保留）。
4. **弹窗尺寸**：业务表单优先 **`ele-modal` 的 `:width`** 给到足够宽度；表单项字号、**`textarea` 行数 / `autosize`** 等在弹窗组件内单独调，不与列表页混写。

## 表格 `ele-card` 的 `body-style`（可选）

- **不要在 script 中维护 `tableCardBodyStyle`、`tableCardOuterStyle` 等常量/计算属性**再绑定到模板；样式需求用**模板内联** `:style` / `:body-style` 对象字面量表达。
- **表格 `ele-card` 默认可不写 `:body-style`**（与 `system/config` 一致：与筛选区间距靠 `marginTop`，不设 `paddingTop`）。
- 若个别页面必须与 **`user/index`** 一致在表格卡片顶留 **`paddingTop: '8px'`**，可写 **`:body-style="{ paddingTop: '8px' }"`** 字面量，**仍不要**抽成 script 变量。

## `ele-pro-table` 与列配置（`columns`）

### 工具栏与行操作的职责划分

**写库 / 批量类动作放 `#toolbar`，单行动作放 `#action`**，避免同一语义在工具栏与行内重复出现。

| 位置 | 适用动作 | 示例 |
|------|----------|------|
| **`#toolbar`** | 勾选批量、按条件全量、按业务键一次影响多条 | 批量处理、按阈值处理、来源映射（需勾选 1 条作依据） |
| **`#action`** | 仅作用于**当前行**的处置或辅助 | 处理（单条 ID）、查看、搜索、链接 |

- **批量工具栏**依赖 `v-model:selections` 时，须在 **`ele-alert`** 中展示已选条数，并提供清空勾选；按「单条依据 + 多条影响」设计的按钮（如来源映射）应明确校验勾选数量（通常 **恰好 1 条**）。
- **行内「处理」**与**工具栏「批量处理」**语义须区分：前者只提交当前行 ID，后者提交勾选 ID 列表或全量条件，不可混在同一入口。

参考：**`src/views/trials-institution/institution-similarity/index.vue`**（工具栏三条批量动作 + 行内单条处理）。

### 工具栏按钮规范（`#toolbar`）

- **表格工具栏按钮必须带图标**（如新增/复制/合并/导出/批量处理等），避免纯文字按钮识别度不足。
- **使用 `type` 区分主次与风险级别**：主动作优先 `primary`，次动作使用 `default` / `info` / `success`，风险或不可逆动作用 `warning` / `danger`。
- 同一工具栏内按钮语义需一致：图标、文案、颜色三者共同表达动作意图，避免全部使用同色主按钮。
- **多条处置类按钮集中在此**；不要为「少点一次」把批量逻辑塞进行操作列。

### 行操作列规范（`#action`）

- 行操作列统一使用 **`action` 插槽名**，列配置使用 `columnKey: 'action'`、`slot: 'action'`，与 `system/config/index.vue` 一致。
- 行操作统一使用 **`<btn-items divider type="link" :items="...">`** 渲染，不直接在模板堆叠多个 `el-button`。
- 行操作按钮（含下拉项）**都必须带图标**，保持可识别性。
- **只放单行语义**：当前行的处理、查看、外链搜索、登记链接等；**批量 / 全量 / 按来源名清多条**一律不上行操作列。

#### 直出 vs「更多」

- **直出按钮总数 ≤ 3 且无需隐藏次要项时**：**全部平铺展示，不使用 `preset: 'more'`**（如相似度列表：**处理 + 搜索 + 链接**）。
- **直出超过 3 个，或主栏只需 1~2 个高频动作、其余为辅助项时**：主栏保留高频动作，其余归入 **`preset: 'more'`** 的 `dropdownItems`（如原始名称列表：**查看 + 匹配** + **更多**{搜索、重置、链接}）。
- 条件性动作（如无第三方 ID 时不应点链接）：仍可在行内保留按钮，点击时由 handler 提示；**不必**为此单独做「更多」下拉，除非直出总数因此超过 3 个。

#### 列宽

- 操作列宽度与直出按钮数匹配：**3 个直出**通常 `width: 200` 左右；**2 个直出 + 更多**可参考 `220`；仅 **1 个直出 + 更多** 可 `140~180`。

参考：**`institution-similarity/index.vue`**（≤3 平铺）、**`institution-name/index.vue`**（主栏 + 更多）。

### 1. 溢出提示

- **`:show-overflow-tooltip="true"`**；操作列可 `showOverflowTooltip: false`。

### 2. 列宽与顺序

- 时间、状态、序号、操作等 → **固定 `width`**；长文本 → `minWidth` + 表格 tooltip。
- 列顺序：标识 → 说明 → 状态 → 长文本 → 时间 → **操作最后**。

### 3. 仅一列自适应

- **只保留一列**用 `minWidth`、不设 `width`；其余列尽量固定 `width`。

### 4. 多选列与点击行勾选（`rowClickChecked`）

当 **`ele-pro-table`** 配置了 **`type: 'selection'`** 列且使用 **`v-model:selections`**（或其它等价多选绑定）时，须在表格上开启 **`rowClickChecked`**，否则默认点击数据行**不会**切换该行勾选。

- **推荐写法**：模板字面量 **`:rowClickChecked="true"`**（模板里也可用 **`:row-click-checked="true"`**，与 Vue 约定等价）。
- **作用**：点击行（非操作列内链接触发区时依组件实现）可切换当前行是否选中，与点击行首复选框一致；参考 **`src/views/system/role/index.vue`**；演示页见 **`src/views/extension/table/components/demo-base.vue`**（开关演示）、**`src/views/extension/table-select/`** 各示例。
- **注意**：已用 **`rowClickChecked`** 时，**不要**再为「点行勾选」重复绑定 **`@row-click`** 里调用 `toggleRowSelection`，以免双重切换；若业务必须在 **`@row-click`** 中做其它事，应排除多选列/复选框区域或关闭 `rowClickChecked` 后自行实现，**二选一**。

## 自检清单

- [ ] `ele-page`、包住分割区或单表的外层 **`ele-card`** 均为 **`:flex-table="true"`** 字面量（默认业务列表**不用** script 布尔变量）
- [ ] **单表页**：表格 **`ele-card` 未**在 script 中定义 `tableCardBodyStyle` / `tableCardOuterStyle`；与搜索区间距、`minHeight` 等用模板 **`:style`** 字面量
- [ ] **分栏页**：**`#body` 内不**再嵌套一层 **`ele-card`** 包 **`ele-pro-table`**
- [ ] **单表页**：**`ele-alert`** 在表格 **`ele-card` 内、`ele-pro-table` 前**（产品明确不要提示时可省略）；**分栏 `#body` 仅表**时可省略 **`ele-alert`**
- [ ] 表格有 **`v-model:selections`** 且存在批量操作：**`ele-alert`** 中展示 **已选条数**（及按需 **清空** / 点行勾选说明），见上文「含多选时的提示文案」
- [ ] 有独立搜索卡片时，其与下方**表格 `ele-card`** 有 **`marginTop`**（推荐 `16px`）；**默认可不写**表格卡片 `:body-style`
- [ ] `ele-pro-table`：`:border="true"`、`:toolbar` 默认 `default`、`sticky` 与铺满策略一致；**全量无分页**时 **`:pagination="false"`**
- [ ] 有搜索：`components/*-search.vue` 且统一使用 **`SearchConditionPanel`**（参考 `institution-search.vue`）；字段通过 `SearchFieldSchemaItem[]` 配置，查询参数经 `@search` 对外输出
- [ ] 带表单的行操作弹窗：`components/` 独立组件 + `openModal` / `ele-modal`，列表页不堆大段弹窗模板
- [ ] 列宽与 `show-overflow-tooltip` 符合上文
- [ ] 表格带 **多选列**（`type: 'selection'` + `v-model:selections` 等）时，**`ele-pro-table`** 已设 **`:rowClickChecked="true"`**；且未与 **仅用于点行勾选** 的 **`@row-click`** 重复
- [ ] **批量 / 全量 / 多条写库** 在 `#toolbar`；**单行处置与辅助** 在 `#action`，二者不重复同一批量语义
- [ ] 表格 `#toolbar` 按钮均带图标，且通过 `type` 区分主次（主动作 `primary`，次动作 `default/info/success`，风险动作 `warning/danger`）
- [ ] 行操作列使用 `#action` + `btn-items`；**≤3 个且无需折叠时全部直出、不用「更多」**；超过 3 个或主栏仅保留高频项时，其余归入 `more` 下拉；操作项均带图标
