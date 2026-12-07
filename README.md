# 基于 LLM 调用与提示工程的 Dockerfile 自动生成与优化系统

> 毕业设计项目。通过大语言模型（DeepSeek）与提示工程，自动解析技术栈、生成 Dockerfile / Docker Compose、提供优化建议，并支持真实 Docker 构建运行验证。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.10 + FastAPI + SQLAlchemy + PyJWT |
| 前端 | Vue 3 + Vite + Element Plus + Pinia + ECharts |
| 数据库 | MySQL 8.0（小皮面板管理） |
| LLM | DeepSeek（兼容 OpenAI 接口，可切换） |
| 容器 | Docker SDK for Python（真实构建/运行） |

## 目录结构

```
xm4/
├── backend/                # 后端
│   ├── app/
│   │   ├── api/            # 路由：auth/projects/parse/generate/execute/history/system
│   │   ├── services/       # 业务：parser/llm/prompt/dockerfile/compose/optimize/docker
│   │   ├── models/         # ORM：user/project/generation/optimization/test_log/operation_log
│   │   ├── schemas/        # Pydantic 请求/响应模型
│   │   ├── core/           # security(JWT) + deps(权限)
│   │   ├── config.py       # 配置
│   │   └── main.py         # FastAPI 入口
│   ├── scripts/init_admin.py
│   ├── requirements.txt
│   └── run.py
├── frontend/               # 前端
│   ├── src/
│   │   ├── api/            # axios 封装 + 各模块接口
│   │   ├── views/          # 登录/仪表盘/项目/详情/快速生成/历史/测试/个人/管理
│   │   ├── components/     # CodeViewer 代码展示
│   │   ├── layout/         # 主布局
│   │   ├── router/  store/
│   │   └── main.js
│   └── vite.config.js      # /api 代理到后端
└── database/init.sql       # 数据库建表脚本
```

## 核心功能

1. **技术栈解析与输入处理**：规则识别（文件名/扩展名）+ LLM 推断，识别语言/框架/包管理器/端口/依赖/外部服务。
2. **LLM 驱动的 Dockerfile 生成**：结构化提示词模板，强制 JSON 输出，融入最佳实践（多阶段构建、非 root、缓存优化、固定版本）。
3. **Docker Compose 自动编排**：主服务 + 附加服务（mysql/redis 等），依赖 healthcheck、网络、卷、端口映射。
4. **配置优化建议**：5 维度评估（layer_cache/size/security/best_practice/runtime），评分 + 修改前后对比 + 优化后完整内容。
5. **实验评估与运行管理**：Docker SDK 真实 build/run，采集日志/退出码/耗时；静态 lint 检查；历史记录与统计。
6. **身份认证与权限**：JWT 登录、角色（admin/user）、敏感操作审计日志。

## 部署步骤

### 1. 数据库（小皮面板）

1. 启动小皮面板中的 MySQL 8.0。
2. 用 phpMyAdmin 或命令行导入 `database/init.sql`，创建 `dockerfile_gen` 库与表。
3. 确认账号密码（默认 root/root，按实际修改）。

### 2. 后端

```bash
cd backend
copy .env.example .env          # 编辑 .env：填入 DB 密码与 DeepSeek API Key
pip install -r requirements.txt
# 初始化管理员（可选）
python scripts/init_admin.py admin admin123
python run.py                   # 默认 http://127.0.0.1:8000
```

`.env` 关键配置：
- `DB_PASSWORD`：MySQL 密码
- `LLM_API_KEY`：DeepSeek API Key（https://platform.deepseek.com 申请）
- `DOCKER_ENABLED`：是否启用真实 Docker 构建
- `PORT`：后端端口（默认 8000）

### 3. 前端

```bash
cd frontend
npm install
npm run dev                     # http://127.0.0.1:5173
```

前端通过 Vite 代理把 `/api` 转发到 `http://127.0.0.1:8000`（见 `vite.config.js`）。若后端端口改动，需同步修改代理 target。

### 4. Docker（实验验证用）

确保本机已安装并运行 Docker Desktop。系统会通过 Docker SDK 真实构建/运行镜像以验证生成结果。

## 接口文档

启动后端后访问 Swagger UI：`http://127.0.0.1:8000/docs`，主要接口：

| 模块 | 方法 | 路径 | 说明 |
| --- | --- | --- | --- |
| 认证 | POST | /api/v1/auth/register | 注册 |
| 认证 | POST | /api/v1/auth/login | 登录 |
| 认证 | GET | /api/v1/auth/me | 当前用户 |
| 项目 | GET/POST | /api/v1/projects | 列表/创建 |
| 项目 | POST | /api/v1/projects/upload | 上传文件创建 |
| 解析 | POST | /api/v1/parse | 技术栈解析 |
| 生成 | POST | /api/v1/generate/dockerfile | 生成 Dockerfile |
| 生成 | POST | /api/v1/generate/compose | 生成 Compose |
| 生成 | POST | /api/v1/generate/optimize | 优化建议 |
| 执行 | POST | /api/v1/execute/lint | 语法检查 |
| 执行 | POST | /api/v1/execute/build | 构建镜像 |
| 执行 | POST | /api/v1/execute/run | 运行容器 |
| 历史 | GET | /api/v1/history/generations | 生成历史 |
| 历史 | GET | /api/v1/history/tests | 测试日志 |
| 历史 | GET | /api/v1/history/stats | 统计 |
| 系统 | GET | /api/v1/system/status | LLM/Docker 状态 |
| 系统 | GET | /api/v1/system/dashboard | 管理员仪表盘 |

## 业务流程

```
创建项目(描述/上传) → 技术栈解析(LLM) → 生成 Dockerfile → 生成 Compose
        → 优化建议(评分+对比) → Docker 构建/运行验证 → 历史记录统计
```

## 测试与评估指标

- **功能正确性**：Dockerfile 可成功 build + run
- **接口响应时间**：latency_ms 字段记录每次 LLM 调用耗时
- **准确率**：技术栈识别准确率、生成成功率（generation_success_rate）
- **构建成功率**：test_success_rate
- **权限控制**：JWT + 角色校验 + 操作日志

## 默认账号

通过 `python scripts/init_admin.py admin admin123` 创建管理员，或注册后用 SQL 升级角色：
```sql
UPDATE users SET role='admin' WHERE username='你的用户名';
```
