"""LLM Configuration Management Page."""

import streamlit as st
import requests
import json

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="模型配置",
    page_icon="⚙️",
    layout="wide"
)

# Hide Streamlit menu
st.markdown("""<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}
</style>""", unsafe_allow_html=True)


st.title("⚙️ 大模型配置管理")
st.markdown("配置和管理你的AI模型API")

# Initialize session state
if "show_create_form" not in st.session_state:
    st.session_state.show_create_form = False
if "editing_config" not in st.session_state:
    st.session_state.editing_config = None
if "show_edit_form" not in st.session_state:
    st.session_state.show_edit_form = False
if "edit_config_id" not in st.session_state:
    st.session_state.edit_config_id = None

# Sidebar - Active Config Info
st.sidebar.header("当前激活配置")

try:
    response = requests.get(f"{API_URL}/api/llm-configs/active", timeout=5)
    if response.status_code == 200:
        active_config = response.json()
        if active_config:
            st.sidebar.success(f"✅ {active_config['name']}")
            st.sidebar.write(f"提供商: {active_config['provider']}")
            st.sidebar.write(f"模型: {active_config['model_name']}")

            if active_config.get('last_test_status') == 'success':
                st.sidebar.caption("🟢 连接正常")
            elif active_config.get('last_test_status') == 'failed':
                st.sidebar.caption("🔴 连接失败")
            else:
                st.sidebar.caption("⚪ 未测试")
        else:
            st.sidebar.warning("⚠️ 未配置模型")
            st.sidebar.info("请创建或激活一个配置")
    else:
        st.sidebar.error("获取配置失败")
except Exception as e:
    st.sidebar.error(f"连接失败: {e}")

# Main content
tab_list, tab_create = st.tabs(["📋 配置列表", "➕ 新建配置"])

