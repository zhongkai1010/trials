---
name: trials-web-admin-dialog-component-standard
description: 规范业务弹框组件开发，要求有提交/保存/删除等操作时由弹框组件内部调用接口并管理 loading、成功失败提示与关闭逻辑。用于新建或改造 Vue 弹框组件、评审弹框职责边界、统一父子组件事件协议时。 适用于 `trials-web-admin/` 目录。
---

# Dialog Component Standard

## 适用范围

- 适用于业务弹框组件（如新增、编辑、合并、批量处理、地址变更、别名维护等）。
- 若弹框内存在“会触发后端数据变更”的操作，接口调用必须放在弹框组件内部。

## 核心原则

1. **接口内聚**：弹框内部的提交动作在组件内直接调用 API，不把 API 调用上抛给父页面。
2. **状态内聚**：`loading/saving/submitting` 在弹框内部维护。
3. **父组件轻量化**：父组件只负责 `v-model` 开关、传入初始数据、接收成功事件后刷新列表。
4. **统一反馈**：弹框组件统一处理成功/失败提示（如 `EleMessage`），成功后自行关闭。
5. **组件统一**：业务弹框统一使用 `ele-modal`，不再新建 `el-dialog` 方案。

## 弹框基座规范（必须）

- 必须使用 `ele-modal`，参考 `src/views/extension/modal` 的示例。
- 推荐结构：
  - `<ele-modal form :width="680" title="xxx" v-model="visible">`
  - 主体放表单/表格
  - `#footer` 放操作按钮（取消、保存、关闭等）
- 存量 `el-dialog` 组件改造时，保持原有事件协议与业务逻辑不变，仅替换弹框基座。

## 弹框内表格规范

- 弹框内部的纯展示表格使用 `ele-data-table`，通过 `columns` 配置列，必要时用具名 slot 渲染状态、标签、格式化文本。
- 弹框内部存在操作、筛选、远程分页、工具栏、批量选择等列表能力时使用 `ele-pro-table`。
- 不直接使用 `el-table` 承载业务表格；仅在第三方示例、极小范围非业务布局或项目已有组件无法满足时例外，并在代码注释说明原因。

## 详情展示规范

- 纯详情展示优先使用 `el-descriptions`，不要用零散 `div` 手写左右字段布局。
- 两列详情使用 `:column="2"`；左右两列必须保持相同的 label 宽度和内容宽度。
- 两列详情必须通过 `label-class-name` / `class-name` 或弹框局部样式固定 label 与内容区域宽度，避免不同字段内容长度导致两列错位。
- 内容区域固定宽度后允许换行展示，长文本使用 `white-space: pre-wrap` / `word-break: break-word` 等方式处理，不得撑破弹框。
- 长文本、JSON 摘要、备注、地址等内容较长的字段优先使用 `:span="2"` 独占一行，保证阅读和对齐稳定。
- 详情字段为空时统一展示 `-`，不要留空造成视觉缺口。

## 标准事件协议

- 弹框对父组件只暴露结果事件，不暴露“提交请求”事件：
  - 新增成功：`created`
  - 编辑/保存成功：`updated`
  - 删除成功：`deleted`
  - 批量动作成功：`done`（无法明确归类时）
- 不使用 `emit('submit', payload)` 让父组件调接口。

## 推荐实现模式（Vue 3 `script setup`）

1. `const visible = defineModel<boolean>({ default: false })`
2. `const saving = ref(false)`
3. 点击“确定/保存”时：
   - 参数校验（必填、主键、数量等）
   - `saving.value = true`
   - `await apiCall(...)`
   - 成功提示
   - `visible.value = false`
   - `emit('created' | 'updated' | 'deleted' | 'done')`
   - `finally` 还原 `saving`
4. 弹框打开时用 `watch(visible)` 初始化表单

## 父组件接入规范

- 父组件模板示例：
  - `<xxx-dialog v-model="dialogVisible" @updated="reloadTable" />`
- 父组件职责：
  - 传 `row/id/初始值`
  - 监听成功事件后刷新数据、清空选中、重置筛选等
- 父组件不再传：
  - `:loading="xxxSubmitting"`
  - `@submit="submitXxx"`（由子组件自己调接口）

## 异常与边界

- 允许父组件调用接口的情况（例外）：
  - 纯展示弹框（无写操作）
  - 跨多个业务域的编排事务（明确需要页面级流程控制）
- 即便是例外，也应在代码注释说明原因，避免职责漂移。

## 自检清单

- [ ] 弹框内写操作是否都在组件内直接调 API
- [ ] 组件内部是否维护 `saving/loading`
- [ ] 成功后是否关闭弹框并发出结果事件
- [ ] 父组件是否只做刷新，不再承担提交逻辑
- [ ] 失败提示是否在弹框组件内统一处理
- [ ] 弹框是否使用 `ele-modal` 而不是 `el-dialog`
- [ ] 弹框内纯展示表格是否使用 `ele-data-table`，带操作/筛选的表格是否使用 `ele-pro-table`
- [ ] 详情弹框是否优先使用 `el-descriptions`，两列时是否固定 label 与内容宽度并支持长内容换行
