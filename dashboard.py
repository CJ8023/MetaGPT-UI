"""
MetaGPT Unified Dashboard - 支持工作区切换
"""
import streamlit as st
import subprocess
import os
import json
import threading
import time
from pathlib import Path
from datetime import datetime

# Page config
st.set_page_config(
    page_title="MetaGPT Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 8px 16px;
        border-radius: 4px;
    }
    .workspace-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 16px;
        border-radius: 8px;
        margin-bottom: 8px;
    }
    .workspace-active {
        background: linear-gradient(135deg, #00b09b 0%, #96c93d 100%);
        color: white;
        padding: 16px;
        border-radius: 8px;
        margin-bottom: 8px;
        border: 2px solid #fff;
    }
</style>
""", unsafe_allow_html=True)

# Constants
DEFAULT_WORKSPACE = r"C:\Users\Cc_cJ\Desktop\workspace"
CONFIG_FILE = r"C:\Users\Cc_cJ\Desktop\metagpt_ui\workspace_config.json"
VENV_PYTHON = r"C:\Users\Cc_cJ\Desktop\metagpt_env\Scripts\python.exe"

# Load/Save workspace config
def load_workspace_config():
    """Load workspace configuration from file."""
    default_config = {
        "workspaces": [
            {"name": "默认工作区", "path": DEFAULT_WORKSPACE, "is_default": True}
        ],
        "current_workspace": DEFAULT_WORKSPACE
    }
    
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # Ensure default workspace exists
                if not any(w["path"] == DEFAULT_WORKSPACE for w in config.get("workspaces", [])):
                    config["workspaces"].insert(0, {"name": "默认工作区", "path": DEFAULT_WORKSPACE, "is_default": True})
                return config
    except Exception as e:
        st.error(f"加载配置失败: {e}")
    
    return default_config

def save_workspace_config(config):
    """Save workspace configuration to file."""
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        st.error(f"保存配置失败: {e}")
        return False

# Initialize session state
if "workspace_config" not in st.session_state:
    st.session_state.workspace_config = load_workspace_config()
if "output_lines" not in st.session_state:
    st.session_state.output_lines = []
if "is_running" not in st.session_state:
    st.session_state.is_running = False
if "current_process" not in st.session_state:
    st.session_state.current_process = None

# Helper functions
def get_current_workspace():
    """Get current workspace path."""
    return st.session_state.workspace_config.get("current_workspace", DEFAULT_WORKSPACE)

def get_projects(workspace_path=None):
    """Get projects from specified or current workspace."""
    if workspace_path is None:
        workspace_path = get_current_workspace()
    
    if not os.path.exists(workspace_path):
        return []
    
    projects = []
    for item in os.listdir(workspace_path):
        full_path = os.path.join(workspace_path, item)
        if os.path.isdir(full_path):
            has_docs = os.path.exists(os.path.join(full_path, "docs"))
            has_resources = os.path.exists(os.path.join(full_path, "resources"))
            mtime = os.path.getmtime(full_path)
            projects.append({
                "name": item,
                "path": full_path,
                "has_docs": has_docs or has_resources,
                "mtime": mtime,
                "time_str": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            })
    return sorted(projects, key=lambda x: x["mtime"], reverse=True)

def read_file(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except:
        return None

def find_files(directory, extensions):
    files = []
    if os.path.exists(directory):
        for root, dirs, filenames in os.walk(directory):
            for f in filenames:
                if any(f.endswith(ext) for ext in extensions):
                    files.append(os.path.join(root, f))
    return files

def run_metagpt_process(idea, mode="software_company"):
    """Run MetaGPT in a subprocess and stream output."""
    workspace = get_current_workspace()
    
    if mode == "software_company":
        safe_idea = idea.replace("\\", "\\\\").replace('"', '\\"')
        code = (
            "import os\n"
            "os.chdir(r\'" + workspace + "\')\n"
            "from metagpt.software_company import generate_repo\n"
            f'repo = generate_repo("{safe_idea}")\n'
            "print(f\'\\n✅ Project generated at: {repo}\')\n"
        )
    else:  # data_interpreter
        safe_req = idea.replace("\\", "\\\\").replace('"', '\\"')
        code = (
            "import asyncio\n"
            "import os\n"
            "os.chdir(r\'" + workspace + "\')\n"
            "from metagpt.roles.di.data_interpreter import DataInterpreter\n"
            "async def main():\n"
            "    di = DataInterpreter()\n"
            f'    rsp = await di.run("{safe_req}")\n'
            "    print(f\'\\n✅ Analysis complete!\')\n"
            "    print(rsp)\n"
            "asyncio.run(main())\n"
        )
    
    st.session_state.output_lines = []
    st.session_state.is_running = True
    
    def run_process():
        try:
            process = subprocess.Popen(
                [VENV_PYTHON, "-c", code],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=workspace
            )
            st.session_state.current_process = process
            
            for line in process.stdout:
                if line.strip():
                    st.session_state.output_lines.append(line.strip())
            
            process.wait()
            st.session_state.output_lines.append(f"\nProcess exited with code: {process.returncode}")
        except Exception as e:
            st.session_state.output_lines.append(f"\nError: {str(e)}")
        finally:
            st.session_state.is_running = False
            st.session_state.current_process = None
    
    thread = threading.Thread(target=run_process)
    thread.daemon = True
    thread.start()

# ============================================================
# SIDEBAR - 工作区管理
# ============================================================
with st.sidebar:
    st.title("🤖 MetaGPT Dashboard")
    st.markdown("---")
    
    # Workspace selector
    st.subheader("📁 工作区管理")
    
    config = st.session_state.workspace_config
    current_ws = get_current_workspace()
    
    # Current workspace display
    current_ws_name = next(
        (w["name"] for w in config["workspaces"] if w["path"] == current_ws),
        "未知工作区"
    )
    
    st.markdown(f"**当前工作区:** {current_ws_name}")
    st.caption(f"`{current_ws}`")
    
    # Workspace selector
    workspace_options = {w["name"]: w["path"] for w in config["workspaces"]}
    selected_ws_name = st.selectbox(
        "切换工作区",
        list(workspace_options.keys()),
        index=list(workspace_options.values()).index(current_ws) if current_ws in workspace_options.values() else 0
    )
    
    if st.button("🔄 切换", type="primary"):
        new_ws_path = workspace_options[selected_ws_name]
        if os.path.exists(new_ws_path):
            config["current_workspace"] = new_ws_path
            save_workspace_config(config)
            st.rerun()
        else:
            st.error(f"工作区路径不存在: {new_ws_path}")
    
    st.markdown("---")
    
    # Add new workspace
    with st.expander("➕ 添加新工作区"):
        new_ws_name = st.text_input("工作区名称", placeholder="例如: 项目A")
        new_ws_path = st.text_input("工作区路径", placeholder="例如: D:\\projects\\workspace_a")
        
        if st.button("添加"):
            if new_ws_name and new_ws_path:
                # Normalize path
                new_ws_path = new_ws_path.replace("\\\\", "\\")
                
                # Check if path exists or create it
                if not os.path.exists(new_ws_path):
                    try:
                        os.makedirs(new_ws_path, exist_ok=True)
                        st.success(f"已创建工作区目录: {new_ws_path}")
                    except Exception as e:
                        st.error(f"创建目录失败: {e}")
                        st.stop()
                
                # Add to config
                if not any(w["path"] == new_ws_path for w in config["workspaces"]):
                    config["workspaces"].append({
                        "name": new_ws_name,
                        "path": new_ws_path,
                        "is_default": False
                    })
                    save_workspace_config(config)
                    st.success(f"已添加工作区: {new_ws_name}")
                    st.rerun()
                else:
                    st.warning("该工作区路径已存在")
            else:
                st.error("请填写工作区名称和路径")
    
    # Manage workspaces
    with st.expander("⚙️ 管理工作区"):
        for i, ws in enumerate(config["workspaces"]):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{ws['name']}**")
                st.caption(ws["path"][:50] + "..." if len(ws["path"]) > 50 else ws["path"])
            with col2:
                if not ws.get("is_default", False):
                    if st.button("🗑️", key=f"del_{i}"):
                        config["workspaces"].pop(i)
                        save_workspace_config(config)
                        st.rerun()
    
    st.markdown("---")
    
    # Navigation
    st.subheader("📑 导航")
    page = st.radio(
        "选择页面",
        ["🚀 运行 MetaGPT", "📊 项目浏览器", "📁 项目详情"]
    )
    
    st.markdown("---")
    st.markdown(f"**工作区:** `{current_ws}`")

# ============================================================
# PAGE: 运行 MetaGPT
# ============================================================
if page == "🚀 运行 MetaGPT":
    st.title("🚀 运行 MetaGPT")
    st.caption(f"当前工作区: `{get_current_workspace()}`")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        mode = st.selectbox(
            "选择模式",
            ["Software Company", "Data Interpreter"],
            format_func=lambda x: x
        )
        
        if mode == "Software Company":
            st.markdown("**Software Company**: 输入需求，AI 团队自动生成 PRD、架构、代码、测试")
            examples = [
                "Create a 2048 game",
                "Create a snake game",
                "Create a calculator",
                "Create a todo app with Flask",
                "Create a weather app with API"
            ]
        else:
            st.markdown("**Data Interpreter**: 数据分析、可视化、机器学习")
            examples = [
                "Run data analysis on sklearn Iris dataset, include a plot",
                "Train a model on sklearn Wine dataset, show accuracy",
                "Analyze Titanic dataset and show survival patterns"
            ]
        
        idea = st.text_area(
            "输入需求",
            value=examples[0] if examples else "",
            height=100,
            placeholder="描述你想要的项目..."
        )
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("🚀 开始运行", type="primary", disabled=st.session_state.is_running):
                if idea.strip():
                    mode_key = "software_company" if mode == "Software Company" else "data_interpreter"
                    run_metagpt_process(idea, mode_key)
                    st.rerun()
                else:
                    st.error("请输入需求")
        
        with col_btn2:
            if st.button("⏹ 停止", disabled=not st.session_state.is_running):
                if st.session_state.current_process:
                    st.session_state.current_process.terminate()
                    st.session_state.is_running = False
                    st.rerun()
    
    with col2:
        st.markdown("### 示例需求")
        for example in examples:
            if st.button(example, key=f"ex_{example[:20]}"):
                st.session_state.idea_input = example
                st.rerun()
    
    st.markdown("---")
    
    # Output area
    st.subheader("📺 实时输出")
    
    if st.session_state.is_running:
        st.info("⏳ 正在运行中...")
    
    if st.session_state.output_lines:
        output_text = "\n".join(st.session_state.output_lines[-100:])
        st.code(output_text, language=None)
        
        if st.session_state.is_running:
            time.sleep(2)
            st.rerun()
    else:
        st.info("等待运行...")

# ============================================================
# PAGE: 项目浏览器
# ============================================================
elif page == "📊 项目浏览器":
    st.title("📊 项目浏览器")
    st.caption(f"当前工作区: `{get_current_workspace()}`")
    
    projects = get_projects()
    
    if not projects:
        st.warning("当前工作区未找到项目，请先运行 MetaGPT 生成项目。")
    else:
        col1, col2 = st.columns([3, 1])
        with col1:
            search = st.text_input("🔍 搜索项目", "")
        with col2:
            show_all = st.checkbox("显示所有", value=False)
        
        filtered = projects
        if search:
            filtered = [p for p in projects if search.lower() in p["name"].lower()]
        if not show_all:
            filtered = [p for p in filtered if p["has_docs"]]
        
        st.markdown(f"**找到 {len(filtered)} 个项目**")
        
        for project in filtered[:20]:
            with st.expander(f"📁 {project['name']} - {project['time_str']}", expanded=False):
                st.markdown(f"**路径:** `{project['path']}`")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    total_files = sum(len(files) for _, _, files in os.walk(project["path"]))
                    st.metric("文件数", total_files)
                with col2:
                    has_prd = os.path.exists(os.path.join(project["path"], "resources", "prd"))
                    st.metric("PRD", "✅" if has_prd else "❌")
                with col3:
                    has_code = any(
                        f.endswith(".py") 
                        for _, _, files in os.walk(project["path"]) 
                        for f in files
                    )
                    st.metric("代码", "✅" if has_code else "❌")
                
                if st.button(f"查看详情", key=f"view_{project['name']}"):
                    st.session_state.selected_project = project["name"]
                    st.session_state.page = "📁 项目详情"
                    st.rerun()

# ============================================================
# PAGE: 项目详情
# ============================================================
elif page == "📁 项目详情":
    projects = get_projects()
    
    if not projects:
        st.warning("当前工作区未找到项目")
        st.stop()
    
    if "selected_project" in st.session_state:
        default_idx = next(
            (i for i, p in enumerate(projects) if p["name"] == st.session_state.selected_project),
            0
        )
    else:
        default_idx = 0
    
    selected_name = st.selectbox(
        "选择项目",
        [p["name"] for p in projects],
        index=default_idx
    )
    
    project = next(p for p in projects if p["name"] == selected_name)
    project_path = project["path"]
    
    st.title(f"📁 {selected_name}")
    st.caption(f"创建时间: {project['time_str']} | 工作区: `{get_current_workspace()}`")
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📄 PRD", "🏗️ 系统设计", "📋 任务分解", 
        "📊 图表", "💻 源代码", "🧪 测试"
    ])
    
    with tab1:
        st.subheader("📄 产品需求文档 (PRD)")
        prd_dir = os.path.join(project_path, "resources", "prd")
        prd_files = find_files(prd_dir, [".md", ".json"])
        
        if prd_files:
            for prd_file in prd_files:
                content = read_file(prd_file)
                if content:
                    if prd_file.endswith(".json"):
                        try:
                            st.json(json.loads(content))
                        except:
                            st.code(content, language="json")
                    else:
                        st.markdown(content)
        else:
            st.info("未找到 PRD 文档")
    
    with tab2:
        st.subheader("🏗️ 系统设计文档")
        sd_dir = os.path.join(project_path, "resources", "system_design")
        sd_files = find_files(sd_dir, [".md", ".json"])
        
        if sd_files:
            for sd_file in sd_files:
                content = read_file(sd_file)
                if content:
                    if sd_file.endswith(".json"):
                        try:
                            st.json(json.loads(content))
                        except:
                            st.code(content, language="json")
                    else:
                        st.markdown(content)
        else:
            st.info("未找到系统设计文档")
    
    with tab3:
        st.subheader("📋 任务分解")
        task_dir = os.path.join(project_path, "docs", "task")
        task_files = find_files(task_dir, [".json"])
        
        if task_files:
            for task_file in task_files:
                content = read_file(task_file)
                if content:
                    try:
                        st.json(json.loads(content))
                    except:
                        st.code(content, language="json")
        else:
            st.info("未找到任务分解文档")
    
    with tab4:
        st.subheader("📊 图表 (Mermaid)")
        
        ca_dir = os.path.join(project_path, "resources", "competitive_analysis")
        ca_files = find_files(ca_dir, [".mmd"])
        if ca_files:
            st.markdown("**竞品分析**")
            for ca_file in ca_files:
                content = read_file(ca_file)
                if content:
                    st.code(content, language="mermaid")
        
        seq_dir = os.path.join(project_path, "resources", "seq_flow")
        seq_files = find_files(seq_dir, [".mmd"])
        if seq_files:
            st.markdown("**时序图**")
            for seq_file in seq_files:
                content = read_file(seq_file)
                if content:
                    st.code(content, language="mermaid")
        
        api_dir = os.path.join(project_path, "resources", "data_api_design")
        api_files = find_files(api_dir, [".mmd"])
        if api_files:
            st.markdown("**数据 API 设计**")
            for api_file in api_files:
                content = read_file(api_file)
                if content:
                    st.code(content, language="mermaid")
        
        if not ca_files and not seq_files and not api_files:
            st.info("未找到图表文件")
        
        st.markdown("---")
        st.markdown("💡 **提示:** 可在 [Mermaid Live Editor](https://mermaid.live) 中渲染 .mmd 文件")
    
    with tab5:
        st.subheader("💻 源代码")
        
        src_dirs = []
        for item in os.listdir(project_path):
            full_path = os.path.join(project_path, item)
            if os.path.isdir(full_path) and item not in ["docs", "resources", "tests", "test_outputs", ".git"]:
                src_dirs.append((item, full_path))
        
        if src_dirs:
            for src_name, src_path in src_dirs:
                st.markdown(f"### 📁 {src_name}")
                
                py_files = find_files(src_path, [".py"])
                for py_file in py_files:
                    rel_path = os.path.relpath(py_file, project_path)
                    content = read_file(py_file)
                    if content:
                        with st.expander(f"📄 {rel_path}", expanded=False):
                            st.code(content, language="python")
                
                other_files = find_files(src_path, [".html", ".css", ".js", ".json", ".yaml", ".yml"])
                for other_file in other_files:
                    rel_path = os.path.relpath(other_file, project_path)
                    content = read_file(other_file)
                    if content:
                        with st.expander(f"📄 {rel_path}", expanded=False):
                            st.code(content)
        else:
            st.info("未找到源代码目录")
    
    with tab6:
        st.subheader("🧪 测试代码")
        
        test_dirs = [
            os.path.join(project_path, "tests"),
            os.path.join(project_path, "test_outputs")
        ]
        
        found_tests = False
        for test_dir in test_dirs:
            if os.path.exists(test_dir):
                test_files = find_files(test_dir, [".py", ".json", ".md"])
                if test_files:
                    found_tests = True
                    for test_file in test_files:
                        rel_path = os.path.relpath(test_file, project_path)
                        content = read_file(test_file)
                        if content:
                            with st.expander(f"📄 {rel_path}", expanded=False):
                                if test_file.endswith(".py"):
                                    st.code(content, language="python")
                                elif test_file.endswith(".json"):
                                    try:
                                        st.json(json.loads(content))
                                    except:
                                        st.code(content, language="json")
                                else:
                                    st.markdown(content)
        
        if not found_tests:
            st.info("未找到测试代码")
