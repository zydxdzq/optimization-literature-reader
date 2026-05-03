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

st.title("⚙️ 大模型配置管理")
st.markdown("配置和管理你的AI模型API，支持多种提供商")

# Initialize session state
if "show_create_form" not in st.session_state:
    st.session_state.show_create_form = False
if "editing_config" not in st.session_state:
    st.session_state.editing_config = None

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
tab_list, tab_create, tab_templates = st.tabs(["📋 配置列表", "➕ 新建配置", "📚 提供商模板"])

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

                            provider_emoji = {
                                "openai": "🤖",
                                "claude": "🧠",
                                "azure": "☁️",
                                "dashscope": "🎯",
                                "baidu": "🔍",
                                "zhipu": "🔮",
                                "deepseek": "🐋",
                                "ollama": "🦙",
                                "custom": "⚙️"
                            }.get(config['provider'], "⚙️")

                            st.caption(
                                f"{provider_emoji} {config['provider']} | "
                                f"模型: {config['model_name']} | "
                                f"更新: {config['updated_at'][:10]}"
                            )

                            # Test status
                            if config.get('last_test_status'):
                                test_icon = "✅" if config['last_test_status'] == 'success' else "❌"
                                st.caption(f"{test_icon} 上次测试: {config.get('last_test_message', 'Unknown')}")

                        with col_actions:
                            # Action buttons
                            btn_col1, btn_col2, btn_col3 = st.columns(3)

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

                            with btn_col3:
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

# Tab 2: Create New Configuration
with tab_create:
    st.subheader("创建新的模型配置")

    # Load provider templates
    try:
        response = requests.get(f"{API_URL}/api/llm-configs/providers", timeout=5)
        if response.status_code == 200:
            templates = response.json()
        else:
            templates = {}
    except:
        templates = {}

    with st.form("create_config_form"):
        col1, col2 = st.columns(2)

        with col1:
            # Basic info
            config_name = st.text_input(
                "配置名称",
                placeholder="例如：OpenAI-GPT4",
                help="给这个配置起个名字，方便识别"
            )

            provider = st.selectbox(
                "提供商",
                options=list(templates.keys()) if templates else ["openai", "claude", "custom"],
                format_func=lambda x: templates.get(x, {}).get("name", x) if templates else x,
                help="选择你的API提供商"
            )

            # Auto-fill template values if provider selected
            template = templates.get(provider, {}) if templates else {}
            default_url = template.get("api_url", "")

            api_url = st.text_input(
                "API地址",
                value=default_url,
                placeholder="https://api.openai.com/v1/chat/completions",
                help="API的基础URL"
            )

            api_key = st.text_input(
                "API密钥",
                type="password",
                placeholder="sk-...",
                help="你的API Key，会被安全存储"
            )

        with col2:
            # Model settings
            model_options = template.get("model_options", []) if templates else []

            if model_options:
                model_name = st.selectbox(
                    "模型名称",
                    options=model_options,
                    help="选择要使用的模型"
                )
            else:
                model_name = st.text_input(
                    "模型名称",
                    placeholder="gpt-4",
                    help="输入模型名称"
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
            if not config_name or not api_key or not api_url or not model_name:
                st.error("请填写所有必填字段")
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

# Tab 3: Provider Templates
with tab_templates:
    st.subheader("支持的提供商模板")

    try:
        response = requests.get(f"{API_URL}/api/llm-configs/providers", timeout=5)
        if response.status_code == 200:
            templates = response.json()

            for provider_key, template in templates.items():
                with st.expander(f"{template.get('name', provider_key)}"):
                    st.write(f"**Provider ID**: `{provider_key}`")
                    st.write(f"**默认API地址**: {template.get('api_url', 'N/A')}")

                    models = template.get('model_options', [])
                    if models:
                        st.write("**支持模型**:")
                        for model in models:
                            st.write(f"- {model}")
        else:
            st.error("获取模板失败")
    except Exception as e:
        st.error(f"连接失败: {e}")

    st.divider()

    st.markdown("""
    ### 获取API密钥

    - **OpenAI**: https://platform.openai.com/api-keys
    - **Claude (Anthropic)**: https://console.anthropic.com/
    - **Azure OpenAI**: https://azure.microsoft.com/zh-cn/services/cognitive-services/openai-service/
    - **阿里通义千问**: https://dashscope.aliyun.com/
    - **百度文心一言**: https://cloud.baidu.com/product/wenxinworkshop
    - **智谱AI**: https://open.bigmodel.cn/
    - **DeepSeek**: https://platform.deepseek.com/
    - **Ollama (本地)**: https://ollama.ai/

    ### 安全提示

    - API密钥仅存储在本地数据库中
    - 不会在日志或网络请求中泄露
    - 建议定期更换API密钥
    """)

# Quick tips
st.divider()
st.caption("💡 **快速提示**: 创建配置后点击「测试」按钮验证连接，测试通过后才能正常使用")
