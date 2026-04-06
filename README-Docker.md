# Docker Packaging

当前项目建议打成两个镜像：

- `docker-asset-frontend`
- `docker-asset-backend`

运行时编排为两个服务：

- `frontend`
- `backend`

不要把前后端打进同一个镜像，否则：

- 前端变更会迫使后端一起重建
- 后端升级会影响前端发布
- 运行方式和故障排查都会更差

## 一键启动

在根目录执行：

```bash
docker compose up --build -d
```

说明：

- `backend` 使用 SQLite，本地文件直接持久化到 `backend/data`
- 默认容器登录账号为 `admin` / `admin123456`
- `backend` 和 `frontend` 都带健康检查
- `frontend` 和 `backend` 都配置了 `restart: unless-stopped`

启动后访问：

- 前端: `http://127.0.0.1`
- 后端: `http://127.0.0.1:8080`
- Swagger: `http://127.0.0.1:8080/swagger-ui.html`

如果需要修改容器内默认登录账号，可直接调整根目录 [docker-compose.yml](/home/ubuntu/Docker_pro/docker-compose.yml) 里的环境变量：

- `DOCKER_ASSET_ADMIN_USERNAME`
- `DOCKER_ASSET_ADMIN_PASSWORD`
- `DOCKER_ASSET_AUTH_SECRET`

## 停止

```bash
docker compose down
```

## 分别构建

前端：

```bash
cd frontend
docker build -t docker-asset-frontend:latest .
```

后端：

```bash
cd backend
docker build -t docker-asset-backend:latest .
```
