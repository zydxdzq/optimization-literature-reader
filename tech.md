# 文献阅读AI助手 - 技术说明文档

## 一、系统架构

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户层                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Web浏览器   │  │   移动端     │  │   桌面端     │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      前端层 (Presentation)                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Streamlit (Phase 1 - 演示版)                │   │
│  │     - 快速开发 / 实时预览 / 纯Python                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              React + Ant Design (Phase 4 - 生产版)       │   │
│  │     - 响应式 / 组件化 / 更好的用户体验                     │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTP/WebSocket
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      后端层 (FastAPI)                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  Document API │  │  Analysis API │  │    Chat API  │          │
│  │   文献管理     │  │   分析服务     │  │   对话服务    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   LLM Config  │  │   Export API  │  │ Presentation │          │
│  │   模型配置     │  │   导出服务     │  │   PPT生成    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│    数据处理层      │ │     存储层        │ │    外部服务      │
│  ┌──────────────┐ │ │  ┌──────────────┐ │ │  ┌──────────────┐│
│  │DocumentReader│ │ │  │   SQLite     │ │ │  │  LLM API     ││
│  │   文档解析    │ │ │  │  (开发/演示)  │ │ │  │ OpenAI/Claude││
│  └──────────────┘ │ │  └──────────────┘ │ │  └──────────────┘│
│  ┌──────────────┐ │ │  ┌──────────────┐ │ │  ┌──────────────┐│
│  │ DynamicLLM   │ │ │  │  PostgreSQL  │ │ │  │  Web Search  ││
│  │   模型调用    │ │ │  │  (生产环境)   │ │ │  │   网络搜索   ││
│  └──────────────┘ │ │  └──────────────┘ │ │  └──────────────┘│
│  ┌──────────────┐ │ │  ┌──────────────┐ │ └──────────────────┘
│  │AnalysisService│ │ │  │    MinIO     │ │
│  │   分析服务    │ │ │  │   文件存储    │ │
│  └──────────────┘ │ │  └──────────────┘ │
└──────────────────┘ └───────────────────┘
```

### 1.2 核心模块说明

| 模块 | 职责 | 关键技术 |
|------|------|----------|
| DocumentReader | 多格式文档解析 | PyPDF2, python-docx, pandas |
| DynamicLLMClient | 多模型统一调用 | OpenAI兼容API, 配置动态加载 |
| AnalysisService | 文献深度分析 | Prompt Engineering, JSON结构化输出 |
| PromptManager | 提示词模板管理 | JSON配置, 默认/自定义分离 |
| PPTGenerator | 演示文稿生成 | python-pptx, 模板引擎 |

---

## 二、数据库设计

### 2.1 ER图

```
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│   Document   │       │   Analysis   │       │ ChatSession  │
├──────────────┤       ├──────────────┤       ├──────────────┤
│ PK id        │──┐    │ PK id        │       │ PK id        │
│    filename  │  │    │ FK document_id│◄─────│ FK document_id│
│    file_path │  │    │    status    │       │    name      │
│    content   │  │    │    result    │       │    created_at│
│    status    │  │    │    created_at│       └──────────────┘
└──────────────┘  │    └──────────────┘              │
                  │                                  │
                  │                         ┌────────▼─────┐
                  │                         │ ChatMessage  │
                  │                         ├──────────────┤
                  │                         │ PK id        │
                  │                         │ FK session_id│
                  │                         │    role      │
                  │                         │    content   │
                  │                         └──────────────┘
                  │
                  │    ┌──────────────┐
                  │    │   LLMConfig  │
                  │    ├──────────────┤
                  │    │ PK id        │
                  │    │    name      │
                  │    │    provider  │
                  │    │    api_key   │
                  │    │    api_url   │
                  │    │    model     │
                  │    │    is_active │
                  │    └──────────────┘
                  │
                  └────►┌──────────────┐
                        │ LLMConfig    │
                        │ (独立配置表)  │
                        └──────────────┘
```

### 2.2 表结构

#### Document (文献表)
```sql
CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size INTEGER NOT NULL,
    content_text TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### Analysis (分析结果表)
```sql
CREATE TABLE analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    paper_type VARCHAR(20),
    status VARCHAR(20) DEFAULT 'processing',
    analysis_result JSON,
    error_message TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);
```

#### LLMConfig (模型配置表)
```sql
CREATE TABLE llm_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    api_key TEXT NOT NULL,
    api_url VARCHAR(500) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    temperature FLOAT DEFAULT 0.3,
    max_tokens INTEGER DEFAULT 4096,
    timeout INTEGER DEFAULT 60,
    is_active BOOLEAN DEFAULT FALSE,
    is_default BOOLEAN DEFAULT FALSE,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 三、API接口文档

### 3.1 文档管理 API

```http
# 上传文献
POST /api/documents/upload
Content-Type: multipart/form-data
Body: file=@example.pdf