# Tab 1: Configuration List
with tab_list:
    st.subheader("已保存的配置")

    try:
        response = requests.get(f"{API_URL}/api/llm-configs", timeout=5)
        if response.status_code == 200:
            configs = response.json()

            if configs:
                for config in configs:
                    with st.container():
                        col_info, col_actions = st.columns([4, 2])

                        with col_info:
                            # Status indicator
                            status_icon = "🟢" if config['is_active'] else "⚪"
                            default_icon = " ⭐" if config['is_default'] else ""

                            st.write(f"**{status_icon} {config['name']}**{default_icon}")

                            st.caption(
                                f"提供商: {config['provider']} | "
                                f"模型: {config['model_name']} | "
                                f"更新: {config['updated_at'][:10]}"
                            )

                            # Test status
                            if config.get('last_test_status'):
                                test_icon = "✅" if config['last_test_status'] == 'success' else "❌"
                                st.caption(f"{test_icon} 上次测试: {config.get('last_test_message', 'Unknown')}")

                        with col_actions:
                            # Action buttons
                            btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)

                            with btn_col1:
                                if not config['is_active']:
                                    if st.button("激活", key=f"activate_{config['id']}", use_container_width=True):
                                        try:
                                            r = requests.post(f"{API_URL}/api/llm-configs/{config['id']}/activate")
                                            if r.status_code == 200:
                                                st.success("已激活")
                                                st.rerun()
                                            else:
                                                st.error("失败")
                                        except Exception as e:
                                            st.error(f"错误: {e}")
                                else:
                                    st.button("已激活", disabled=True, use_container_width=True)

                            with btn_col2:
                                if st.button("编辑", key=f"edit_{config['id']}", use_container_width=True):
                                    st.session_state.show_edit_form = True
                                    st.session_state.edit_config_id = config['id']
                                    st.rerun()

                            with btn_col3:
                                if st.button("测试", key=f"test_{config['id']}", use_container_width=True):
                                    with st.spinner("测试中..."):
                                        try:
                                            r = requests.post(f"{API_URL}/api/llm-configs/{config['id']}/test")
                                            if r.status_code == 200:
                                                result = r.json()
                                                if result.get('success'):
                                                    st.success("✅ 连接成功")
                                                else:
                                                    st.error(f"❌ {result.get('message', '连接失败')}")
                                            else:
                                                st.error("测试请求失败")
                                        except Exception as e:
                                            st.error(f"错误: {e}")

                            with btn_col4:
                                if st.button("删除", key=f"delete_{config['id']}", use_container_width=True):
                                    try:
                                        r = requests.delete(f"{API_URL}/api/llm-configs/{config['id']}")
                                        if r.status_code == 200:
                                            st.success("已删除")
                                            st.rerun()
                                        else:
                                            st.error("删除失败")
                                    except Exception as e:
                                        st.error(f"错误: {e}")

                        st.divider()
            else:
                st.info("暂无配置，请在「新建配置」标签页创建")

        else:
            st.error(f"获取配置列表失败: {response.status_code}")

    except Exception as e:
        st.error(f"连接服务器失败: {e}")
        st.info("请确保后端服务已启动")

    # Edit Configuration Dialog
    if st.session_state.show_edit_form and st.session_state.edit_config_id:
        st.divider()
        st.subheader("✏️ 编辑配置")

        # Fetch config details
        try:
            response = requests.get(f"{API_URL}/api/llm-configs/{st.session_state.edit_config_id}", timeout=5)
            if response.status_code == 200:
                config = response.json()

                with st.form("edit_config_form"):
                    col1, col2 = st.columns(2)

                    with col1:
                        edit_name = st.text_input(
                            "配置名称 *",
                            value=config['name'],
                            placeholder="例如：我的OpenAI配置"
                        )

                        edit_provider = st.text_input(
                            "提供商 *",
                            value=config['provider'],
                            placeholder="例如：openai、claude、azure等"
                        )

                        edit_api_url = st.text_input(
                            "API地址 *",
                            value=config['api_url'],
                            placeholder="https://api.openai.com/v1/chat/completions"
                        )

                        edit_api_key = st.text_input(
                            "API密钥 (留空保持不变)",
                            type="password",
                            placeholder="输入新密钥或留空保持原密钥"
                        )

                    with col2:
                        edit_model_name = st.text_input(
                            "模型名称 *",
                            value=config['model_name'],
                            placeholder="gpt-4、claude-3-sonnet等"
                        )

                        # Advanced settings
                        with st.expander("高级设置"):
                            edit_temperature = st.slider(
                                "Temperature",
                                min_value=0.0,
                                max_value=2.0,
                                value=float(config.get('temperature', 0.3)),
                                step=0.1
                            )

                            edit_max_tokens = st.number_input(
                                "Max Tokens",
                                min_value=1,
                                max_value=8192,
                                value=int(config.get('max_tokens', 4096)),
                                step=100
                            )

                            edit_timeout = st.number_input(
                                "超时时间(秒)",
                                min_value=1,
                                max_value=300,
                                value=int(config.get('timeout', 60)),
                                step=10
                            )

                            edit_description = st.text_area(
                                "备注",
                                value=config.get('description', ''),
                                placeholder="可选：添加配置说明",
                                height=80
                            )

                    # Options
                    col_opt1, col_opt2 = st.columns(2)
                    with col_opt1:
                        edit_set_default = st.checkbox("设为默认配置", value=config.get('is_default', False))

                    # Submit buttons
                    col_submit1, col_submit2 = st.columns(2)
                    with col_submit1:
                        if st.form_submit_button("💾 保存修改", use_container_width=True, type="primary"):
                            if not edit_name or not edit_api_url or not edit_model_name or not edit_provider:
                                st.error("请填写所有必填字段（带*号）")
                            else:
                                update_data = {
                                    "name": edit_name,
                                    "provider": edit_provider,
                                    "api_url": edit_api_url,
                                    "model_name": edit_model_name,
                                    "temperature": edit_temperature,
                                    "max_tokens": edit_max_tokens,
                                    "timeout": edit_timeout,
                                    "description": edit_description,
                                    "is_default": edit_set_default
                                }
                                # Only include api_key if provided
                                if edit_api_key:
                                    update_data["api_key"] = edit_api_key

                                try:
                                    response = requests.put(
                                        f"{API_URL}/api/llm-configs/{st.session_state.edit_config_id}",
                                        json=update_data,
                                        timeout=10
                                    )

                                    if response.status_code == 200:
                                        st.success("✅ 配置更新成功！")
                                        st.session_state.show_edit_form = False
                                        st.session_state.edit_config_id = None
                                        st.rerun()
                                    else:
                                        st.error(f"更新失败: {response.text}")

                                except Exception as e:
                                    st.error(f"请求失败: {e}")

                    with col_submit2:
                        if st.form_submit_button("❌ 取消", use_container_width=True):
                            st.session_state.show_edit_form = False
                            st.session_state.edit_config_id = None
                            st.rerun()
            else:
                st.error("获取配置信息失败")
        except Exception as e:
            st.error(f"加载配置失败: {e}")

