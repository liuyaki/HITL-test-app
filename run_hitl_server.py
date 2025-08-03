import uvicorn
import asyncio
from mcp_server.mcp_server import mcp
from hitl_api import app
import threading


def run_mcp_server():
    """在单独线程中运行MCP服务器"""
    mcp.run(transport="http",
            host="127.0.0.1",
            port=8001,
            path="/mcp",
            log_level="debug")


def run_hitl_api():
    """运行HITL API服务器"""
    uvicorn.run(app, host="127.0.0.1", port=8002)


if __name__ == "__main__":
    # 启动MCP服务器
    mcp_thread = threading.Thread(target=run_mcp_server)
    mcp_thread.start()

    # 启动HITL API服务器
    run_hitl_api()
