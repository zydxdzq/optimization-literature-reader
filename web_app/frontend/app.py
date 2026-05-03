"""Streamlit main application entry point."""

import streamlit as st

st.set_page_config(
    page_title="文献阅读AI助手",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better appearance
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .feature-card {
        padding: 1.5rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin-bottom: 1rem;
    }
    .highlight {
        color: #ff4b4b;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown('<p class="main-header">🎓 文献阅读AI助手</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">AI驱动的学术文献阅读、分析与综述生成平台</p>', unsafe_allow_html=True)

st.divider()

# Four-act demo introduction
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="feature-card">
        <h3>📖 单文献精读</h3>
        <p>上传论文，AI自动提取<br/>
        <span class="highlight">摘要·方法·创新点·局限</span></p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <h3>⚖️ 对比阅读</h3>
        <p>选择多篇论文，AI生成<br/>
        <span class="highlight">对比表格·观点冲突·综合结论</span></p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <h3>📝 综述生成</h3>
        <p>基于多篇文献，一键生成<br/>
        <span class="highlight">结构化综述·参考文献</span></p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="feature-card">
        <h3>🎯 PPT生成 ⭐</h3>
        <p>综述一键转汇报，自动生成<br/>
        <span class="highlight">学术PPT·演讲备注</span></p>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# Quick start guide
st.header("🚀 快速开始")

st.markdown("""
### 使用流程

1. **📚 文献库** → 上传你的PDF论文
2. **📖 单文献精读** → AI深度分析论文内容
3. **⚖️ 对比阅读** → 选择多篇论文进行对比分析
4. **📝 综述生成** → 生成学术综述文档
5. **🎯 PPT生成** → 一键生成汇报演示文稿

### 技术特点

- ✅ **深度解析**：基于LLM的学术论文结构化分析
- ✅ **专业精准**：针对运筹优化、调度算法领域优化
- ✅ **中文友好**：全中文界面，输出结果中文呈现
- ✅ **引用规范**：支持GB/T 7714等标准引用格式
- ✅ **对话交互**：与论文自由问答，精准定位信息
""")

st.divider()

# Status check
st.header("📊 系统状态")

col_status1, col_status2 = st.columns(2)

with col_status1:
    import requests
    try:
        response = requests.get("http://localhost:8000/health", timeout=2)
        if response.status_code == 200:
            st.success("✅ 后端服务运行正常")
        else:
            st.error("❌ 后端服务异常")
    except:
        st.warning("⚠️ 后端服务未启动")
        st.code("cd web_app/backend && python main.py", language="bash")

with col_status2:
    st.info("ℹ️ 前端版本: v1.0.0")
    st.caption("基于FastAPI + Streamlit构建")

st.divider()

st.caption("© 2024 文献阅读AI助手 | 为学术研究赋能")
