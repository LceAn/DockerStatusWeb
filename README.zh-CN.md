# DockerStatusWeb

> 基于 Flask 的轻量面板，展示本机资源与 Docker 容器的使用情况。

[![CI](https://github.com/LceAn/DockerStatusWeb/actions/workflows/test.yml/badge.svg)](https://github.com/LceAn/DockerStatusWeb/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776ab.svg)

[English](README.md) · 简体中文

一个单页 Flask 应用，用来查看单台机器上的运行状况：一张本机资源卡片（CPU、内存、磁盘、网络，由 psutil 采集），以及每个 Docker 容器一张卡片（CPU、内存、网络 IO 与流量，通过 Docker Engine HTTP API 读取）。`v0.0.2/` 是当前维护版本，`v0.0.1/` 是保留作对照的早期原型。

每个容器都返回 `state`。未运行的容器保留挂载信息，缺失的指标显示为零。没有名称时显示短 ID。面板将兼容字段 `network_*_rate` 标为累计收发量，单位为 KiB。卡片展示实际挂载点。Docker 接口不可用时，收起并重新展开即可重试。

## 功能特性

- 通过 psutil 获取本机快照：CPU 使用率与逻辑核心数、内存用量 / 总量（MB 及百分比）、`/` 磁盘用量（GB 及百分比）、网络 IO 与累计流量。
- 为所有容器（包括已停止的容器，`/containers/json?all=true`）各显示一张卡片，包含 CPU 使用率、内存用量 / 上限及百分比、网络计数、累计流量和容器挂载信息。
- 所有设置均来自环境变量：Docker API 地址、请求超时、Flask 监听地址、端口与调试开关。
- 每个 Docker API 请求都带超时并校验 HTTP 状态；Docker API 不可用时，`/api/containers` 返回带结构化 JSON 错误的 HTTP 503，而不是未处理的 500。
- 点击本机资源卡片可展开或收起容器网格，并在展开时重新拉取容器数据；目前没有自动刷新。
- 单元测试使用模拟的 Docker 响应和 Flask 测试客户端，无需启动 Docker 守护进程。

## 快速开始

需要 Python 3.8+ 以及可访问的 Docker Engine HTTP API（默认地址为 `http://127.0.0.1:2375`）。Python 依赖见 `v0.0.2/requirements.txt`：`Flask>=3.0,<4`、`psutil>=5.9,<8`、`requests>=2.31,<3`。

```bash
git clone https://github.com/LceAn/DockerStatusWeb.git
cd DockerStatusWeb/v0.0.2
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
DOCKER_API_URL=http://127.0.0.1:2375 python manager.py
```

浏览器访问 `http://127.0.0.1:5000`。`manager.py` 会导入本地的 `app` 包，因此需要在 `v0.0.2/` 目录内运行。如何让 Docker 守护进程开放 HTTP API 不在本仓库范围内，把 `DOCKER_API_URL` 指向你已有的端点即可。

## 使用

### 版本说明

| 目录 | 状态 | 说明 |
| --- | --- | --- |
| `v0.0.2/` | 当前版本 | 拆分为应用包，支持环境变量配置、请求超时、结构化 503 和单元测试 |
| `v0.0.1/` | 原型 | 单文件 `main.py`，硬编码 `http://localhost:2375`，`debug=True`，没有请求超时和 503 处理，自身也没有 `requirements.txt` |

请使用 `v0.0.2/`；`v0.0.1/` 仅保留作为最初实现的参考。

### 配置

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DOCKER_API_URL` | `http://127.0.0.1:2375` | Docker Engine HTTP API 的基础地址，末尾的 `/` 会被去掉 |
| `DOCKER_API_TIMEOUT` | `5` | 每次 Docker API 请求的超时时间（秒） |
| `FLASK_HOST` | `127.0.0.1` | Web 服务监听地址 |
| `FLASK_PORT` | `5000` | Web 服务监听端口 |
| `FLASK_DEBUG` | `false` | 是否启用 Flask 调试模式；`1`、`true`、`yes`（不区分大小写）表示开启 |

Docker 相关设置在导入 `app.config` 时读取，Flask 相关设置在 `manager.py` 启动时读取，请在启动前导出这些变量。

### 路由

| 方法 | 路径 | 响应 |
| --- | --- | --- |
| `GET` | `/` | 面板页面 |
| `GET` | `/api/localhost` | 本机快照 JSON 对象 |
| `GET` | `/api/containers` | 每个容器一项的 JSON 数组；无法连接 Docker API 时返回 HTTP 503 及 `{"error": "docker_api_unavailable", "message": ...}` |

面板和 JSON 接口都是只读的，没有任何路由用于启动、停止或删除容器。页面标题和文案目前为中文，JSON 字段名为英文。

### 返回字段

本机对象与容器对象共用这些字段：`id`、`name`、`cpu_usage`（百分比）、`cpu_limit`、`memory_usage`（MB）、`memory_limit`（MB）、`memory_usage_percent`、`volume_usage`、`volume_limit`、`volume_usage_percent`、`network_rx_rate`、`network_tx_rate`、`rx_bytes` 与 `tx_bytes`（GB）。容器条目额外包含 `volumes`，即 `/containers/<id>/json` 返回的 `Mounts` 数组。

`v0.0.2` 中有两点需要注意：

- `volume_usage`、`volume_limit` 和 `volume_usage_percent` 是占位值（固定为 0、1、0）；实际挂载列表通过 `volumes` 透传。
- 网络数值由容器的累计字节计数器除以 1024 得到（总量单位为 GB），并非按时间窗口计算的速率。

### 安全提示

- Docker Engine 的 TCP 2375 端口是明文传输且没有身份验证，不要直接暴露到公网；应保持在回环地址、受控网络内，或放在带认证的代理之后。
- 面板本身没有身份认证和访问控制。请让 `FLASK_HOST` 保持默认的 `127.0.0.1`，或将其放在带认证的反向代理之后。

## 项目结构

```
DockerStatusWeb/
├── v0.0.2/                        # 当前版本
│   ├── manager.py                 # 启动入口：按环境变量调用 app.run()
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py            # initapp()：创建 Flask 应用并注册路由
│   │   ├── config.py              # DOCKER_API_URL、DOCKER_API_TIMEOUT
│   │   ├── models/model.py        # get_localhost_info()、get_container_info()
│   │   ├── views/main.py          # 路由
│   │   └── templates/index.html   # 面板页面
│   └── tests/                     # unittest 测试
├── v0.0.1/                        # 早期原型，仅供参考
│   ├── main.py
│   └── templates/index.html
├── CHANGELOG.md
└── ROADMAP.md
```

## 测试

```bash
cd v0.0.2
python -m compileall -q app manager.py tests
python -m unittest discover -s tests -v
```

测试覆盖使用模拟 session 解析容器数据（含超时与状态校验）、缺少 CPU 统计时的回退逻辑，以及 `/api/containers` 的结构化 503 响应。CI 会安装 `v0.0.2/requirements.txt` 并在 Python 3.11 上执行同样的命令。

## 文档

- [CHANGELOG.md](CHANGELOG.md) — 更新日志
- [ROADMAP.md](ROADMAP.md) — 未来更新计划

## 许可证

MIT，详见 [LICENSE](LICENSE)。