# 获取文献列表
GET /api/documents?page=1&limit=20

# 获取文献详情
GET /api/documents/{document_id}

# 删除文献
DELETE /api/documents/{document_id}

# 获取文献预览
GET /api/documents/{document_id}/preview?max_length=3000
```

### 3.2 分析服务 API

```http
# 单文献深度分析
POST /api/analysis/single/{document_id}
Content-Type: application/json
Body: {
    "analysis_types": ["summary", "methodology", "contributions", "limitations"],
    "language": "zh"
}

# 获取分析结果
GET /api/analysis/single/{analysis_id}

# 获取最新分析
GET /api/analysis/document/{document_id}/latest

# 对话问答
POST /api/analysis/chat/document/{document_id}
Content-Type: application/json
Body: {
    "question": "这篇论文的创新点是什么？",
    "strictness": 0.8
}
```

### 3.3 模型配置 API

```http
# 获取提供商模板
GET /api/llm-configs/providers

# 获取所有配置
GET /api/llm-configs

# 获取激活的配置
GET /api/llm-configs/active

# 创建配置
POST /api/llm-configs
Content-Type: application/json
Body: {
    "name": "OpenAI-GPT4",
    "provider": "openai",
    "api_key": "sk-...",
    "api_url": "https://api.openai.com/v1/chat/completions",
    "model_name": "gpt-4",
    "is_active": true
}

# 测试配置
POST /api/llm-configs/{config_id}/test

# 激活配置
POST /api/llm-configs/{config_id}/activate
```

### 3.4 提示词管理 API

```http
# 获取所有提示词模块
GET /api/prompts/modules

# 获取单个模块详情
GET /api/prompts/modules/{module_key}?compare=true

# 按分类获取模块
GET /api/prompts/categories/{category_name}

# 保存自定义提示词
PUT /api/prompts/modules/{module_key}
Content-Type: application/json
Body: {
    "template": "新的JSON模板",
    "name": "可选新名称",
    "description": "可选新描述"
}

# 重置为默认
DELETE /api/prompts/modules/{module_key}

# 获取统计摘要
GET /api/prompts/summary
```

---

## 四、核心技术实现

### 4.1 文档解析

```python
class DocumentReader:
    """多格式文档读取器"""
    
    SUPPORTED_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md', '.xlsx', '.pptx']
    
    def read_document(self, file_path: str) -> Dict[str, Any]:
        ext = Path(file_path).suffix.lower()
        
        readers = {
            '.pdf': self.read_pdf,
            '.docx': self.read_docx,
            '.txt': self.read_txt,
            '.md': self.read_txt,
            '.xlsx': self.read_excel,
            '.pptx': self.read_pptx
        }
        
        reader = readers.get(ext)
        if not reader:
            return {"error": f"不支持的文件类型: {ext}"}
        
        return reader(file_path)
```

### 4.2 动态LLM客户端

```python
class DynamicLLMClient:
    """支持多模型切换的LLM客户端"""
    
    def __init__(self, db: Session):
        self.db = db
        self.config = self._load_active_config()
    
    def _load_active_config(self) -> Optional[LLMConfig]:
        """从数据库加载激活的配置"""
        return self.db.query(LLMConfig).filter(
            LLMConfig.is_active == True
        ).first()
    
    def chat_completion(self, messages: List[Dict], **kwargs) -> Dict:
        """根据配置调用对应的LLM API"""
        if self.config.provider == "claude":
            return self._call_claude(messages, **kwargs)
        else:
            return self._call_openai_compatible(messages, **kwargs)
```

### 4.3 Prompt模板设计

```python
RESEARCH_PAPER_PROMPT = """你是一位资深研究员。请对以下论文进行深度解析。

## 文献内容
{document_content}

## 任务要求

请按以下JSON格式输出：
{{
  "basic_info": {{
    "paper_type": "research",
    "citation_format": "引用格式",
    "title": "论文标题"
  }},
  "abstract_translation": "中文翻译的完整摘要",
  "innovations": ["创新点1", "创新点2"],
  "core_summary": "一句话核心总结",
  "problem_definition": {{
    "problem_type": "问题类型",
    "constraints": ["约束1"],
    "objectives": ["目标1"]
  }},
  "methodology": {{
    "algorithm_name": "算法名称",
    "category": "算法类别",
    "core_innovation": "核心创新"
  }},
  "experiments": {{
    "benchmarks": "基准算例",
    "comparison_methods": ["对比方法"],
    "conclusions": "实验结论"
  }},
  "critical_evaluation": {{
    "theoretical_contribution": "理论贡献",
    "limitations": ["局限1"]
  }}
}}

## 重要规则
1. 所有信息必须从原文提取，不得编造
2. 术语首次出现提供英文全称和中文翻译
3. 若信息缺失，填写"未提及"
4. 保持客观，批判性评价基于原文证据"""
```

---

## 五、部署指南

### 5.1 开发环境

```bash
# 1. 克隆项目
cd literature-reading-ai

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或: venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r web_app/requirements.txt

