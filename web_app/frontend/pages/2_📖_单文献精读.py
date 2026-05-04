"""Single document deep reading page - First Act of the demo."""

import streamlit as st
import requests
import json
from datetime import datetime

# API configuration
API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="单文献精读",
    page_icon="📖",
    layout="wide"
)

# Hide Streamlit menu
st.markdown("""<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}
</style>""", unsafe_allow_html=True)

st.title("📖 单文献精读")
st.markdown("上传PDF论文，AI自动深度解析研究内容、方法、创新点")

# Initialize session state
if "current_document" not in st.session_state:
    st.session_state.current_document = None
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Sidebar - Document selection
st.sidebar.header("📚 文献选择")

try:
    response = requests.get(f"{API_URL}/api/documents")
    if response.status_code == 200:
        documents = response.json().get("documents", [])

        if documents:
            doc_options = {f"{d['filename']} (ID: {d['id']})": d for d in documents}
            selected = st.sidebar.selectbox(
                "选择要精读的文献",
                options=list(doc_options.keys()),
                index=0 if doc_options else None
            )

            if selected:
                st.session_state.current_document = doc_options[selected]
        else:
            st.sidebar.info("暂无文献，请先上传")
            st.info("👈 请先在「文献库」页面上传PDF论文")

except Exception as e:
    st.sidebar.error(f"连接服务器失败: {e}")
    st.error("⚠️ 无法连接到后端服务器，请确保服务已启动")

# Main content area
doc = st.session_state.current_document

