"""Prompt management page for customizing analysis templates."""

import streamlit as st
import requests
import json

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="提示词管理",
    page_icon="📝",
    layout="wide",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)

# Hide Streamlit menu
st.markdown("""<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}
</style>""", unsafe_allow_html=True)

# Initialize session state
if "selected_module" not in st.session_state:
    st.session_state.selected_module = None


def load_modules():
    """Load all prompt modules from API."""
    try:
        response = requests.get(f"{API_URL}/api/prompts/modules", timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API 返回错误: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"无法连接到后端服务: {e}")
        return []


def load_module_detail(module_key: str):
    """Load module detail with comparison."""
    try:
        response = requests.get(f"{API_URL}/api/prompts/modules/{module_key}?compare=true", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"加载模块详情失败: {e}")
        return None


def save_custom_prompt(module_key: str, template: str):
    """Save custom prompt."""
    try:
        response = requests.put(
            f"{API_URL}/api/prompts/modules/{module_key}",
            json={"template": template},
            timeout=10
        )
        if response.status_code == 200:
            return True, response.json()
        return False, response.text
    except Exception as e:
        return False, str(e)


def reset_to_default(module_key: str):
    """Reset module to default."""
    try:
        response = requests.delete(f"{API_URL}/api/prompts/modules/{module_key}", timeout=10)
        if response.status_code == 200:
            return True, response.json()
        return False, response.text
    except Exception as e:
        return False, str(e)


# Load all modules
modules = load_modules()

if not modules:
    st.error("无法加载提示词模块，请确保后端服务已启动 (python main.py)")
    st.stop()

# Group modules by category
modules_by_category = {}
for module in modules:
    cat = module.get("category", "其他")
    if cat not in modules_by_category:
        modules_by_category[cat] = []
    modules_by_category[cat].append(module)

# Page header
st.title("📝 提示词管理")
st.markdown("自定义文献分析各模块的提示词模板")

# Module selector at top
st.markdown("---")

# Build dropdown options grouped by category
select_options = []
option_to_key = {}
option_to_module = {}

for category, cat_modules in modules_by_category.items():
    for module in cat_modules:
        custom_indicator = "🔧 " if module.get("is_customized") else ""
        display_name = f"{category} - {custom_indicator}{module['name']}"
        select_options.append(display_name)
        option_to_key[display_name] = module["key"]
        option_to_module[display_name] = module

# Create columns for selector and stats
col_selector, col_stats = st.columns([4, 1])

with col_selector:
    selected_display = st.selectbox(
        "📚 选择要编辑的模块",
        options=select_options,
        index=0 if select_options else None,
        label_visibility="visible"
    )

    if selected_display:
        st.session_state.selected_module = option_to_key.get(selected_display)

with col_stats:
    custom_count = sum(1 for m in modules if m.get("is_customized"))
    st.metric("总模块", len(modules))
    st.metric("已自定义", custom_count)

st.markdown("---")

# Main content area
if st.session_state.selected_module:
    module_key = st.session_state.selected_module

    # Find current module info
    current_module = None
    for m in modules:
        if m["key"] == module_key:
            current_module = m
            break

    if not current_module:
        st.error("模块不存在")
        st.stop()

    # Load detailed info
    module_detail = load_module_detail(module_key)
    if not module_detail:
        st.error("无法加载模块详情")
        st.stop()

    default_data = module_detail.get("default", {})
    custom_data = module_detail.get("custom")
    is_customized = module_detail.get("is_customized", False)

    # Module header
    col_title, col_badge = st.columns([4, 1])
    with col_title:
        st.markdown(f"### {current_module['name']}")
    with col_badge:
        if is_customized:
            st.success("🔧 已自定义")
        else:
            st.info("⚙️ 默认")

    st.caption(current_module.get("description", ""))

    # Two column layout for comparison
    edit_col1, edit_col2 = st.columns(2)

    with edit_col1:
        st.markdown("#### ✏️ 编辑区 (当前使用)")

        # Current template (custom or default)
        current_template = custom_data.get("template", default_data.get("template", "")) if custom_data else default_data.get("template", "")

        # Template editor
        edited_template = st.text_area(
            "提示词模板",
            value=current_template,
            height=500,
            key=f"editor_{module_key}",
            label_visibility="collapsed"
        )

        # Character count and actions
        st.caption(f"字符数: {len(edited_template)}")

        btn_col1, btn_col2, btn_col3 = st.columns(3)

        with btn_col1:
            if st.button("💾 保存修改", type="primary", use_container_width=True):
                if edited_template.strip():
                    success, result = save_custom_prompt(module_key, edited_template)
                    if success:
                        st.success("✅ 保存成功！")
                        st.rerun()
                    else:
                        st.error(f"保存失败: {result}")
                else:
                    st.error("模板内容不能为空")

        with btn_col2:
            if is_customized and st.button("🔄 重置默认", use_container_width=True):
                success, result = reset_to_default(module_key)
                if success:
                    st.success("✅ 已重置")
                    st.rerun()
                else:
                    st.error(f"重置失败: {result}")

        with btn_col3:
            if st.button("📋 复制默认", use_container_width=True):
                st.info("默认模板已显示在右侧")

    with edit_col2:
        st.markdown("#### 📄 默认模板 (参考)")

        default_template = default_data.get("template", "")
        st.code(default_template, language="json")

        with st.expander("ℹ️ 编辑提示"):
            st.markdown("""
            **格式要求：**
            1. 保留 JSON 格式结构
            2. 使用 `{{` 和 `}}` 转义大括号
            3. 字段描述越详细，提取效果越好

            **恢复默认：**
            点击「重置默认」删除自定义版本
            """)
else:
    # No module selected
    st.info("👆 请从上方下拉列表选择一个模块进行编辑")

    # Show overview
    st.markdown("### 📊 模块概览")

    cols = st.columns(3)
    col_idx = 0
    for category, cat_modules in modules_by_category.items():
        with cols[col_idx % 3]:
            with st.expander(f"📁 {category} ({len(cat_modules)})"):
                for module in cat_modules:
                    custom_badge = "🔧 " if module.get("is_customized") else ""
                    st.markdown(f"**{custom_badge}{module['name']}**")
                    st.caption(module.get("description", "")[:50] + "...")
        col_idx += 1

# Help section
with st.expander("❓ 使用帮助"):
    st.markdown("""
    ### 提示词管理使用说明

    **模块分类**
    - **基础信息**: 文献信息、摘要翻译、创新点、核心总结
    - **核心分析**: 问题定义、数学模型、方法论、实验设计、批判性评价
    - **综述特有**: 综述范围、分类框架、观点趋势、综述评价

    **自定义流程**
    1. 从上方下拉列表选择要修改的模块
    2. 在左侧「编辑区」修改模板内容
    3. 点击「保存修改」保存自定义版本
    4. 后续分析会自动使用自定义提示词

    **模板格式**
    - 使用 JSON 格式定义输出结构
    - 使用 `{{` 和 `}}` 转义大括号
    - 保持 JSON 格式正确

    **恢复默认**
    点击「重置默认」可删除自定义版本
    """)
