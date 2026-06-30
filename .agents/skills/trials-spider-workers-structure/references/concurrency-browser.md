# 并发与浏览器隔离

## 多线程结构

Worker 内使用 `_run_thread_fetch` 调度，实际处理逻辑放 Worker 静态方法：

```python
def _run_thread_fetch(self, cfg, target_url, task_ranges):
    def _submit(executor, idx, rng):
        start, end = rng
        return executor.submit(
            ConsultationWorker._process_page_range,
            start,
            end + 1,
            idx,
            cfg,
            target_url,
            self.logger,
        )

    return self.run_thread_pool(task_ranges, _submit, cfg.thread_count)
```

页码类任务推荐参数顺序：

```python
@staticmethod
def _process_page_range(
    start_page: int,
    end_page: int,
    thread_id: int,
    cfg,
    target_url: str,
    logger: logging.Logger,
) -> Dict[str, int]:
    ...
```

文件索引类任务可使用 `(start_index, end_index, thread_id, cfg, logger, file_list)`，但同类 Worker 内保持一致。

## 多阶段 Worker

如 `chemical_drug` 这类多阶段 Worker，每个阶段一个 `_run_xxx_fetch` + 对应 `@staticmethod _process_xxx_range`，提交时始终使用 `XxxWorker._method`。

## 浏览器线程隔离

涉及 Playwright / Selenium 的 Worker 必须遵守线程级浏览器隔离：

- 每个线程在 `_process_xxx` 内部独立创建、使用、销毁自己的 browser 实例。
- 禁止跨线程共享 browser 对象。
- 线程内可复用 context 和 page，通过 `page.goto()` 切换 URL。
- browser / context / page 生命周期用 `try/finally` 确保释放。

```python
@staticmethod
def _process_range(start_idx, end_idx, thread_id, cfg, logger):
    with sync_playwright() as playwright:
        browser = create_browser(playwright, cfg)
        try:
            context = create_browser_context(browser, cfg)
            try:
                page = create_browser_page(context)
                try:
                    for row in rows:
                        page.goto(url, wait_until="commit", timeout=5000)
                        # 处理页面内容
                finally:
                    page.close()
            finally:
                context.close()
        finally:
            browser.close()
```

若只需 `<title>` 等早期就绪内容，优先 `wait_until="commit"` + `timeout=5000`；不稳定页面可增加 1 次重试。