# 4. 启动服务
# 终端1 - 后端
cd web_app/backend
python main.py

# 终端2 - 前端
cd web_app/frontend
streamlit run app.py

# 或使用一键启动脚本
cd web_app
python auto_start_and_test.py
```

### 5.2 Docker部署

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY web_app/requirements.txt .
RUN pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

EXPOSE 8000 8501

CMD ["python", "web_app/auto_start_and_test.py"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
      - "8501:8501"
    volumes:
      - ./data:/app/data
      - ./database:/app/database
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
      - LLM_API_URL=${LLM_API_URL}
```

---

## 六、性能优化

### 6.1 当前优化点
- 文档内容截断（限制8000字符，减少API调用成本）
- 对话历史限制（保留最近6条，控制上下文长度）
- SQLite单文件数据库（零配置，适合演示）

### 6.2 未来优化方向
- 实现文档分块和向量化检索（ChromaDB/Milvus）
- 添加Redis缓存层（缓存分析结果）
- 异步任务队列（Celery + Redis，处理耗时分析）
- 数据库迁移到PostgreSQL（支持高并发）

---

## 七、错误处理

### 7.1 常见错误码

| 错误码 | 说明 | 解决方案 |
|--------|------|----------|
| 400 | 请求参数错误 | 检查请求体格式 |
| 401 | 未授权 | 检查API密钥 |
| 404 | 资源不存在 | 检查ID是否正确 |
| 500 | 服务器错误 | 查看后端日志 |
| 502 | 模型调用失败 | 检查LLM配置和网络 |

### 7.2 调试技巧

```python
# 开启详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 查看完整API请求/响应
# 在DynamicLLMClient.chat_completion中添加:
print(f"Request: {json.dumps(payload, indent=2)}")
print(f"Response: {json.dumps(response, indent=2)}")
```

---

## 八、扩展开发

### 8.1 添加新的LLM提供商

1. 在 `LLMConfigManager.PROVIDER_TEMPLATES` 中添加模板
2. 在 `DynamicLLMClient` 中添加对应的调用方法
3. 更新前端配置页面

### 8.2 添加新的分析维度 (新方式)

1. 在 `prompts/default_prompts.json` 中添加新模块
2. 定义 `key`, `name`, `category`, `description`, `template`
3. 更新 `default_research_modules` 或 `default_review_modules`
4. 前端会自动显示新模块

---

## 九、提示词管理系统

### 9.1 架构设计

```
prompts/
├── default_prompts.json     # 默认模板 (只读)
├── custom_prompts.json      # 用户自定义 (可修改)
└── __init__.py              # PromptManager
```

### 9.2 PromptManager API

| 方法 | 说明 |
|------|------|
| `get_all_modules()` | 获取所有模块 |
| `get_module(key)` | 获取单个模块 |
| `get_module_template(key)` | 获取模板字符串 |
| `save_custom_prompt(key, template)` | 保存自定义 |
| `reset_custom_prompt(key)` | 重置为默认 |

### 9.3 模块结构

```json
{
  "key": "module_name",
  "name": "显示名称",
  "category": "基础信息/核心分析/综述特有",
  "description": "功能描述",
  "template": "JSON模板字符串"
}
```

### 9.4 动态Prompt生成

```python
def build_dynamic_prompt(document_content, analysis_types, paper_type):
    # 1. 根据 paper_type 选择默认模块
    # 2. 根据 analysis_types 过滤模块
    # 3. 从 PromptManager 获取模板
    # 4. 拼接成完整 Prompt
```

---

## 十、配置管理

### 10.1 LLM配置

支持任意OpenAI兼容API：
- 提供商自定义
- API地址自定义
- 模型名称自定义
- 参数配置 (temperature, max_tokens, timeout)

### 10.2 提示词配置

- 默认提示词: 不可修改，保证一致性
- 自定义提示词: 用户修改，保存在 `custom_prompts.json`
- 优先级: 自定义 > 默认

---

**最后更新**: 2026-05-05  
**维护者**: 王思远
