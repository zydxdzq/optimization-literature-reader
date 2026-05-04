"""Document library page - Upload and manage papers."""

import streamlit as st
import requests
from datetime import datetime

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="文献库",
    page_icon="📚",
    layout="wide"
)

# Hide Streamlit menu
st.markdown("""<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}
</style>""", unsafe_allow_html=True)

st.title("📚 文献库")
st.markdown("上传、管理和预览你的学术文献")

# Upload section
st.header("📤 上传文献")

uploaded_file = st.file_uploader(
    "选择PDF论文（支持PDF, DOCX, TXT, MD格式）",
    type=['pdf', 'docx', 'txt', 'md'],
    accept_multiple_files=False
)

if uploaded_file:
    col1, col2 = st.columns([3, 1])

    with col1:
        st.write(f"**文件名**: {uploaded_file.name}")
        st.write(f"**大小**: {len(uploaded_file.getvalue()) / 1024:.1f} KB")

    with col2:
        if st.button("📥 确认上传", type="primary", use_container_width=True):
            with st.spinner("正在上传并解析..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    response = requests.post(f"{API_URL}/api/documents/upload", files=files)

                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"✅ 上传成功！文献ID: {result['id']}")
                        st.info(f"解析状态: {result['status']}")
                        st.rerun()
                    else:
                        st.error(f"上传失败: {response.text}")

                except Exception as e:
                    st.error(f"连接失败: {e}")

st.divider()

# Document list
st.header("📑 我的文献")

try:
    response = requests.get(f"{API_URL}/api/documents")

    if response.status_code == 200:
        data = response.json()
        documents = data.get("documents", [])
        total = data.get("total", 0)

        st.caption(f"共 {total} 篇文献")

        if documents:
            for doc in documents:
                with st.container():
                    col_info, col_action = st.columns([4, 1])

                    with col_info:
                        status_icon = "✅" if doc['status'] == 'completed' else "❌"

                        st.write(f"**{status_icon} {doc['filename']}**")
                        st.caption(
                            f"ID: {doc['id']} | "
                            f"大小: {doc['file_size'] / 1024:.1f} KB | "
                            f"上传: {doc['created_at'][:10]}"
                        )

                    with col_action:
                        if st.button("🗑️ 删除", key=f"del_{doc['id']}"):
                            try:
                                del_response = requests.delete(f"{API_URL}/api/documents/{doc['id']}")
                                if del_response.status_code == 200:
                                    st.success("已删除")
                                    st.rerun()
                                else:
                                    st.error("删除失败")
                            except Exception as e:
                                st.error(f"删除失败: {e}")

                    st.divider()
        else:
            st.info("暂无文献，请上传你的第一篇论文！")

    else:
        st.error(f"获取文献列表失败: {response.status_code}")

except requests.exceptions.ConnectionError:
    st.error("⚠️ 无法连接到后端服务器")
    st.info("请确保后端服务已启动: `cd web_app/backend && python main.py`")

except Exception as e:
    st.error(f"错误: {e}")
