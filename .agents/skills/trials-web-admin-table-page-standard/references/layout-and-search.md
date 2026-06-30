# 页面骨架、提示区与搜索区

## 页面骨架

列表页应让表格区域在纵向尽量占满可视区域，避免底部大块空白。

```vue
<ele-page :flex-table="true" hide-footer :multi-card="false">
  <config-search @search="handleSearch" />
  <ele-card
    :flex-table="true"
    :style="{ marginTop: '16px', minHeight: '380px', marginBottom: '0' }"
  >
    <!-- 提示区 + ele-pro-table -->
  </ele-card>
</ele-page>
```

- 默认业务列表页不要用 `ref` / `computed` 再包一层布尔。
- `minHeight` / `marginBottom` / `marginTop` 等写在表格 `ele-card` 的模板 `:style` 对象字面量中。
- 若需要像 `list/basic` 一样切换是否铺满，再引入布尔变量。

## 单表页 vs 分栏页

典型「筛选 + 单表格」页：

- 用 `ele-card` 包裹 `ele-pro-table` 和同卡片内的 `ele-alert`。
- `ele-card` 与 `ele-page` 均使用 `:flex-table="true"`。

左右分栏页：

- 整页可用外层 `ele-card` 包住 `ele-split-panel`。
- `#body` 插槽内不要再套一层 `ele-card` 包裹 `ele-pro-table`。
- 分栏右侧表格仍遵守 `ele-pro-table` 的 `border`、`toolbar`、`show-overflow-tooltip`、无分页 `pagination=false` 等规则。

## 提示区

单表列表页默认在 `ele-pro-table` 上方提供 `ele-alert`：

```vue
<ele-alert show-icon :closable="false" :style="{ marginBottom: '12px' }">
  <template #title>...</template>
</ele-alert>
<ele-pro-table ... />
```

- 放在表格 `ele-card` 内、`ele-pro-table` 前。
- 无勾选场景可写静态说明或查询摘要。
- 分栏页 `ele-split-panel` 的 `#body` 内仅表格时，不强制使用 `ele-alert`。

### 多选提示文案

当表格绑定 `v-model:selections` 且依赖勾选做批量操作时，`ele-alert` 的 `#title` 建议展示当前勾选数量：

- 使用「已选择 + 强调数字 + 条」。
- 可提供「清空」链接调用表格 `clearSelection()`。
- 若已配置 `rowClickChecked`，可说明点击数据行可勾选。

## 搜索区

有筛选条件的页面必须拆独立组件：

- 文件名：`components/*-search.vue`。
- 根组件：`SearchConditionPanel`，不要继续写 `<ele-card search-form> + <el-form inline>`。
- 对外协议：`emit('search', where)`。
- 父页：`<xxx-search @search="handleSearch" />`，分页页按需 `reload(where, 1)`。

### 关键字首位

当列表接口有 `keyword` 参数时，搜索面板第一个字段必须是关键字输入框：

```ts
const searchFieldSchema: SearchFieldSchemaItem[] = [
  {
    key: 'keyword',
    label: '关键字',
    type: 'input',
    placeholder: '请输入关键字',
    order: 1
  }
];
```

若接口无 `keyword`，或业务明确要求用 ID/编码等作为默认筛选，则不强行添加关键字。

### SearchConditionPanel

- 用 `SearchFieldSchemaItem[]` 维护字段 schema。
- 复杂控件走 `type: 'custom'` + 自定义组件。
- 面板输出值与接口字段不一致时，在搜索组件 `handleSearch` 中做一次转换后再 emit。
- 查询预设能力沿用 `SearchConditionPanel` 内置能力，业务侧不重复实现。

### 旧 config-search 迁移步骤

1. 移除 `<ele-card search-form>`、`<el-form inline>`、`el-row/el-col` 结构。
2. 替换为单个 `<search-condition-panel />` 根节点。
3. 把原表单项映射到 `SearchFieldSchemaItem[]`。
4. 收敛为 `handleSearch(where)`，只保留必要参数转换后 `emit('search', where)`。
5. 父页保持 `<xxx-search @search="handleSearch" />`，验证回车搜索、重置、复杂字段映射和查询预设。
