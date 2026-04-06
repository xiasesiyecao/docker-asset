# Docker 镜像资产平台 v1

第一版目标不是自动扫描，而是先把 `Harbor 镜像 -> GitLab 构建来源 -> 内容摘要 -> 维护责任` 这条链路沉淀下来。

## 目录

- `frontend`: Vue 3 + TypeScript + Element Plus 管理台
- `backend`: FastAPI + SQLite API 服务
- `backend/app/database.py`: 轻量化后的 SQLite 初始化脚本

## 已完成的第一版范围

- 镜像资产列表页
- 镜像资产新增 / 编辑页
- 镜像资产详情页
- 后端 CRUD API
- 构建来源与依赖标签的子表设计
- 自动初始化的 SQLite 表结构

## 后端启动

前提:

- Python 3.12+

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

默认接口地址:

- `http://127.0.0.1:8080`
- `http://127.0.0.1:8080/swagger-ui.html`
- SQLite 数据默认落在 `backend/data/docker_asset.db`

## 前端启动

```bash
cd frontend
npm install
npm run dev
```

默认页面地址:

- `http://127.0.0.1:5173`
- 登录页：`http://127.0.0.1:5173/login`
- 默认账号：`admin`
- 默认密码：`admin123456`

## 下一步建议

- 接入公司 SSO 和权限控制
- 增加 Harbor 项目 / GitLab 项目下拉联动
- 支持 Excel 导入历史镜像资产
- 增加变更日志和确认流
- 第二版再做 GitLab 候选文件扫描与 Harbor 对齐同步
