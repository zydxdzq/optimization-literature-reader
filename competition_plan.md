# 竞赛展示开发计划 - Python全栈（含PPT生成）

## 技术栈选择

```
后端: FastAPI (直接复用现有 core/ 代码)
前端: Streamlit (最快) 或 React (更专业)
数据库: SQLite (单文件，部署简单)
部署: Docker + Docker Compose
```

### 方案对比

| 方案 | 开发时间 | 视觉效果 | 推荐度 |
|------|---------|---------|--------|
| **A: FastAPI + Streamlit** | 5-7天 | ⭐⭐⭐ 良好 | **⭐ 首选** |
| **B: FastAPI + React** | 10-14天 | ⭐⭐⭐⭐⭐ 优秀 | 时间充裕选 |
| **C: Gradio** | 3-5天 | ⭐⭐ 一般 | 时间极紧选 |

**建议选择方案A**：Streamlit对Python开发者最友好，且视觉效果足够竞赛展示。

---

## 核心功能（演示四幕剧）

### 第一幕：单文献精读（基础能力展示）
**目标**：展示系统能深度理解单篇论文

**功能**:
- 上传PDF → 自动解析
- AI生成：摘要、研究方法、创新点、局限性
- 问答模式：针对论文任意提问

**演示台词**:
> "大家看，我上传一篇最新的Transformer论文，系统10秒自动提炼核心内容，还能回答任何细节问题。"

### 第二幕：对比阅读（差异化亮点）
**目标**：展示系统能横向对比多篇论文

**功能**:
- 选择2-3篇同类论文
- 自动生成对比表格：方法、实验、优缺点
- 可视化冲突点（不同论文观点冲突）

**演示台词**:
> "做研究最怕漏看重要对比。系统能自动找出3篇论文的方法差异，甚至标记观点冲突的地方。"

### 第三幕：综述生成（价值提升）
**目标**：展示一键生成学术综述的能力

**功能**:
- 选择多篇文献（5-10篇）
- 一键生成结构化综述
- 自动格式化参考文献

**演示台词**:
> "选择10篇文献，1分钟生成完整综述。但这还不够——"

### 第四幕：PPT智能生成（最终高潮）⭐
**目标**：展示一键生成汇报演示文稿的能力，视觉冲击最强

**功能**:
- 基于综述/对比结果生成PPT
- 自动设计排版、配色、图表
- 演讲者备注生成
- 在线预览 + 下载

**演示台词**:
> "重头戏来了！点击生成PPT——（等待3-5秒）——看，完整的学术汇报PPT：封面、目录、内容页、对比图、结论页。下周组会汇报直接用它！"

**视觉亮点**:
- 实时展示PPT生成进度
- 幻灯片缩略图预览
- 点击放大查看单页
- 下载.pptx文件本地打开

---

## 开发时间表（8天冲刺）

### Day 1: 项目搭建
- [ ] 创建 FastAPI 项目结构
- [ ] 迁移现有 core/ 代码
- [ ] 配置 SQLite 数据库
- [ ] 测试 API 基础功能

### Day 2: 文档管理
- [ ] 文档上传 API
- [ ] 文档列表/查看/删除 API
- [ ] 前端文件上传界面
- [ ] 文档库展示页面

### Day 3: 单文献精读
- [ ] 单文献分析 API（复用现有 analyze 功能）
- [ ] 对话问答 API（复用现有 chat 功能）
- [ ] 前端精读展示页面
- [ ] 问答交互界面

### Day 4: 对比阅读
- [ ] 对比分析 API（基于现有 compare 逻辑）
- [ ] 对比表格生成
- [ ] 前端多选文献界面
- [ ] 对比结果可视化

### Day 5: 综述生成
- [ ] 综述生成 API（基于现有 synthesis 逻辑）
- [ ] 导出功能（PDF/Word/Markdown）
- [ ] 前端综述展示
- [ ] 导出下载功能

### Day 6: PPT生成（亮点功能）
- [ ] PPT生成 API（调用python-pptx）
- [ ] 设计学术模板（封面、目录、内容、图表页）
- [ ] 前端PPT预览组件
- [ ] 下载.pptx功能

### Day 7: 整合优化
- [ ] 四幕流程串联（文献→精读→对比→综述→PPT）
- [ ] UI美化（配色、布局）
- [ ] 加载动画、进度条
- [ ] 演示数据准备（3组测试论文）

### Day 8: 部署测试
- [ ] Docker 打包
- [ ] 演示脚本排练
- [ ] 备用方案准备（预生成结果缓存）

---

## 项目文件结构

