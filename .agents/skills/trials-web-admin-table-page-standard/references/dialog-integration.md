# 列表页弹窗接入

列表页只保留弹窗接入骨架，写操作弹窗的内部职责、loading、成功失败提示、关闭协议等细则见 [trials-web-admin-dialog-component-standard](../../trials-web-admin-dialog-component-standard/SKILL.md)。

## 列表页职责

- 传入 `row` / `id` / 初始值。
- 使用 `useModal + openModal` 打开复杂弹窗。
- 监听成功事件或 `onDone` 回调后刷新列表、清空勾选、重置筛选。
- 不在父页处理弹窗内部的保存/删除接口调用。

## 组件拆分

凡带表单、多字段或较大编辑区的弹窗，应拆成当前页目录下的独立组件：

```text
src/views/<module>/<page>/
├── index.vue
└── components/
    ├── xxx-search.vue
    ├── xxx-edit.vue
    └── xxx-detail.vue
```

`index.vue` 不堆整段 `el-dialog` / 大块表单模板；弹窗组件内部使用 `ele-modal`。

## 打开方式

```ts
const openEditDialog = (row: Row) => {
  openModal({
    title: '编辑',
    asyncComponent: () => import('./components/xxx-edit.vue'),
    componentProps: {
      row,
      onDone: () => reload()
    }
  });
};
```

字段少且仅确认的动作可保留 `ElMessageBox.confirm`；复杂编辑不要用 `ElMessageBox.prompt` 承载。