if doc:
    col1, col2 = st.columns([0.8, 2.2])

    with col1:
        st.markdown("**📄 文献**")
        st.markdown(f"<div style='text-align: justify; font-size: 0.85em; line-height: 1.4;'>{doc['filename']}</div>", unsafe_allow_html=True)
        st.markdown(f"<small>{doc['file_size'] / 1024:.1f} KB · {doc['created_at'][:10]}</small>", unsafe_allow_html=True)
        st.markdown(f"<small>{'✅ 已解析' if doc['status'] == 'completed' else '❌ ' + doc['status']}</small>", unsafe_allow_html=True)

        # Analysis dimensions selection
        st.markdown("**🔧 分析维度**")

        with st.expander("自定义", expanded=True):
            st.markdown("<small>**基础**</small>", unsafe_allow_html=True)
            basic_info = st.checkbox("📋 文献信息", value=True, key="basic_info")
            abstract = st.checkbox("📝 摘要", value=True, key="abstract")
            innovations = st.checkbox("💡 创新点", value=True, key="innovations")
            summary = st.checkbox("💬 核心总结", value=True, key="summary")

            st.markdown("<small>**核心**</small>", unsafe_allow_html=True)
            problem_def = st.checkbox("🎯 问题定义", value=True, key="problem_def")
            math_model = st.checkbox("📐 数学模型", value=True, key="math_model")
            methodology = st.checkbox("🔬 方法论", value=True, key="methodology")
            experiments = st.checkbox("📊 实验", value=True, key="experiments")
            critical = st.checkbox("⚖️ 批判评价", value=False, key="critical")

            st.markdown("<small>**综述**</small>", unsafe_allow_html=True)
            review_scope = st.checkbox("📚 综述范围", value=False, key="review_scope")
            classification = st.checkbox("🗂️ 分类框架", value=False, key="classification")
            trends = st.checkbox("📈 趋势", value=False, key="trends")

        # Build analysis types list based on selections
        selected_types = []
        if basic_info:
            selected_types.extend(["basic_info", "citation"])
        if abstract:
            selected_types.append("abstract_translation")
        if innovations:
            selected_types.append("innovations")
        if summary:
            selected_types.append("core_summary")
        if problem_def:
            selected_types.append("problem_definition")
        if math_model:
            selected_types.append("mathematical_model")
        if methodology:
            selected_types.append("methodology")
        if experiments:
            selected_types.append("experiments")
        if critical:
            selected_types.append("critical_evaluation")
        if review_scope:
            selected_types.append("review_scope")
        if classification:
            selected_types.append("classification")
        if trends:
            selected_types.append("trends")

        # Analysis button
        st.divider()

        if st.button("🔍 开始深度分析", type="primary", use_container_width=True):
            with st.spinner("正在深度分析文献，请稍候..."):
                try:
                    response = requests.post(
                        f"{API_URL}/api/analysis/single/{doc['id']}",
                        json={
                            "document_id": doc['id'],
                            "analysis_types": selected_types if selected_types else ["summary", "methodology", "contributions", "limitations"],
                            "language": "zh"
                        }
                    )

                    if response.status_code == 200:
                        result = response.json()
                        st.session_state.analysis_result = result
                        st.success("✅ 分析完成！")
                        st.rerun()
                    else:
                        st.error(f"分析失败: {response.text}")

                except Exception as e:
                    st.error(f"请求失败: {e}")

        # Check for existing analysis
        try:
            response = requests.get(f"{API_URL}/api/analysis/document/{doc['id']}/latest")
            if response.status_code == 200 and not st.session_state.analysis_result:
                st.session_state.analysis_result = response.json()
        except:
            pass

    with col2:
        # Display analysis results
        analysis = st.session_state.analysis_result

        if analysis and analysis.get("status") == "completed":
            result = analysis.get("analysis_result", {})
            basic_info = result.get("basic_info", {})
            paper_type = basic_info.get("paper_type", "research")

            # Debug: show all available keys
            with st.expander("🔍 查看完整分析数据结构（调试）"):
                st.json(result)

            # Tabs for different sections
            tabs = st.tabs([
                "📋 概览",
                "🎯 核心问题",
                "🔬 方法论",
                "📊 实验",
                "💬 问答"
            ])

            with tabs[0]:
                st.markdown("### 基本信息")

                # Citation format
                citation = basic_info.get("citation_format", "未识别")
                st.info(f"**引用格式**: {citation}")

                # Core summary
                core_summary = result.get("core_summary", "")
                if core_summary:
                    st.markdown("### 一句话总结")
                    st.success(f"💡 {core_summary}")

                # Abstract translation
                abstract = result.get("abstract_translation", "")
                if abstract:
                    st.markdown("### 摘要翻译")
                    st.write(abstract)

                # Innovations
                innovations = result.get("innovations", [])
                if innovations:
                    st.markdown("### 创新点与贡献")
                    for i, innovation in enumerate(innovations, 1):
                        st.write(f"{i}. {innovation}")

            with tabs[1]:
                if paper_type == "research":
                    problem_def = result.get("problem_definition", {})

                    st.markdown("### 核心问题定义")

                    # 场景描述
                    scene = problem_def.get("scene_description", "")
                    if scene:
                        st.markdown("**研究场景**")
                        st.info(scene)

                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.write("**问题类型**:")
                        st.info(problem_def.get("problem_type", "未提及"))

                        st.write("**与标准问题差异**:")
                        st.write(problem_def.get("differences_from_standard", "未提及"))

                        st.write("**优化目标**:")
                        objectives = problem_def.get("objectives", [])
                        if objectives:
                            for obj in objectives:
                                st.write(f"- {obj}")

                    with col_b:
                        st.write("**构建的模型**:")
                        st.info(problem_def.get("model_type", "未提及"))

                        characteristics = problem_def.get("characteristics", [])
                        if characteristics:
                            st.write("**问题特点**:")
                            for c in characteristics:
                                st.write(f"- {c}")

                        assumptions = problem_def.get("assumptions", [])
                        if assumptions:
                            st.write("**基本假设**:")
                            for a in assumptions:
                                st.write(f"- {a}")

                    # Constraints and variables
                    with st.expander("查看约束条件与决策变量"):
                        constraints = problem_def.get("constraints", [])
                        if constraints:
                            st.write("**关键约束**:")
                            for c in constraints:
                                st.write(f"- {c}")

                        variables = problem_def.get("decision_variables", [])
                        if variables:
                            st.write("**决策变量**:")
                            for v in variables:
                                st.write(f"- {v}")

                    # 数学模型展示
                    math_model = result.get("mathematical_model", {})
                    if math_model:
                        st.markdown("### 数学模型")

                        model_type = math_model.get("model_type", "")
                        if model_type:
                            st.write(f"**模型类型**: {model_type}")

                        var_defs = math_model.get("variable_definitions", "")
                        if var_defs:
                            with st.expander("决策变量定义"):
                                st.write(var_defs)

                        obj_func = math_model.get("objective_function", "")
                        if obj_func:
                            with st.expander("目标函数"):
                                st.write(obj_func)

                        constraints_std = math_model.get("constraints_standardized", "")
                        if constraints_std:
                            with st.expander("约束条件标准化表达"):
                                st.write(constraints_std)

                else:  # Review paper
                    scope = result.get("scope", {})
                    st.markdown("### 综述范围")
                    st.write(f"**时间跨度**: {scope.get('time_span', '未提及')}")
                    st.write(f"**涵盖领域**: {', '.join(scope.get('covered_areas', []))}")
                    st.write(f"**文献来源**: {scope.get('sources', '未提及')}")
                    st.write(f"**综述目的**: {scope.get('purpose', '未提及')}")

                    classification = result.get("classification", {})
                    st.markdown("### 主要分类")
                    dimensions = classification.get('dimensions', [])
                    if dimensions:
                        st.write("**分类维度**:")
                        for d in dimensions:
                            st.write(f"- {d}")
                    st.write(classification.get('summary', '未提及'))

                    trends = result.get("trends", [])
                    if trends:
                        st.markdown("### 核心观点与发展趋势")
                        for trend in trends:
                            st.write(f"- {trend}")

                    # 综述批判性评价
                    critical_review = result.get("critical_evaluation_review", {})
                    if critical_review:
                        st.markdown("### 批判性评价")
                        st.write(f"**深度与广度**: {critical_review.get('depth_breadth', '未提及')}")
                        st.write(f"**组织逻辑**: {critical_review.get('organization', '未提及')}")
                        st.write(f"**价值与不足**: {critical_review.get('value_limitations', '未提及')}")

            with tabs[2]:
                if paper_type == "research":
                    methodology = result.get("methodology", {})

                    st.markdown("### 方法论与算法")

                    col_c, col_d = st.columns(2)
                    with col_c:
                        st.write("**算法名称**:")
                        st.info(methodology.get("algorithm_name", "未提及"))

                    with col_d:
                        st.write("**算法类别**:")
                        st.info(methodology.get("category", "未提及"))

                    # Core innovation
                    innovation = methodology.get("core_innovation", "")
                    if innovation:
                        st.markdown("### 核心创新点")
                        st.success(innovation)

                    # Technical details
                    tech_details = methodology.get("technical_details", {})
                    if tech_details:
                        with st.expander("技术细节"):
                            # 编码方案
                            encoding = tech_details.get("encoding", "")
                            if encoding:
                                st.write(f"**编码/解码方案**: {encoding}")

                            # 算子设计
                            operators = tech_details.get("operators", "")
                            if operators:
                                st.write(f"**算子设计**: {operators}")

                            # 选择策略
                            selection = tech_details.get("selection", "")
                            if selection:
                                st.write(f"**选择策略**: {selection}")

                            # 约束处理
                            constraint_handling = tech_details.get("constraint_handling", "")
                            if constraint_handling:
                                st.write(f"**约束处理**: {constraint_handling}")

                            # 强化学习相关
                            state_space = tech_details.get("state_space", "")
                            if state_space:
                                st.write(f"**状态空间**: {state_space}")

                            action_space = tech_details.get("action_space", "")
                            if action_space:
                                st.write(f"**动作空间**: {action_space}")

                            reward_function = tech_details.get("reward_function", "")
                            if reward_function:
                                st.write(f"**奖励函数**: {reward_function}")

                            # 精确求解相关
                            solver = tech_details.get("solver", "")
                            if solver:
                                st.write(f"**求解器设置**: {solver}")

                            # 启发式相关
                            heuristic_rule = tech_details.get("heuristic_rule", "")
                            if heuristic_rule:
                                st.write(f"**启发式规则**: {heuristic_rule}")

                    # Workflow
                    workflow = methodology.get("workflow", "")
                    if workflow:
                        st.markdown("### 算法流程")
                        st.write(workflow)

                    # Complexity
                    complexity = methodology.get("complexity", "")
                    if complexity:
                        st.markdown("### 算法复杂度")
                        st.write(complexity)

                else:
                    trends = result.get("trends", [])
                    if trends:
                        st.markdown("### 发展趋势")
                        for trend in trends:
                            st.write(f"- {trend}")

            with tabs[3]:
                if paper_type == "research":
                    experiments = result.get("experiments", {})

                    st.markdown("### 实验设计")

                    # 基准算例
                    benchmarks = experiments.get("benchmarks", "")
                    if benchmarks:
                        st.markdown("**基准算例**")
                        st.info(benchmarks)

                    col_e, col_f = st.columns(2)
                    with col_e:
                        # Comparison methods
                        comparison = experiments.get("comparison_methods", [])
                        if comparison:
                            st.write("**对比方法**:")
                            for method in comparison:
                                st.write(f"- {method}")

                    with col_f:
                        # Metrics
                        metrics = experiments.get("metrics", [])
                        if metrics:
                            st.write("**评估指标**:")
                            for metric in metrics:
                                st.write(f"- {metric}")

                    # Sensitivity analysis
                    sensitivity = experiments.get("sensitivity_analysis", "")
                    if sensitivity:
                        with st.expander("灵敏度分析"):
                            st.write(sensitivity)

                    # Core conclusions
                    conclusions = experiments.get("conclusions", "")
                    if conclusions:
                        st.markdown("### 核心结论")
                        st.success(conclusions)

                # Critical evaluation
                critical = result.get("critical_evaluation", {})
                if critical:
                    st.markdown("### 批判性评价")

                    contribution = critical.get("theoretical_contribution", "")
                    if contribution:
                        st.write(f"**理论贡献**: {contribution}")

                    scalability = critical.get("scalability", "")
                    if scalability:
                        st.write(f"**可扩展性**: {scalability}")

                    limitations = critical.get("limitations", [])
                    if limitations:
                        st.write("**潜在局限**:")
                        for lim in limitations:
                            st.write(f"- {lim}")

            with tabs[4]:
                st.markdown("### 💬 与论文对话")
                st.caption("针对这篇论文的任何细节提问，AI将基于原文回答")

                # Chat interface
                question = st.text_input(
                    "输入你的问题",
                    placeholder="例如：这篇论文的局限性是什么？实验使用了哪些数据集？"
                )

                col_btn1, col_btn2 = st.columns([1, 4])
                with col_btn1:
                    if st.button("🚀 提问", type="primary"):
                        if question:
                            with st.spinner("思考中..."):
                                try:
                                    response = requests.post(
                                        f"{API_URL}/api/analysis/chat/document/{doc['id']}",
                                        json={
                                            "document_id": doc['id'],
                                            "question": question,
                                            "strictness": 0.8
                                        }
                                    )

                                    if response.status_code == 200:
                                        answer = response.json()
                                        st.session_state.chat_history.append({
                                            "question": question,
                                            "answer": answer.get("answer", ""),
                                            "timestamp": datetime.now().strftime("%H:%M:%S")
                                        })
                                    else:
                                        st.error(f"请求失败: {response.text}")

                                except Exception as e:
                                    st.error(f"连接失败: {e}")

                # Display chat history
                if st.session_state.chat_history:
                    st.divider()
                    for chat in reversed(st.session_state.chat_history):
                        with st.container():
                            st.write(f"**🙋 你问** ({chat['timestamp']}):")
                            st.info(chat['question'])
                            st.write("**🤖 AI回答**:")
                            st.success(chat['answer'])
                            st.divider()

                if st.button("🗑️ 清空对话"):
                    st.session_state.chat_history = []
                    st.rerun()

        elif analysis and analysis.get("status") == "processing":
            st.info("⏳ 分析进行中，请稍候...")
            st.progress(50)

        elif analysis and analysis.get("status") == "error":
            st.error(f"❌ 分析失败: {analysis.get('error_message', '未知错误')}")

        else:
            st.info("👈 点击「开始深度分析」按钮，AI将自动解析这篇论文")

else:
    st.info("👈 请先在左侧选择或上传一篇文献")
