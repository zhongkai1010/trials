# 表格、列宽与操作

## ele-pro-table 基础配置

```vue
<ele-pro-table
  :border="true"
  :toolbar="{ theme: 'default' }"
  :sticky="false"
  :show-overflow-tooltip="true"
  :loading-props="{
    text: '正在玩命加载中~',
    background: 'rgba(255, 255, 255, 0.6)',
    type: 'circle'
  }"
  ...
/>
```

- 边框：`:border="true"`。
- 表头背景：`:toolbar="{ theme: 'default' }"`；极简页可 `plain`。
- 铺满高度时 `:sticky="false"`；非铺满场景可按需 `true`。
- 全量无分页时写 `:pagination="false"`。
- 加载遮罩：统一配置 `:loading-props"`，新开发或调整表格时顺手加上。

## 工具栏与行操作职责

| 位置 | 适用动作 | 示例 |
| --- | --- | --- |
| `#toolbar` | 勾选批量、按条件全量、按业务键一次影响多条 | 批量处理、导出、来源映射 |
| `#action` | 仅作用于当前行的处置或辅助 | 处理、查看、搜索、链接 |

- 批量工具栏依赖 `v-model:selections` 时，`ele-alert` 中展示已选条数并按需提供清空。
- 行内「处理」和工具栏「批量处理」语义必须区分，不重复同一批量语义。
- 多条处置类按钮集中在 `#toolbar`。

## 工具栏按钮

- 工具栏按钮必须带图标。
- 主动作优先 `primary`；次动作使用 `default` / `info` / `success`；风险动作使用 `warning` / `danger`。
- 图标、文案、颜色共同表达动作意图，避免全部使用同色主按钮。

## 行操作列

列配置：

```ts
{
  columnKey: 'action',
  label: '操作',
  width: 220,
  align: 'left',
  slot: 'action',
  fixed: 'right'
}
```

- 插槽名统一 `action`。
- 使用 `<btn-items divider type="link" :items="...">`，不在模板堆多个 `el-button`。
- 行操作按钮和下拉项都带图标。
- 操作列必须 `fixed: 'right'`。
- 操作列内容必须左对齐，优先配置 `align: 'left'`；不要居中对齐，避免不同行按钮数量不一致时按钮起始位置错位。
- 打开详情弹框的行操作按钮统一叫「查看」，不叫「详情」。

### 直出 vs 更多

- 直出按钮总数 `<= 3` 且无需隐藏次要项时，全部平铺，不使用 `preset: 'more'`。
- 超过 3 个，或主栏只保留 1-2 个高频动作时，其余归入 `more`。
- 条件性动作可保留按钮并由 handler 提示，不必因此单独折叠。

操作列宽度：

- 3 个直出：约 `width: 200`。
- 2 个直出 + 更多：约 `width: 220`。
- 1 个直出 + 更多：约 `140~180`。

## 列顺序与宽度

列顺序：序号/多选 -> 标识/名称 -> 说明 -> 状态 -> 长文本 -> 时间 -> 操作。

| 列类型 | 推荐宽度 | 配置方式 |
| --- | --- | --- |
| 序号 | `width: 50` | 固定 |
| 多选 | `width: 50` | 固定 |
| 名称（主列） | `minWidth: 180~200` | 自适应 |
| 清洗名/简称 | `minWidth: 160` | 自适应 |
| 国家 | `width: 90` | 固定 |
| 省份 | `width: 90` | 固定 |
| 城市 | `width: 90` | 固定 |
| 区/县 | `width: 90` | 固定 |
| 日期 | `width: 120` | 固定 |
| 时间（含时分秒） | `width: 170` | 固定 |
| 状态 | `width: 100` | 固定 |
| 数据来源 | `width: 100` | 固定 |
| 长文本/备注 | `minWidth: 200` | 自适应 |

补充：

- 序号列覆写 `columnKey: 'index'`。
- 多选列跨页保留时设置 `reserveSelection: true`。
- 名称主列优先 slot 渲染为 `el-link`。
- 状态列统一 `el-tag` + `slot`，`size="small"`。
- 日期/时间列统一 `align: 'center'`。
- 只保留一列使用 `minWidth` 不设 `width`，其余列尽量固定。

## rowClickChecked

当表格配置 selection 列且使用 `v-model:selections` 时，启用：

```vue
<ele-pro-table :rowClickChecked="true" />
```

已使用 `rowClickChecked` 时，不要再为点行勾选重复绑定 `@row-click` 调用 `toggleRowSelection`，避免双重切换。若业务必须用 `@row-click` 做其它事，应排除复选框/操作列区域或关闭 `rowClickChecked` 后自行实现。
