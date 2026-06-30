# script setup 分区与 template 注释

## script setup 分区

列表页 `index.vue` 的 `<script setup>` 必须使用 `// #region` / `// #endregion` 按职责分区。

推荐顺序：

1. 类型定义
2. 组合式 API 与外部依赖
3. 响应式变量
4. 列配置
5. 弹窗控制变量
6. 数据源与加载
7. 弹窗打开/关闭
8. 行操作
9. 批量操作
10. 辅助函数

```ts
// #region 类型定义
type InstitutionRow = TrialInstitutionRead;
// #endregion

// #region 组合式 API 与外部依赖
import { ref } from 'vue';
// #endregion

// #region 响应式变量
const tableRef = ref<InstanceType<typeof EleProTable> | null>(null);
const selections = ref<InstitutionRow[]>([]);
// #endregion
```

## 分区原则

| 区域 | 包含内容 |
| --- | --- |
| 类型定义 | 本页使用的 type / interface |
| 组合式 API 与外部依赖 | Vue、Element Plus、ele-admin-plus、图标、组件、API |
| 响应式变量 | 表格、勾选、搜索、加载状态 |
| 列配置 | `columns` 数组 |
| 弹窗控制变量 | visible、当前行等 |
| 数据源与加载 | datasource、reload、resetFiltersAndReload |
| 弹窗打开/关闭 | openXxxDialog、closeXxx |
| 行操作 | 当前行处理、查看、链接、getActionItems |
| 批量操作 | 合并、匹配、删除、复制、清空勾选 |
| 辅助函数 | 纯函数、格式化、解析 |

- 区域标题用中文，简洁描述本区内容。
- 弹窗回调函数放在对应弹窗控制区域或批量操作区域。
- 新增页面按此顺序组织，不随意合并区域。

## template 区块注释

`<template>` 使用 HTML 注释标注功能区，按区块而非逐行标注。

```vue
<template>
  <ele-page :flex-table="true" hide-footer :multi-card="false">
    <!-- 搜索区 -->
    <institution-search @search="(where) => reload(where, 1)" />

    <!-- 表格 -->
    <ele-card :flex-table="true" :style="{ marginTop: '16px' }">
      <!-- 提示区 -->
      <ele-alert show-icon :closable="false" />

      <!-- 表格主体 -->
      <ele-pro-table>
        <!-- 工具栏 -->
        <template #toolbar>...</template>
        <template #action="{ row }">...</template>
      </ele-pro-table>
    </ele-card>

    <!-- 弹窗 -->
    <institution-edit-dialog />
  </ele-page>
</template>
```

常用注释：`<!-- 搜索区 -->`、`<!-- 表格 -->`、`<!-- 提示区 -->`、`<!-- 工具栏 -->`、`<!-- 弹窗 -->`。
