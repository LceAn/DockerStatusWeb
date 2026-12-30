# 更新日志

本文件记录 DockerStatusWeb 的重要变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [未发布] - 2026-12-31

### 修复

- 容器卡片展示实际挂载点。空列表、接口失败和网络中断都有对应提示，请求结束后关闭加载状态。
- 已停止的容器不再请求实时统计。缺少名称、CPU、内存或部分网卡计数时仍显示其余数据，并将累计流量标为 KiB。

## [未发布] - 2026-08-30

### 新增
- 新增 `CHANGELOG.md` 与 `ROADMAP.md`。
- README 增加文档索引。

### 说明
- 本次为文档整理，未改动面板代码。

## 历史概要

- 2026-07-31 `fix: harden Docker API monitoring` — 加固 Docker API 请求（超时控制、API 不可用时返回结构化 503）。
- 2026-07-28 `docs: standardize README structure` — 标准化 README 结构，明确 v0.0.2 为当前维护入口。
- 早期版本保留在 `v0.0.1/` 仅作对照。