```
literature-reading-ai/
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── api/
│   │   ├── documents.py        # 文档管理路由
│   │   ├── analysis.py         # 单文献分析路由
│   │   ├── comparison.py       # 对比阅读路由
│   │   ├── synthesis.py        # 综述生成路由
│   │   ├── presentation.py     # PPT生成路由⭐
│   │   └── export.py           # 导出路由
│   ├── models/
│   │   ├── schemas.py          # Pydantic 模型
│   │   └── database.py         # SQLAlchemy 模型
│   ├── services/
│   │   └── ppt_generator.py    # PPT生成服务⭐
│   └── templates/              # PPT模板
│       ├── academic_blue.pptx
│       └── minimal_white.pptx
├── frontend/                   # Streamlit 前端
│   ├── app.py                  # 主入口
│   ├── pages/
│   │   ├── 1_📚_文献库.py      # 文档管理页面
│   │   ├── 2_📖_单文献精读.py  # 精读页面
│   │   ├── 3_⚖️_对比阅读.py    # 对比页面
│   │   ├── 4_📝_综述生成.py    # 综述页面
│   │   └── 5_🎯_PPT生成.py     # PPT生成页面（亮点）
│   └── components/
│       ├── chat_widget.py      # 对话组件
│       ├── pdf_viewer.py       # PDF预览组件
│       └── ppt_preview.py      # PPT预览组件
├── core/                       # 现有核心代码（迁移至此）
│   ├── api/
│   ├── documents/
│   └── conversation/
├── data/                       # 数据目录
│   ├── uploads/                # 上传的文献
│   └── exports/                # 导出的文件
├── database/                   # SQLite数据库
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## 关键API设计（简化版）

```http
# 文档管理
POST   /api/documents/upload
GET    /api/documents
DELETE /api/documents/{id}

# 单文献精读
POST   /api/analysis/single/{doc_id}
POST   /api/chat/document/{doc_id}

# 对比阅读
POST   /api/analysis/compare

# 综述生成
POST   /api/synthesis/generate
POST   /api/export/{content_id}

# PPT生成（亮点）
POST   /api/presentations/generate     # 从综述/对比生成PPT
GET    /api/presentations/{ppt_id}     # 获取PPT信息
GET    /api/presentations/{ppt_id}/download  # 下载.pptx
GET    /api/presentations/{ppt_id}/slides    # 获取幻灯片列表（预览用）
```

---

## PPT生成技术方案

### 方案A: python-pptx（推荐）
```python
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN

# 基于模板创建
prs = Presentation('templates/academic_blue.pptx')

# 添加标题页
title_slide = prs.slides.add_slide(prs.slide_layouts[0])
title = title_slide.shapes.title
title.text = "Transformer研究综述"

# 添加内容页
content_slide = prs.slides.add_slide(prs.slide_layouts[1])
content = content_slide.placeholders[1]
content.text = "研究方法对比..."

prs.save('output.pptx')
```

**优点**: 纯Python，易集成，可精确控制格式

### 方案B: LibreOffice + 模板
```python
# 先生成markdown，再转pptx
import subprocess
subprocess.run(['libreoffice', '--headless', '--convert-to', 'pptx'])
```

**优点**: 可利用复杂模板
**缺点**: 依赖外部软件

### 推荐方案A

---

## 演示数据建议

准备3组测试数据：

### 组1：Transformer相关（3篇）
- Attention Is All You Need（经典）
- ViT（视觉Transformer）
- Swin Transformer（改进版）

### 组2：对比学习相关（3篇）
- SimCLR
- MoCo
- BYOL

### 组3：大语言模型（3篇）
- GPT-3
- InstructGPT
- LLaMA

**PPT演示专用数据**：准备1组完整的从文献→综述→PPT的完整案例（预生成，确保演示流畅）

---

## 演示脚本（4分钟版本）

```
[开场 20s]
"大家好，今天展示AI文献助手——从读论文到做PPT，全流程自动化。"

[第一幕 40s]
"上传一篇ViT论文...10秒后——摘要、方法、创新点全部提炼。再问'局限性是什么'——AI秒答。"

[第二幕 50s]
"选3篇Transformer论文对比——看表格，方法差异一目了然。这里标记了'观点冲突'：A说计算效率高，B说内存开销大。"

[第三幕 40s]
"选这8篇文献生成综述——1分钟完成，带目录、图表、参考文献。"

[第四幕 60s] ⭐高潮
"但还不够！点击'生成PPT'——（进度条走动）——看！完整的学术汇报PPT：封面、目录、这页是对比图、这页是结论。演讲备注都写好了。下周组会汇报直接用它！"

[结尾 10s]
"读论文、做对比、写综述、做PPT——全流程AI赋能。谢谢大家！"
```

---

## 风险预案

| 风险 | 预案 |
|------|------|
| API调用失败 | 准备预生成的结果缓存 |
| 网络问题 | 本地部署离线版本 |
| 演示超时 | 准备短视频备用方案 |
| 界面卡顿 | 简化UI，减少实时渲染 |
| PPT生成慢 | 预生成1个PPT文件备用 |

---

## 后续迭代路线

```
竞赛后 v1.1（1周）: 修复bug + 界面美化
竞赛后 v1.2（2周）: 添加研究缺口雷达 + 每日推荐
竞赛后 v2.0（1月）: 完整功能（知识图谱、团队协作等）
```

---

## 立即开始

第一周任务清单已就绪，需要我：
1. **生成Day 1的具体代码**（FastAPI项目骨架）？
2. **设计PPT生成服务**（python-pptx实现）？
3. **创建Streamlit前端框架**？

请选择优先开始的模块！
