# DockerStatusWeb

一个基于 Flask 的轻量 Docker 状态面板，展示本机资源和 Docker 容器的 CPU、内存、网络及挂载信息。

当前维护入口是 `v0.0.2/`；`v0.0.1/` 仅保留早期实现用于对照。

## 环境要求

- Python 3.8+
- 可访问的 Docker Engine HTTP API

Docker 的 `2375` 明文 TCP 接口没有传输加密或身份验证，不应直接暴露到公网。优先在受控网络或经过认证的代理后使用。

## 快速开始

```bash
git clone https://github.com/LceAn/DockerStatusWeb.git
cd DockerStatusWeb/v0.0.2
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
DOCKER_API_URL=http://127.0.0.1:2375 python manager.py
```

浏览器访问 `http://127.0.0.1:5000`。

## 配置

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DOCKER_API_URL` | `http://127.0.0.1:2375` | Docker Engine API 地址 |
| `DOCKER_API_TIMEOUT` | `5` | API 请求超时秒数 |
| `FLASK_HOST` | `127.0.0.1` | Web 监听地址 |
| `FLASK_PORT` | `5000` | Web 监听端口 |
| `FLASK_DEBUG` | `false` | 是否启用 Flask 调试模式 |

## API

- `GET /api/localhost`：获取本机资源使用信息
- `GET /api/containers`：获取全部容器状态

Docker API 不可用时，容器接口返回 HTTP `503` 和结构化错误，不会直接产生未处理的 500 响应。

## 开发验证

```bash
cd v0.0.2
python -m compileall -q app manager.py tests
python -m unittest discover -s tests -v
```

测试使用模拟响应，不要求本机启动 Docker。

## 目录

- `v0.0.2/manager.py`：当前启动入口
- `v0.0.2/app/models/`：Docker 和本机状态采集
- `v0.0.2/app/views/`：页面与 API 路由
- `v0.0.2/app/templates/`：页面模板
- `v0.0.2/app/src/`：前端资源
- `v0.0.1/`：历史版本

<!-- repo-readme-standard:v1 -->
## 仓库维护信息

- 项目类型：产品/工具
- 当前状态：维护中
- 可见性：public
- 维护节奏：按月检查 Docker API 兼容性和依赖
- 相关仓库：`v0.0.1` 与 `v0.0.2` 是同一项目的版本目录，不是独立重复仓库
- 许可：当前仓库没有根目录 `LICENSE`，再分发前需先确认许可边界
- 维护边界：归档、删除、历史重写或强制推送需单独确认

---

## 文档

- [CHANGELOG.md](CHANGELOG.md) — 更新日志
- [ROADMAP.md](ROADMAP.md) — 未来更新计划
