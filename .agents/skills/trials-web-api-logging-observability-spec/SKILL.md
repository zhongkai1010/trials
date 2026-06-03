---
name: trials-web-api-logging-observability-spec
description: 日志少而准：[API]/[Service]/[Error] 前缀；except 用 logger.exception；主流程结束 logger.success；禁敏感与循环刷 info。 适用于 `trials-web-api/` 目录。
---

# 日志规范（精简）

## 必须

1. **关键节点**才打日志；禁止循环内高频 `info`、无语义逐步日志。  
2. 前缀：**`[API]`**（路由）、**`[Service]`**（服务）、**`[Error]`**（异常上下文）。  
3. `except`：**`logger.exception(...)`**，禁止用 `error` 顶替堆栈。  
4. 主流程返回前：**`logger.success(...)`**（可带耗时/条数）。  
5. 禁止打印密钥、Token、完整证件号等。

## 分层建议

| 层级   | 常用等级      | 内容 |
|--------|---------------|------|
| API    | info / success | 请求意图、主要分支、结束摘要 |
| Service| debug / info  | 批处理开始、外部调用前后、状态变更 |
| 异常   | exception     | `[Error]` + 业务标识 |

## 最小模板

```python
start = time.perf_counter()
logger.info("[API] action={action} user_id={user_id}")
try:
    ...
except Exception:
    logger.exception("[Error] action={action} failed")
    raise
finally:
    logger.success("[API] done elapsed_ms={ms}", ms=int((time.perf_counter()-start)*1000))
```

## 自检

- [ ] API 带 `[API]`；Service 带 `[Service]`  
- [ ] 所有 except 使用 `logger.exception`  
- [ ] 结束前 `logger.success`  
- [ ] 无敏感、无日志洪泛  