# Tab 2: Create New Configuration
with tab_create:
    st.subheader("创建新的模型配置")

    with st.form("create_config_form"):
        col1, col2 = st.columns(2)

        with col1:
            # Basic info
            config_name = st.text_input(
                "配置名称 *",
                placeholder="例如：我的OpenAI配置",
                help="给这个配置起个名字，方便识别"
            )

            provider = st.text_input(
                "提供商 *",
                placeholder="例如：openai、claude、azure等",
                help="输入模型提供商名称"
            )

            api_url = st.text_input(
                "API地址 *",
                placeholder="https://api.openai.com/v1/chat/completions",
                help="API的基础URL"
            )

            api_key = st.text_input(
                "API密钥 *",
                type="password",
                placeholder="sk-...",
                help="你的API Key，会被安全存储"
            )

        with col2:
            # Model settings
            model_name = st.text_input(
                "模型名称 *",
                placeholder="gpt-4、claude-3-sonnet等",
                help="输入要使用的模型名称"
            )

            # Advanced settings
            with st.expander("高级设置"):
                temperature = st.slider(
                    "Temperature",
                    min_value=0.0,
                    max_value=2.0,
                    value=0.3,
                    step=0.1,
                    help="创造性程度，越低越确定"
                )

                max_tokens = st.number_input(
                    "Max Tokens",
                    min_value=1,
                    max_value=8192,
                    value=4096,
                    step=100,
                    help="最大生成token数"
                )

                timeout = st.number_input(
                    "超时时间(秒)",
                    min_value=1,
                    max_value=300,
                    value=60,
                    step=10,
                    help="API请求超时时间"
                )

                description = st.text_area(
                    "备注",
                    placeholder="可选：添加配置说明",
                    height=80
                )

        # Options
        col_opt1, col_opt2 = st.columns(2)
        with col_opt1:
            set_active = st.checkbox("立即激活此配置", value=True)
        with col_opt2:
            set_default = st.checkbox("设为默认配置", value=False)

        # Submit button
        submitted = st.form_submit_button("💾 保存配置", use_container_width=True, type="primary")

        if submitted:
            if not config_name or not api_key or not api_url or not model_name or not provider:
                st.error("请填写所有必填字段（带*号）")
            else:
                config_data = {
                    "name": config_name,
                    "provider": provider,
                    "api_key": api_key,
                    "api_url": api_url,
                    "model_name": model_name,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "timeout": timeout,
                    "description": description,
                    "is_active": set_active,
                    "is_default": set_default
                }

                try:
                    response = requests.post(
                        f"{API_URL}/api/llm-configs",
                        json=config_data,
                        timeout=10
                    )

                    if response.status_code == 200:
                        st.success("✅ 配置创建成功！")
                        st.balloons()

                        # Auto test if activated
                        if set_active:
                            st.info("🧪 正在测试连接...")
                            config_id = response.json().get("id")
                            test_response = requests.post(
                                f"{API_URL}/api/llm-configs/{config_id}/test",
                                timeout=30
                            )
                            if test_response.status_code == 200:
                                test_result = test_response.json()
                                if test_result.get("success"):
                                    st.success("🎉 连接测试成功！配置已激活")
                                else:
                                    st.warning(f"⚠️ 配置已保存但连接测试失败: {test_result.get('message')}")
                    else:
                        st.error(f"创建失败: {response.text}")

                except Exception as e:
                    st.error(f"请求失败: {e}")

# Quick tips
st.divider()
st.caption("💡 **快速提示**: 创建配置后点击「测试」按钮验证连接，测试通过后才能正常使用")
