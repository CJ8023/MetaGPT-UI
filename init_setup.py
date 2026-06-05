"""Chainlit environment setup for MetaGPT."""
import asyncio
from pathlib import Path

import chainlit as cl
from metagpt.environment.base_env import Environment
from metagpt.logs import set_llm_stream_logfunc


class ChainlitEnv(Environment):
    """Custom environment that streams messages to Chainlit UI."""

    async def run(self, *args, **kwargs):
        set_llm_stream_logfunc(cl.Message.send_token)
        return await super().run(*args, **kwargs)
