"""MetaGPT Web UI with Chainlit - With real-time streaming."""
import asyncio
import subprocess
import logging
from pathlib import Path

import chainlit as cl

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_metagpt_stream(idea: str):
    """Run MetaGPT with real-time output streaming."""
    venv_python = r"C:\Users\Cc_cJ\Desktop\metagpt_env\Scripts\python.exe"
    safe_idea = idea.replace("\\", "\\\\").replace('"', '\\"')
    
    code = (
        "from metagpt.software_company import generate_repo\n"
        f'repo = generate_repo("{safe_idea}")\n'
        "print(f'Project generated at: {repo}')\n"
    )
    
    process = await asyncio.create_subprocess_exec(
        venv_python, "-c", code,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(Path.home() / "Desktop")
    )
    
    output_lines = []
    msg = cl.Message(content="")
    
    async for line in process.stdout:
        decoded = line.decode("utf-8", errors="replace").strip()
        if decoded:
            output_lines.append(decoded)
            if len(output_lines) % 3 == 0:
                msg.content = "\n".join(output_lines[-30:])
                await msg.update()
    
    await process.wait()
    msg.content = "\n".join(output_lines[-50:])
    await msg.update()
    
    return process.returncode


async def run_data_interpreter_stream(requirement: str):
    """Run Data Interpreter with real-time output streaming."""
    venv_python = r"C:\Users\Cc_cJ\Desktop\metagpt_env\Scripts\python.exe"
    safe_req = requirement.replace("\\", "\\\\").replace('"', '\\"')
    
    code = (
        "import asyncio\n"
        "from metagpt.roles.di.data_interpreter import DataInterpreter\n"
        "async def main():\n"
        "    di = DataInterpreter()\n"
        f'    rsp = await di.run("{safe_req}")\n'
        "    print(rsp)\n"
        "asyncio.run(main())\n"
    )
    
    process = await asyncio.create_subprocess_exec(
        venv_python, "-c", code,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(Path.home() / "Desktop")
    )
    
    output_lines = []
    msg = cl.Message(content="")
    
    async for line in process.stdout:
        decoded = line.decode("utf-8", errors="replace").strip()
        if decoded:
            output_lines.append(decoded)
            if len(output_lines) % 3 == 0:
                msg.content = "\n".join(output_lines[-30:])
                await msg.update()
    
    await process.wait()
    msg.content = "\n".join(output_lines[-50:])
    await msg.update()
    
    return process.returncode


@cl.set_chat_profiles
async def chat_profiles():
    return [
        cl.ChatProfile(
            name="Software Company",
            markdown_description="输入需求，AI 团队自动生成 PRD、架构、代码、测试",
            starters=[
                cl.Starter(label="2048 Game", message="Create a 2048 game"),
                cl.Starter(label="Snake Game", message="Create a snake game"),
                cl.Starter(label="Calculator", message="Create a calculator"),
                cl.Starter(label="Todo App", message="Create a todo app with Flask"),
            ],
        ),
        cl.ChatProfile(
            name="Data Interpreter",
            markdown_description="数据分析、可视化、机器学习",
            starters=[
                cl.Starter(label="Iris Analysis", message="Run data analysis on sklearn Iris dataset, include a plot"),
                cl.Starter(label="Wine Classification", message="Train a model on sklearn Wine dataset, show accuracy"),
            ],
        ),
    ]


@cl.on_message
async def on_message(message: cl.Message):
    profile = cl.user_session.get("chat_profile")
    idea = message.content
    
    logger.info(f"Received: {idea[:50]}... Profile: {profile}")
    
    if profile == "Software Company":
        await cl.Message(content="Starting MetaGPT Software Company...").send()
        try:
            returncode = await run_metagpt_stream(idea)
            if returncode == 0:
                await cl.Message(content="Done! Visit http://localhost:8501 to view documents and code.").send()
            else:
                await cl.Message(content=f"Process exited with code: {returncode}").send()
        except Exception as e:
            logger.exception(f"Error: {e}")
            await cl.Message(content=f"Error: {str(e)}").send()
    
    elif profile == "Data Interpreter":
        await cl.Message(content="Starting Data Interpreter...").send()
        try:
            returncode = await run_data_interpreter_stream(idea)
            if returncode == 0:
                await cl.Message(content="Analysis complete!").send()
            else:
                await cl.Message(content=f"Process exited with code: {returncode}").send()
        except Exception as e:
            logger.exception(f"Error: {e}")
            await cl.Message(content=f"Error: {str(e)}").send()
    
    else:
        await cl.Message(content="Please select a Chat Profile first.").send()
