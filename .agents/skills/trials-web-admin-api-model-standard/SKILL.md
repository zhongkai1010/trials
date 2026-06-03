---
name: trials-web-admin-api-model-standard
description: 规范 src/api 下接口与模型定义：模型字段注释、接口函数注释、统一响应判定返回逻辑。 适用于 `trials-web-admin/` 目录。
---

# API 与模型定义规范

适用范围：`src/api/**` 下的 `index.ts` 与 `model/index.ts`。

## 目标

- 保证接口层与模型层定义风格统一、可读、可维护。
- 降低生成或手写 API 代码时的风格漂移与漏注释问题。

## 模型规范（`model/index.ts`）

1. **每个模型字段都必须在上方添加单行注释**。
2. 注释建议描述字段含义、取值范围、单位、是否可空等关键信息。
3. 注释写法统一为 `// ...`，不要省略。
4. **分页查询参数模型（如 `*ListQuery`）必须复用公共分页参数**：从 `@/api` 引入 `PageParam`，并使用 `interface XxxListQuery extends PageParam`，不要在各业务模型重复声明 `page/limit/sort/order`。

示例：

```ts
export interface DemoModel {
  // 主键 ID
  id: number;
  // 状态：0 禁用，1 启用
  status: number;
  // 更新时间
  updatedAt?: string | null;
}
```

分页查询参数示例：

```ts
import type { PageParam } from '@/api';

export interface DemoListQuery extends PageParam {
  // 关键字搜索
  keyword?: string | null;
}
```

## 接口函数规范（`index.ts`）

1. **每个导出的接口函数定义都必须有多行注释**（JSDoc 风格）。
2. 注释需至少包含：
   - 功能说明
   - 请求参数类型说明（可引用 model 类型）
   - 对应后端接口路径与方法
3. 函数命名建议以业务语义开头（如 `page` / `list` / `create` / `update` / `delete` / `batch...`）。

示例：

```ts
/**
 * 示例分页查询
 *
 * 请求参数：见 {@link DemoListQuery}
 *
 * 对应接口：`GET /api/admin/demo/list`
 */
export async function pageDemos(params?: DemoListQuery) {
  // ...
}
```

## 响应判定与返回规范

`index.ts` 中所有接口函数都要在内部使用统一判定逻辑（与项目现有风格一致）：

```ts
if (res.data.code === 0 && res.data.data) {
  return res.data.data;
}
return Promise.reject(new Error(res.data.message ?? '请求失败'));
```

要求：

1. 成功分支只在 `code === 0` 且 `data` 存在时返回 `data`。
2. 失败分支统一 `Promise.reject(new Error(...))`。
3. 错误消息优先使用后端 `message`，无值时回退 `'请求失败'`。

## 自检清单

- [ ] `model/index.ts` 中每个字段上方均有单行注释
- [ ] 分页查询参数模型统一 `extends PageParam`，且不重复声明 `page/limit/sort/order`
- [ ] `index.ts` 中每个导出接口函数均有多行注释
- [ ] 每个接口函数内部都使用统一的 `code/data` 判定与 reject 逻辑
- [ ] 注释与函数命名能准确表达业务语义，无占位描述
