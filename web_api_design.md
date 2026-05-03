# 文献阅读智能平台 - 后端API设计文档

## 目录

- [架构概览](#架构概览)
- [一、文档管理模块 (Documents)](#一文档管理模块-documents)
- [二、单文献精读模块 (Single Document Analysis)](#二单文献精读模块-single-document-analysis)
- [三、对比阅读模块 (Comparative Analysis)](#三对比阅读模块-comparative-analysis)
- [四、综述生成模块 (Synthesis Generation)](#四综述生成模块-synthesis-generation)
- [五、对话式文献探索模块](#五对话式文献探索模块-conversational-exploration-核心功能)
- [六、研究缺口雷达模块](#六研究缺口雷达模块-research-gap-radar-核心功能)
- [七、文献发现与推荐模块](#七文献发现与推荐模块-discovery--recommendation)
- [八、多模态支持模块 (Multimodal Support)](#八多模态支持模块-multimodal-support)
- [九、演示文稿生成模块](#九演示文稿生成模块-presentation-generation)
- [十、知识图谱模块 (Knowledge Graph)](#十知识图谱模块-knowledge-graph)
- [十一、系统与工具模块](#十一系统与工具模块)
  - [全文搜索](#全文搜索)
  - [通用导出服务](#通用导出服务-universal-export)
  - [专项导出端点](#专项导出端点)
- [WebSocket 实时通信](#websocket-实时通信)
- [认证与权限](#认证与权限)
- [错误响应规范](#错误响应规范)
- [分页与过滤规范](#分页与过滤规范)
- [版本控制](#版本控制)

---

## 架构概览

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API Gateway (Nginx)                             │
│                    路由 / 负载均衡 / 静态资源 / WebSocket代理                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FastAPI 核心服务层                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  文档服务   │  │  分析服务   │  │  对话服务   │  │  发现服务   │        │
│  │ Documents   │  │  Analysis   │  │    Chat     │  │ Discovery   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ 知识图谱服务│  │ 多模态服务  │  │演示文稿服务 │  │ 用户服务    │        │
│  │KnowledgeGraph│ │Multimodal  │  │Presentation │  │    User     │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                         │
│  │ 缺口雷达服务│  │  导出服务   │  │  推荐服务   │                         │
│  │RadarService │  │   Export    │  │Recommendation│                        │
│  └─────────────┘  └─────────────┘  └─────────────┘                         │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据处理层                                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ DocumentProcessor│ │  LLMClient  │  │ Embedding   │  │ VectorStore │        │
│  │  (现有核心) │  │  (现有核心) │  │   向量化    │  │  ChromaDB   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ WebSearch   │  │ GraphDB     │  │ TaskQueue   │  │ Cache       │        │
│  │  网络搜索   │  │  Neo4j      │  │ Celery+Redis│  │  Redis      │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据存储层                                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ PostgreSQL  │  │   MinIO     │  │   Redis     │  │ Elasticsearch│       │
│  │  主数据库   │  │  文件存储   │  │   缓存      │  │   全文搜索   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 一、文档管理模块 (Documents)

### 基础CRUD
```http
POST   /api/v1/documents/upload              # 上传文献（支持批量）
GET    /api/v1/documents                     # 获取文献列表（分页/筛选）
GET    /api/v1/documents/{doc_id}            # 获取文献详情
PUT    /api/v1/documents/{doc_id}            # 更新文献信息
DELETE /api/v1/documents/{doc_id}            # 删除文献
POST   /api/v1/documents/batch-delete        # 批量删除
```

### 文献内容操作
```http
GET    /api/v1/documents/{doc_id}/content    # 获取文献原文
GET    /api/v1/documents/{doc_id}/preview    # 获取文献预览（前N页）
GET    /api/v1/documents/{doc_id}/download   # 下载原始文件
POST   /api/v1/documents/{doc_id}/extract    # 触发内容提取任务
GET    /api/v1/documents/{doc_id}/status     # 获取处理状态
```

### 文献组织
```http
POST   /api/v1/folders                       # 创建文件夹
GET    /api/v1/folders                       # 获取文件夹列表
POST   /api/v1/documents/{doc_id}/move       # 移动文献到文件夹
POST   /api/v1/documents/{doc_id}/tags       # 添加标签
GET    /api/v1/tags                          # 获取所有标签
POST   /api/v1/collections                   # 创建文献集合（用于对比/综述）
GET    /api/v1/collections/{collection_id}   # 获取集合详情
```

---

## 二、单文献精读模块 (Single Document Analysis)

### 核心分析
```http
POST   /api/v1/analysis/single/{doc_id}      # 单文献深度分析
GET    /api/v1/analysis/single/{task_id}     # 获取分析结果
```

**Request Body (POST):**
```json
{
  "analysis_types": ["summary", "methodology", "contributions", "limitations", "keywords", "citations"],
  "output_format": "structured",  // structured | markdown | json
  "language": "zh",               // zh | en | auto
  "model_config": {
    "model": "claude-sonnet-4-6",
    "temperature": 0.3,
    "max_tokens": 4096
  }
}
```

**Response:**
```json
{
  "task_id": "task_xxx",
  "status": "completed",
  "result": {
    "summary": "论文核心摘要",
    "methodology": {
      "approach": "方法概述",
      "key_techniques": ["技术1", "技术2"],
      "datasets": ["数据集1"],
      "metrics": ["指标1", "指标2"]
    },
    "contributions": ["贡献1", "贡献2"],
    "limitations": ["局限1", "局限2"],
    "keywords": ["关键词1", "关键词2"],
    "citations": {
      "count": 45,
      "key_references": [...]
    }
  }
}
```

### 分段精读
```http
POST   /api/v1/analysis/single/{doc_id}/section/{section_id}  # 分析特定章节
POST   /api/v1/analysis/single/{doc_id}/figure/{figure_id}    # 分析图表
POST   /api/v1/analysis/single/{doc_id}/table/{table_id}      # 分析表格
POST   /api/v1/analysis/single/{doc_id}/formula/{formula_id}  # 解释公式
```

---

## 三、对比阅读模块 (Comparative Analysis)

### 多文献对比
```http
POST   /api/v1/analysis/compare               # 创建对比分析任务
GET    /api/v1/analysis/compare/{task_id}     # 获取对比结果
```

**Request Body:**
```json
{
  "document_ids": ["doc_1", "doc_2", "doc_3"],
  "comparison_dimensions": [
    "methodology",      // 方法论对比
    "experimental_results", // 实验结果对比
    "contributions",    // 贡献对比
    "limitations",      // 局限性对比
    "datasets",         // 数据集对比
    "performance_metrics"  // 性能指标对比
  ],
  "focus_areas": ["attention mechanism", "transformer"],  // 重点关注领域
  "generate_table": true,    // 是否生成对比表格
  "generate_chart": true,    // 是否生成可视化图表
  "synthesis_mode": "detailed"  // detailed | concise | critical
}
```

**Response:**
```json
{
  "task_id": "task_xxx",
  "status": "completed",
  "comparison_result": {
    "overview": "三篇论文的总体对比",
    "dimensions": {
      "methodology": {
        "comparison_table": {
          "headers": ["文献", "方法", "创新点", "复杂度"],
          "rows": [...]
        },
        "analysis": "方法论层面的详细分析"
      },
      "experimental_results": {
        "charts": [
          {
            "type": "bar",
            "title": "准确率对比",
            "data": {...}
          }
        ],
        "analysis": "实验结果分析"
      }
    },
    "similarities": ["共同点1", "共同点2"],
    "differences": ["差异点1", "差异点2"],
    "conflicts": [  // 观点冲突
      {
        "topic": "争议话题",
        "doc_positions": {
          "doc_1": "观点A",
          "doc_2": "观点B"
        }
      }
    ],
    "synthesis": "综合分析结论"
  }
}
```

---

## 四、综述生成模块 (Synthesis Generation)

### 动态综述生成
```http
POST   /api/v1/synthesis/generate             # 生成综述
GET    /api/v1/synthesis/{synthesis_id}       # 获取综述内容
PUT    /api/v1/synthesis/{synthesis_id}       # 更新综述
POST   /api/v1/synthesis/{synthesis_id}/export  # 导出综述(PDF/Word)
```

**Request Body (POST /generate):**
```json
{
  "source_type": "collection",     // collection | search_results | tags | manual_selection
  "source_ids": ["doc_1", "doc_2", "doc_3"],
  "synthesis_type": "literature_review",  // literature_review | survey | comparative_study
  "structure_template": "standard",       // standard | chronological | thematic | methodological
  "sections": [
    "abstract",
    "introduction",
    "background",
    "methodology_comparison",
    "experimental_analysis",
    "discussion",
    "future_directions",
    "conclusion",
    "references"
  ],
  "style": {
    "tone": "academic",           // academic | accessible | critical
    "depth": "comprehensive",     // brief | standard | comprehensive
    "language": "zh"
  },
  "citation_format": "gb7714",    // gb7714 | apa | mla | ieee
  "include_figures": true,        // 是否包含对比图表
  "include_tables": true          // 是否包含汇总表格
}
```

**Response:**
```json
{
  "synthesis_id": "syn_xxx",
  "status": "generating",  // generating | completed | failed
  "progress": 65,          // 生成进度百分比
  "result": {
    "title": "深度学习在计算机视觉中的研究综述",
    "metadata": {
      "source_count": 25,
      "generation_time": "2024-01-15T10:30:00Z",
      "word_count": 8500
    },
    "sections": {
      "abstract": "摘要内容...",
      "introduction": "引言内容...",
      "methodology_comparison": {
        "text": "方法论对比分析...",
        "tables": [...],
        "figures": [...]
      }
    },
    "citations": [
      {
        "id": "cite_1",
        "document_id": "doc_1",
        "formatted": "[1] 作者. 标题[J]. 期刊, 2023."
      }
    ]
  }
}
```

### 综述增强功能
```http
POST   /api/v1/synthesis/{id}/regenerate-section  # 重新生成某章节
POST   /api/v1/synthesis/{id}/expand              # 扩写综述
POST   /api/v1/synthesis/{id}/condense            # 精简综述
POST   /api/v1/synthesis/{id}/critique            # 添加批判性分析
POST   /api/v1/synthesis/{id}/suggest-improvements  # AI建议改进
```

---

## 五、对话式文献探索模块 (Conversational Exploration) ⭐核心功能

### 对话会话管理
```http
POST   /api/v1/chat/sessions                    # 创建新会话
GET    /api/v1/chat/sessions                    # 获取会话列表
GET    /api/v1/chat/sessions/{session_id}       # 获取会话详情
DELETE /api/v1/chat/sessions/{session_id}       # 删除会话
POST   /api/v1/chat/sessions/{session_id}/clear # 清空会话历史
```

### 单文献对话
```http
POST   /api/v1/chat/document/{doc_id}           # 针对单文献提问
POST   /api/v1/chat/document/{doc_id}/stream    # 流式回答
```

### 多文献对话
```http
POST   /api/v1/chat/collection/{collection_id}  # 针对文献集合提问
POST   /api/v1/chat/collection/{collection_id}/stream  # 流式回答
```

### 文献库全局探索 ⭐核心功能
```http
POST   /api/v1/chat/explore                     # 自由探索整个文献库
POST   /api/v1/chat/explore/stream              # 流式探索
```

**Request Body (探索模式):**
```json
{
  "query": "对比Transformer和CNN在图像分类上的优缺点",
  "context": {
    "scope": "library",           // library | folder | collection | tags
    "scope_id": null,             // 当scope为folder/collection时使用
    "document_ids": [],           // 可选：限定特定文献
    "time_range": {               // 时间范围筛选
      "start": "2020-01-01",
      "end": "2024-12-31"
    }
  },
  "retrieval_config": {
    "use_vector_search": true,    // 使用向量检索
    "top_k": 10,                  // 检索Top-K相关段落
    "similarity_threshold": 0.7,
    "hybrid_search": true         // 混合检索（向量+关键词）
  },
  "response_config": {
    "cite_sources": true,         // 标注引用来源
    "show_references": true,      // 显示参考文献
    "strictness": 0.8,            // 0-1，严格基于文献回答的程度
    "web_search": false,          // 是否允许联网补充
    "reasoning_depth": "detailed" // brief | detailed | comprehensive
  },
  "conversation_id": "conv_xxx"   // 继续已有对话
}
```

**Response (流式):**
```
data: {"type": "thinking", "content": "正在分析问题..."}
data: {"type": "retrieving", "content": "检索相关文献片段...", "sources": [{"doc_id": "...", "score": 0.95}]}
data: {"type": "content", "content": "根据"}
data: {"type": "content", "content": "文献[1]"}
data: {"type": "content", "content": "，Transformer在图像分类中..."}
data: {"type": "citation", "doc_id": "doc_1", "context": "原文片段..."}
data: {"type": "content", "content": "相比之下，CNN在..."}
data: {"type": "source_summary", "sources_used": [{"doc_id": "...", "relevance": 0.95, "cited_times": 3}]}
data: {"type": "done"}
```

### 对话增强功能
```http
POST   /api/v1/chat/{session_id}/follow-up      # 追问
POST   /api/v1/chat/{session_id}/clarify        # 请求澄清
POST   /api/v1/chat/{session_id}/simplify       # 简化回答
POST   /api/v1/chat/{session_id}/elaborate      # 详细展开
POST   /api/v1/chat/{session_id}/translate      # 翻译回答
```

---

## 六、研究缺口雷达模块 (Research Gap Radar) ⭐核心功能

### 缺口分析
```http
POST   /api/v1/radar/analyze                    # 执行研究缺口分析
GET    /api/v1/radar/{analysis_id}              # 获取分析结果
DELETE /api/v1/radar/{analysis_id}              # 删除分析
```

**Request Body:**
```json
{
  "target_documents": ["doc_1", "doc_2"],  // 目标文献（可选，默认为全部）
  "research_domain": "计算机视觉",
  "sub_domains": ["目标检测", "图像分割", "语义理解"],
  "analysis_depth": "comprehensive",    // quick | standard | comprehensive
  "focus_areas": [
    "methodology_gaps",       // 方法论缺口
    "dataset_gaps",           // 数据集缺口
    "evaluation_gaps",        // 评估指标缺口
    "application_gaps",       // 应用场景缺口
    "theoretical_gaps"        // 理论基础缺口
  ],
  "time_horizon": "future_5_years",     // 预测未来趋势的时间跨度
  "include_trend_analysis": true,       // 是否包含趋势分析
  "include_opportunity_scoring": true   // 是否评估机会价值
}
```

**Response:**
```json
{
  "analysis_id": "radar_xxx",
  "status": "completed",
  "generated_at": "2024-01-15T10:30:00Z",
  "overview": {
    "total_gaps_identified": 12,
    "high_opportunity_gaps": 4,
    "analysis_coverage": "85%"
  },
  "knowledge_map": {  // 知识图谱可视化数据
    "nodes": [
      {
        "id": "node_1",
        "label": "Transformer",
        "type": "method",
        "frequency": 45,
        "maturity": "high"  // high | medium | low
      },
      {
        "id": "node_2",
        "label": "小样本学习",
        "type": "problem",
        "frequency": 12,
        "maturity": "low"
      }
    ],
    "edges": [
      {
        "source": "node_1",
        "target": "node_2",
        "relationship": "applied_to",
        "strength": 0.3  // 研究充分程度
      }
    ]
  },
  "gap_analysis": {
    "methodology_gaps": [
      {
        "id": "gap_1",
        "title": "轻量化Transformer架构研究不足",
        "description": "现有研究多关注性能，对计算效率优化...",
        "evidence": {
          "supporting_papers": ["doc_1", "doc_2"],
          "citation_contexts": ["片段1...", "片段2..."]
        },
        "severity": "high",           // high | medium | low
        "opportunity_score": 8.5,     // 1-10
        "difficulty_score": 7.0,      // 1-10
        "potential_impact": "high",
        "related_gaps": ["gap_3", "gap_5"],
        "suggested_approaches": ["建议方向1", "建议方向2"]
      }
    ],
    "dataset_gaps": [...],
    "evaluation_gaps": [...],
    "application_gaps": [...],
    "theoretical_gaps": [...]
  },
  "trend_forecast": {
    "emerging_directions": [
      {
        "direction": "多模态大模型",
        "confidence": 0.85,
        "growth_prediction": "rapid",
        "supporting_evidence": ["趋势证据..."]
      }
    ],
    "declining_areas": [...],
    "convergence_points": [  // 潜在突破点
      {
        "area": "神经符号AI",
        "rationale": "深度学习与知识图谱融合..."
      }
    ]
  },
  "visualization_data": {
    "gap_matrix": {...},          // 缺口热力图数据
    "opportunity_landscape": {...}, // 机会地图数据
    "trend_timeline": {...}       // 趋势时间线数据
  },
  "actionable_insights": [
    "优先关注轻量化架构设计",
    "考虑跨领域数据集构建",
    "评估新评估指标的必要性"
  ]
}
```

### 可视化专用接口
```http
GET    /api/v1/radar/{analysis_id}/knowledge-graph  # 获取知识图谱数据
GET    /api/v1/radar/{analysis_id}/gap-matrix       # 获取缺口矩阵数据
GET    /api/v1/radar/{analysis_id}/trend-timeline   # 获取趋势时间线数据
GET    /api/v1/radar/{analysis_id}/heatmap          # 获取研究热度图数据
```

### 监控与预警
```http
POST   /api/v1/radar/watch                          # 创建监控任务
GET    /api/v1/radar/watch/{watch_id}               # 获取监控状态
PUT    /api/v1/radar/watch/{watch_id}               # 更新监控配置
DELETE /api/v1/radar/watch/{watch_id}               # 删除监控
```

**监控功能**：当新文献填补某个缺口时自动通知

---

## 七、文献发现与推荐模块 (Discovery & Recommendation)

### 每日推荐
```http
GET    /api/v1/discovery/daily                      # 获取每日推荐
POST   /api/v1/discovery/daily/feedback             # 推荐反馈（点赞/忽略）
```

**Response:**
```json
{
  "date": "2024-01-15",
  "recommendations": [
    {
      "recommendation_id": "rec_1",
      "source": "arxiv",           // arxiv | semantic_scholar | crossref
      "external_id": "2401.12345",
      "title": "论文标题",
      "authors": ["作者1", "作者2"],
      "abstract": "摘要...",
      "published_date": "2024-01-10",
      "relevance_score": 0.92,
      "match_reason": "与您阅读的《Transformer综述》高度相关",
      "matched_concepts": ["attention mechanism", "vision transformer"],
      "is_new": true,
      "is_hot": false               // 是否是热门论文
    }
  ],
  "summary": "今日发现3篇与您研究方向相关的新论文"
}
```

### 相关文献搜索
```http
POST   /api/v1/discovery/related                     # 查找相关文献
POST   /api/v1/discovery/similar                     # 查找相似文献
POST   /api/v1/discovery/cited-by                    # 查找引用该文献的论文
POST   /api/v1/discovery/references                  # 查找该文献引用的论文
```

**Request Body (/related):**
```json
{
  "query_type": "document",     // document | text | concepts
  "document_id": "doc_1",       // 当query_type=document时使用
  "text": "...",                // 当query_type=text时使用
  "concepts": ["概念1", "概念2"], // 当query_type=concepts时使用
  "filters": {
    "time_range": {"start": "2022-01-01", "end": "2024-12-31"},
    "sources": ["arxiv", "nature", "science"],
    "has_code": true,
    "has_dataset": true
  },
  "limit": 20
}
```

### 研究趋势分析
```http
GET    /api/v1/discovery/trends/{domain}            # 获取领域趋势
GET    /api/v1/discovery/trends/{domain}/timeline   # 趋势时间线
GET    /api/v1/discovery/trends/{domain}/heatmap    # 研究热点图
GET    /api/v1/discovery/trends/{domain}/keywords   # 关键词演变
```

**Response:**
```json
{
  "domain": "computer_vision",
  "analysis_period": {
    "start": "2020-01-01",
    "end": "2024-12-31"
  },
  "trends": [
    {
      "keyword": "Vision Transformer",
      "growth_rate": 3.5,          // 增长率
      "publication_count": [120, 350, 890, 1200],  // 逐年数量
      "related_keywords": ["attention", "ViT"],
      "peak_year": 2023,
      "status": "rising"           // rising | stable | declining
    }
  ],
  "hot_topics": [
    {
      "topic": "多模态大模型",
      "heat_score": 95,
      "top_papers": [...]
    }
  ],
  "emerging_areas": [...],
  "declining_areas": [...]
}
```

### 期刊/会议追踪
```http
POST   /api/v1/discovery/feeds                     # 创建追踪源
GET    /api/v1/discovery/feeds                     # 获取追踪源列表
GET    /api/v1/discovery/feeds/{feed_id}/updates   # 获取更新
POST   /api/v1/discovery/feeds/{feed_id}/sync      # 手动同步
```

**支持的源**：arXiv(categories), Nature, Science, IEEE, ACM, PubMed等

---

## 八、多模态支持模块 (Multimodal Support)

### 图表提取与分析
```http
POST   /api/v1/multimodal/{doc_id}/extract-figures  # 提取所有图表
GET    /api/v1/multimodal/figures/{figure_id}       # 获取图表详情
POST   /api/v1/multimodal/figures/{figure_id}/analyze  # 分析图表内容
```

**Response:**
```json
{
  "figure_id": "fig_1",
  "document_id": "doc_1",
  "type": "chart",              // chart | table | diagram | image | formula
  "page_number": 5,
  "bounding_box": {"x": 100, "y": 200, "width": 400, "height": 300},
  "caption": "图表标题",
  "extracted_data": {
    "chart_type": "line",
    "axes": {
      "x": {"label": "Epoch", "range": [0, 100]},
      "y": {"label": "Accuracy", "range": [0.8, 0.95]}
    },
    "series": [
      {"name": "Method A", "data": [...]},
      {"name": "Method B", "data": [...]}
    ]
  },
  "analysis": {
    "description": "该图展示了...",
    "key_findings": ["发现1", "发现2"],
    "comparison_with_text": "与文中描述一致"
  }
}
```

### 公式识别与解释
```http
POST   /api/v1/multimodal/{doc_id}/extract-formulas  # 提取公式
GET    /api/v1/multimodal/formulas/{formula_id}      # 获取公式详情
POST   /api/v1/multimodal/formulas/{formula_id}/explain  # 解释公式
```

**Response:**
```json
{
  "formula_id": "formula_1",
  "latex": "\\mathcal{L} = \\sum_{i=1}^{n} (y_i - \\hat{y}_i)^2 + \\lambda \\|w\\|_2^2",
  "explanation": {
    "components": [
      {"symbol": "\\mathcal{L}", "meaning": "损失函数"},
      {"symbol": "\\lambda", "meaning": "正则化系数"}
    ],
    "plain_text": "这是带有L2正则化的均方误差损失函数...",
    "context": "该公式用于..."
  }
}
```

### 多模态问答
```http
POST   /api/v1/multimodal/ask                       # 多模态问答
```

**Request Body:**
```json
{
  "question": "图3中哪条线代表最高的准确率？",
  "context": {
    "document_id": "doc_1",
    "figure_ids": ["fig_3"],
    "highlight_regions": [...]  // 可选：高亮区域
  },
  "require_visual_grounding": true  // 是否需要视觉定位
}
```

---

## 九、演示文稿生成模块 (Presentation Generation)

### PPT创建与管理
```http
POST   /api/v1/presentations                         # 创建演示文稿
GET    /api/v1/presentations                         # 获取PPT列表
GET    /api/v1/presentations/{ppt_id}                # 获取PPT详情
PUT    /api/v1/presentations/{ppt_id}                # 更新PPT信息
DELETE /api/v1/presentations/{ppt_id}                # 删除PPT
POST   /api/v1/presentations/{ppt_id}/clone          # 克隆PPT
```

### 智能生成PPT
```http
POST   /api/v1/presentations/generate                # 从内容智能生成PPT
POST   /api/v1/presentations/{ppt_id}/regenerate     # 重新生成特定幻灯片
POST   /api/v1/presentations/{ppt_id}/apply-template # 应用模板
```

**Request Body (generate):**
```json
{
  "source": {
    "type": "synthesis",          // synthesis | analysis | documents | custom
    "source_id": "syn_xxx",       // 当type=synthesis/analysis时使用
    "document_ids": [],           // 当type=documents时使用
    "outline": {                  // 当type=custom时使用
      "title": "演示文稿标题",
      "slides": [
        {"type": "title", "title": "封面", "subtitle": "副标题"},
        {"type": "content", "title": "研究背景", "bullet_points": ["要点1", "要点2"]},
        {"type": "comparison", "title": "方法对比", "sources": ["doc_1", "doc_2"]},
        {"type": "chart", "title": "实验结果", "chart_data": {...}},
        {"type": "conclusion", "title": "结论与展望"}
      ]
    }
  },
  "generation_config": {
    "target_audience": "academic",    // academic | industry | student | general
    "presentation_style": "formal",   // formal | concise | storytelling
    "slide_count": 15,                // 期望幻灯片数量
    "language": "zh",
    "include_charts": true,
    "include_tables": true,
    "include_citations": true,
    "color_scheme": "academic_blue",  // 配色方案
    "template_id": "template_xxx"     // 可选：指定模板
  },
  "content_selection": {
    "focus_areas": ["方法创新", "实验结果"],
    "detail_level": "standard",       // brief | standard | detailed
    "auto_summarize": true            // 是否自动提炼要点
  }
}
```

**Response:**
```json
{
  "ppt_id": "ppt_xxx",
  "status": "generating",       // generating | completed | failed
  "progress": 60,
  "result": {
    "title": "深度学习在图像分类中的研究进展",
    "slide_count": 12,
    "slides": [
      {
        "slide_id": "slide_1",
        "type": "title",
        "layout": "title_subtitle",
        "content": {
          "title": "深度学习在图像分类中的研究进展",
          "subtitle": "基于Transformer与CNN的对比分析",
          "presenter": "研究者姓名",
          "date": "2024年1月"
        },
        "design": {
          "background": "gradient_blue",
          "title_font": "Source Han Sans CN Bold",
          "alignment": "center"
        }
      },
      {
        "slide_id": "slide_2",
        "type": "content",
        "layout": "title_bullets",
        "content": {
          "title": "研究背景",
          "bullet_points": [
            "图像分类是计算机视觉的核心任务",
            "传统CNN方法在特征提取上存在局限",
            "Transformer架构在NLP领域取得突破",
            "Vision Transformer开启了新的研究方向"
          ],
          "speaker_notes": "讲述要点：强调研究动机..."
        }
      },
      {
        "slide_id": "slide_3",
        "type": "comparison",
        "layout": "two_column",
        "content": {
          "title": "CNN vs Transformer",
          "left_column": {
            "title": "CNN",
            "points": ["局部感受野", "平移不变性", "计算效率高"]
          },
          "right_column": {
            "title": "Transformer",
            "points": ["全局注意力", "更强的表征能力", "数据需求大"]
          }
        }
      },
      {
        "slide_id": "slide_4",
        "type": "chart",
        "layout": "chart_text",
        "content": {
          "title": "准确率对比",
          "chart": {
            "type": "bar",
            "data": {...},
            "options": {...}
          },
          "insight": "Transformer在大部分数据集上表现更优"
        }
      },
      {
        "slide_id": "slide_5",
        "type": "smart_art",
        "layout": "process",
        "content": {
          "title": "研究方法论演进",
          "steps": ["传统方法", "深度学习", "注意力机制", "多模态融合"]
        }
      }
    ],
    "assets": {
      "images": [...],
      "charts": [...],
      "icons": [...]
    }
  }
}
```

### 幻灯片编辑
```http
POST   /api/v1/presentations/{ppt_id}/slides           # 添加幻灯片
PUT    /api/v1/presentations/{ppt_id}/slides/{slide_id} # 更新幻灯片
DELETE /api/v1/presentations/{ppt_id}/slides/{slide_id} # 删除幻灯片
POST   /api/v1/presentations/{ppt_id}/slides/reorder    # 重新排序
POST   /api/v1/presentations/{ppt_id}/slides/{slide_id}/duplicate  # 复制幻灯片
```

### PPT模板管理
```http
GET    /api/v1/presentations/templates                 # 获取模板列表
GET    /api/v1/presentations/templates/{template_id}   # 获取模板详情
POST   /api/v1/presentations/templates/upload          # 上传自定义模板
DELETE /api/v1/presentations/templates/{template_id}   # 删除模板
```

**预设模板类型**:
- `academic_blue` - 学术蓝（适合论文答辩）
- `academic_minimal` - 极简学术（适合报告）
- `corporate_professional` - 商务专业（适合企业汇报）
- `creative_colorful` - 创意多彩（适合展示）
- `dark_modern` - 现代暗色（适合技术分享）

### PPT导出
```http
POST   /api/v1/presentations/{ppt_id}/export           # 导出PPT
```

**Request Body:**
```json
{
  "format": "pptx",               // pptx | pdf | html | images
  "options": {
    "include_notes": true,        // 是否包含演讲者备注
    "include_slide_numbers": true,
    "resolution": "1920x1080",    // 导出分辨率
    "quality": "high"             // standard | high | ultra
  }
}
```

---

## 十、知识图谱模块 (Knowledge Graph)

### 图谱构建与管理
```http
POST   /api/v1/kg/build                            # 从文献构建知识图谱
GET    /api/v1/kg/status/{graph_id}                # 获取构建状态
GET    /api/v1/kg/graphs                           # 获取图谱列表
DELETE /api/v1/kg/graphs/{graph_id}                # 删除图谱
```

### 实体与关系查询
```http
GET    /api/v1/kg/entities                         # 搜索实体
GET    /api/v1/kg/entities/{entity_id}             # 获取实体详情
GET    /api/v1/kg/relations                        # 搜索关系
GET    /api/v1/kg/paths                           # 查找实体间路径
POST   /api/v1/kg/query                           # Cypher查询接口
```

### 图谱可视化
```http
GET    /api/v1/kg/graphs/{graph_id}/visualization  # 获取可视化数据
GET    /api/v1/kg/graphs/{graph_id}/subgraph       # 获取子图
POST   /api/v1/kg/graphs/{graph_id}/expand         # 扩展节点
```

---

## 十一、系统与工具模块

### 全文搜索
```http
GET    /api/v1/search                              # 全文搜索
POST   /api/v1/search/advanced                    # 高级搜索
```

**Query Parameters:**
```
q: 搜索关键词
filters: 筛选条件（时间、作者、来源等）
sort: 排序方式（relevance | date | citations）
highlight: 是否高亮匹配内容
semantic: 是否启用语义搜索
```

### 任务管理
```http
GET    /api/v1/tasks                               # 获取任务列表
GET    /api/v1/tasks/{task_id}                     # 获取任务详情
DELETE /api/v1/tasks/{task_id}                     # 取消任务
```

### 通用导出服务 (Universal Export)

所有生成的内容都支持统一导出接口，支持 **PDF**、**Markdown (.md)**、**Word (.docx)** 三种核心格式。

```http
POST   /api/v1/export                              # 通用导出接口
GET    /api/v1/export/formats                     # 获取支持的导出格式
GET    /api/v1/export/{task_id}/status            # 查询导出任务状态
GET    /api/v1/export/{task_id}/download          # 下载导出文件
DELETE /api/v1/export/{task_id}                   # 删除导出任务
```

**Request Body (通用导出):**
```json
{
  "source": {
    "type": "synthesis",          // synthesis | analysis | chat | comparison | radar | presentation
    "source_id": "syn_xxx",       // 源内容ID
    "content_selection": "full"   // full | summary | custom
  },
  "export_config": {
    "format": "pdf",              // pdf | markdown | docx | html | json
    "filename": "自定义文件名",    // 可选，默认自动生成
    "template": "academic",       // academic | standard | minimal | custom
    "language": "zh"
  },
  "content_options": {
    "include_toc": true,          // 是否包含目录
    "include_headers": true,      // 是否包含页眉
    "include_footers": true,      // 是否包含页脚
    "include_page_numbers": true, // 是否包含页码
    "include_citations": true,    // 是否包含引用
    "include_attachments": false, // 是否包含附件
    "watermark": {                // 水印设置
      "enabled": false,
      "text": "",
      "opacity": 0.3
    }
  },
  "styling_options": {
    "font_family": "Source Han Sans CN",  // 中文字体
    "font_size": "12pt",
    "line_spacing": 1.5,
    "page_size": "A4",            // A4 | Letter
    "orientation": "portrait",    // portrait | landscape
    "margin": {
      "top": "2.5cm",
      "bottom": "2.5cm",
      "left": "2.5cm",
      "right": "2.5cm"
    },
    "code_highlight_theme": "github",  // 代码高亮主题
    "table_style": "grid"         // 表格样式
  }
}
```

**Response:**
```json
{
  "export_id": "exp_xxx",
  "status": "processing",       // pending | processing | completed | failed
  "progress": 45,
  "created_at": "2024-01-15T10:30:00Z",
  "estimated_completion": "2024-01-15T10:32:00Z",
  "result": {
    "download_url": "/api/v1/export/exp_xxx/download",
    "file_size": 2048000,
    "file_format": "pdf",
    "expires_at": "2024-01-22T10:30:00Z"
  }
}
```

---

### 专项导出端点

#### 分析结果导出
```http
POST   /api/v1/export/analysis/{analysis_id}       # 导出单篇分析结果
```
**支持内容**:
- 文献摘要与方法
- 结构化分析结果
- 关键发现与局限
- 引文信息

**导出格式**: PDF / Markdown / DOCX

#### 综述导出
```http
POST   /api/v1/export/synthesis/{synthesis_id}     # 导出生成的综述
```
**支持内容**:
- 完整综述文本
- 自动生成目录
- 对比表格
- 格式化参考文献
- 图表附件

**导出格式**: PDF / Markdown / DOCX

**特殊选项**:
```json
{
  "citation_format": "gb7714",    // gb7714 | apa | mla | ieee | chicago
  "include_figures": true,
  "include_tables": true,
  "figure_resolution": "300dpi"
}
```

#### 对比分析导出
```http
POST   /api/v1/export/comparison/{comparison_id}   # 导出对比分析结果
```
**支持内容**:
- 对比总览
- 多维度对比表格
- 可视化图表
- 冲突点分析
- 综合结论

**导出格式**: PDF / Markdown / DOCX / XLSX(仅表格)

#### 对话记录导出
```http
POST   /api/v1/export/conversation/{session_id}    # 导出对话记录
```
**支持内容**:
- 完整对话历史
- 引用来源标注
- 时间戳
- 涉及的文献列表

**导出格式**: PDF / Markdown / DOCX / JSON

**特殊选项**:
```json
{
  "format_style": "transcript",   // transcript | qa_pairs | summary
  "include_citations": true,
  "include_references": true,
  "anonymize": false              // 是否匿名化
}
```

#### 研究缺口雷达导出
```http
POST   /api/v1/export/radar/{radar_id}             # 导出缺口分析结果
```
**支持内容**:
- 缺口分析报告
- 知识图谱可视化（嵌入图片）
- 机会评估矩阵
- 趋势预测图表
- 行动建议清单

**导出格式**: PDF / Markdown / DOCX / PPTX

#### 演示文稿导出
```http
POST   /api/v1/export/presentation/{ppt_id}        # 导出PPT
```
详见「八、演示文稿生成模块」

**导出格式**: PPTX / PDF / HTML / PNG(逐页图片)

#### 参考文献导出
```http
POST   /api/v1/export/bibliography                 # 导出参考文献列表
```
**支持格式**: BibTeX / RIS / EndNote / GB7714 / APA / MLA (纯引用格式)

---

### 批量导出
```http
POST   /api/v1/export/batch                        # 批量导出
```

**Request Body:**
```json
{
  "items": [
    {"type": "analysis", "id": "ana_1"},
    {"type": "synthesis", "id": "syn_1"},
    {"type": "chat", "id": "chat_1"}
  ],
  "export_config": {
    "format": "pdf",
    "merge_mode": "single",       // single(合并为单个文件) | separate(分开文件) | zip(打包下载)
    "filename": "文献研究合集"
  }
}
```

---

### 导出格式详细说明

#### PDF 导出
- **引擎**: WeasyPrint / Playwright + Paged.js / LaTeX
- **特性**:
  - 分页控制 (`page-break-before/after`)
  - 页眉页脚自定义
  - 目录自动生成 (带页码)
  - 内部超链接
  - 字体嵌入（支持中文）
  - 可访问性标签

#### Markdown 导出
- **特性**:
  - 标准 CommonMark 格式
  - YAML Frontmatter (元数据)
  - 图片相对路径引用
  - LaTeX 数学公式保留
  - 表格 GFM 格式
  - 代码块语法高亮标记

#### Word (.docx) 导出
- **引擎**: python-docx / LibreOffice / Pandoc
- **特性**:
  - 样式集定义（标题1-6、正文、引用）
  - 目录字段 (可更新)
  - 页眉页脚
  - 表格样式
  - 图片嵌入
  - 批注保留
  - 可编辑的参考文献域

---

### 导出模板系统

```http
GET    /api/v1/export/templates                    # 获取导出模板列表
GET    /api/v1/export/templates/{template_id}      # 获取模板详情
POST   /api/v1/export/templates                    # 创建自定义模板
PUT    /api/v1/export/templates/{template_id}      # 更新模板
DELETE /api/v1/export/templates/{template_id}      # 删除模板
```

**预设模板**:

| 模板ID | 适用场景 | 特点 |
|--------|---------|------|
| `academic_report` | 学术报告 | 正式页眉页脚、标准章节、参考文献 |
| `academic_thesis` | 学位论文 | 封面、摘要、目录、致谢完整结构 |
| `research_notes` | 研究笔记 | 简洁、适合打印、边距窄 |
| `presentation_handout` | 演讲稿 | 大字体、要点清晰、分页优化 |
| `minimal_clean` | 极简风格 | 无装饰、纯内容、适合分享 |
| `colorful_visual` | 可视化报告 | 支持彩色图表、现代设计 |

---

### 导出队列与通知

导出任务采用异步处理：

```http
GET    /api/v1/export/queue/status                 # 获取导出队列状态
POST   /api/v1/export/{task_id}/cancel             # 取消导出任务
```

**状态流转**:
```
pending → processing → completed / failed
```

**完成通知方式**:
- WebSocket 实时推送
- Webhook 回调
- 邮件通知（可选）

**WebSocket 事件**:
```json
{
  "event": "export_progress",
  "data": {
    "export_id": "exp_xxx",
    "progress": 75,
    "status": "processing",
    "message": "正在渲染第12页..."
  }
}
```

---

## WebSocket 实时通信

```
ws://api/v1/ws/chat/{session_id}                  # 实时对话
ws://api/v1/ws/tasks/{task_id}                    # 任务进度推送
ws://api/v1/ws/notifications                      # 系统通知
```

---

## 认证与权限

```http
POST   /api/v1/auth/login                         # 登录
POST   /api/v1/auth/logout                        # 登出
POST   /api/v1/auth/refresh                       # 刷新Token
POST   /api/v1/auth/register                      # 注册
GET    /api/v1/auth/me                            # 获取当前用户
PUT    /api/v1/auth/profile                       # 更新用户资料
```

**认证方式**: JWT Bearer Token + Refresh Token

---

## 错误响应规范

```json
{
  "error": {
    "code": "DOCUMENT_NOT_FOUND",
    "message": "指定的文献不存在",
    "details": {
      "document_id": "doc_xxx"
    },
    "request_id": "req_xxx",
    "timestamp": "2024-01-15T10:30:00Z"
  }
}
```

**标准错误码**:
- `400` Bad Request - 请求参数错误
- `401` Unauthorized - 未认证
- `403` Forbidden - 无权限
- `404` Not Found - 资源不存在
- `409` Conflict - 资源冲突
- `422` Unprocessable - 处理失败
- `429` Too Many Requests - 请求过于频繁
- `500` Internal Error - 服务器错误

---

## 分页与过滤规范

**分页参数**:
```
page: 页码（从1开始）
page_size: 每页数量（默认20，最大100）
```

**分页响应**:
```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 150,
    "total_pages": 8,
    "has_next": true,
    "has_prev": false
  }
}
```

**过滤语法**:
```
GET /api/v1/documents?filter=author:张三 AND year:2023&sort=-created_at
```

---

## 版本控制

API版本通过URL路径控制:
- `/api/v1/...` - 当前版本
- `/api/v2/...` - 未来版本

Deprecation通知通过响应头:
```
Deprecation: true
Sunset: Sat, 01 Jun 2024 00:00:00 GMT
```
