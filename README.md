# 企业知识库 Agent

基于 RAG 的企业知识问答系统。上传文档 → 建立知识库 → AI 问答 → 引用原文 → 多轮追问。

## 快速开始

### 方式一：Docker Compose（推荐）

```bash
# 1. 复制环境变量
cp .env.example .env

# 2. 编辑 .env，填入 LLM_API_KEY

# 3. 启动所有服务
docker compose up --build

# 4. 访问
# 前端: http://localhost:3000
# API: http://localhost:8000/docs
```

### 方式二：本地开发

```bash
# 前置条件：PostgreSQL + pgvector 扩展

# 1. 后端
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env  # 编辑填入配置
uvicorn app.main:app --reload

# 2. 前端
cd frontend
npm install
npm run dev
```

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Next.js 14 + TailwindCSS |
| 后端 | FastAPI + SQLAlchemy |
| 数据库 | PostgreSQL + pgvector |
| 大模型 | MiMo API (OpenAI 兼容) |
| Embedding | BGE-M3 (sentence-transformers) |
| 文档解析 | PyMuPDF + python-docx |

## 功能

- ✅ 用户注册/登录
- ✅ 知识库创建与管理
- ✅ PDF/DOCX 文档上传与解析
- ✅ 文档自动切片与向量化
- ✅ 混合检索（向量 + BM25）
- ✅ AI 问答（RAG + 来源引用）
- ✅ 多轮对话
- ✅ Answer Guard（拒绝幻觉）
