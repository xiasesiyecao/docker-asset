# Docker Image Asset Backend

后端已经切换为更轻的 Python 方案，当前使用 `FastAPI + SQLite`，目标是把部署成本压到最小，同时保持前端接口不变。

## 当前架构

- API 框架：FastAPI
- 数据库：SQLite
- 运行方式：单进程 `uvicorn`
- 数据文件：`data/docker_asset.db`

保留的核心业务模型没有变：

- `image_asset`
- `build_source`
- `build_source_snapshot`
- `image_dependency_tag`
- `asset_change_log`

## 目录结构

```text
app/
  database.py   SQLite 初始化和连接管理
  main.py       FastAPI 入口与接口实现
  schemas.py    请求/响应模型

data/
  docker_asset.db
```

## 环境要求

- Python 3.12+

## 本地启动

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

启动后地址：

- API: `http://127.0.0.1:8080`
- Swagger: `http://127.0.0.1:8080/swagger-ui.html`

首次启动会自动创建 `data/docker_asset.db` 和所需表结构。

## 默认登录

- 用户名：`admin`
- 密码：`admin123456`

如果需要覆盖默认账号，可以在启动前设置环境变量：

- `DOCKER_ASSET_ADMIN_USERNAME`
- `DOCKER_ASSET_ADMIN_PASSWORD`
- `DOCKER_ASSET_AUTH_SECRET`

## Docker 镜像

构建镜像：

```bash
docker build -t docker-asset-backend:latest .
```

运行容器：

```bash
docker run -d --name docker-asset-backend -p 8080:8080 -v "$(pwd)/data:/app/data" docker-asset-backend:latest
```

## 主要接口

- `GET /api/assets`
- `GET /api/assets/{id}`
- `POST /api/assets`
- `PUT /api/assets/{id}`
- `GET /api/assets/metadata/options`

## 当前适用范围

当前后端还不包含：

- GitLab API 同步
- Harbor API 同步
- 用户权限和 SSO
- Excel 导入导出

## 设计取舍

- 保留现有接口结构，前端无需跟着大改
- 去掉 MySQL 和 Java 运行时，部署只需 Python 容器
- 使用 SQLite 文件持久化，适合当前台账型管理场景
