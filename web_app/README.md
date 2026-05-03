# 文献阅读AI助手 - Web应用

基于FastAPI + Streamlit的文献阅读智能平台。

## 功能特性

### 第一幕：单文献精读 📖
- PDF论文上传与解析
- AI自动生成：摘要、创新点、研究方法、局限性
- 交互式问答：针对论文任意提问

### 第二幕：对比阅读 ⚖️
- 多篇论文选择对比
- 自动生成对比表格
- 观点冲突标记

### 第三幕：综述生成 📝
- 基于多篇文献生成结构化综述
- 自动格式化参考文献
- 支持导出PDF/Word/Markdown

### 第四幕：PPT生成 🎯
- 综述一键转学术PPT
- 自动排版与配色
- 演讲者备注生成

## 快速启动

### 1. 安装依赖

```bash
cd web_app
pip install -r requirements.txt
```

### 2. 启动后端服务

```bash
cd backend
python main.py
```

后端服务将在 http://localhost:8000 启动

API文档：http://localhost:8000/docs

### 3. 启动前端界面

在另一个终端：

```bash
cd frontend
streamlit run app.py
```

前端界面将在 http://localhost:8501 启动

## 项目结构

```
web_app/
├── backend/               # FastAPI后端
│   ├── main.py           # 服务入口
│   ├── api/              # API路由
│   │   ├── documents.py  # 文档管理
│   │   └── analysis.py   # 文献分析
│   ├── models/           # 数据模型
│   │   ├── schemas.py    # Pydantic模型
│   │   └── database.py   # SQLAlchemy模型
│   └── services/         # 业务逻辑
│       └── analysis_service.py  # 分析服务
│
├── frontend/             # Streamlit前端
│   ├── app.py           # 主入口
│   └── pages/           # 功能页面
│       ├── 1_📚_文献库.py
│       ├── 2_📖_单文献精读.py
│       ├── 3_⚖️_对比阅读.py
│       ├── 4_📝_综述生成.py
│       └── 5_🎯_PPT生成.py
│
├── data/                # 数据目录
│   ├── uploads/        # 上传的文献
│   └── exports/        # 导出的文件
│
└── database/           # SQLite数据库
    └── app.db
```

## 开发计划

按执行顺序（C→A→B）：

- [x] Day 1-2: 第一阶段 C - 单文献精读（已完成）
- [ ] Day 3: 第二阶段 A - 基础架构完善
- [ ] Day 4: 第三阶段 B - 对比阅读
- [ ] Day 5: 第三阶段 B - 综述生成
- [ ] Day 6: 第三阶段 B - PPT生成
- [ ] Day 7: 整合优化
- [ ] Day 8: 部署测试

## 技术栈

- **后端**: FastAPI + SQLAlchemy + SQLite
- **前端**: Streamlit
- **AI**: LLM API (复用现有core/代码)
- **文档处理**: PyPDF2, python-docx, python-pptx

## API端点

### 文档管理
- `POST /api/documents/upload` - 上传文献
- `GET /api/documents` - 获取文献列表
- `DELETE /api/documents/{id}` - 删除文献

### 单文献精读
- `POST /api/analysis/single/{doc_id}` - 深度分析
- `POST /api/analysis/chat/document/{doc_id}` - 对话问答

### 对比阅读（待实现）
- `POST /api/analysis/compare` - 对比分析

### 综述生成（待实现）
- `POST /api/synthesis/generate` - 生成综述
- `POST /api/export/{content_id}` - 导出文档

### PPT生成（待实现）
- `POST /api/presentations/generate` - 生成PPT
- `GET /api/presentations/{ppt_id}/download` - 下载PPT

## 注意事项

1. 确保 `.env` 文件中配置了LLM API密钥
2. 首次启动会自动创建SQLite数据库
3. 上传的文献保存在 `data/uploads/` 目录
4. 导出的文件保存在 `data/exports/` 目录
