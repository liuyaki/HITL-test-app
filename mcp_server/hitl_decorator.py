import asyncio
import json
import uuid
from typing import Dict, Any, Optional, Callable
from functools import wraps
import websockets
from fastapi import FastAPI, WebSocket
from pydantic import BaseModel
import threading
import time


class HITLRequest(BaseModel):
    toolcall_id: str
    function_name: str
    parameters: Dict[str, Any]
    status: str = "pending"  # pending, approved, rejected, cancelled
    modified_params: Optional[Dict[str, Any]] = None
    user_comment: Optional[str] = None


class HITLManager:
    def __init__(self):
        self.pending_requests: Dict[str, asyncio.Event] = {}
        self.request_data: Dict[str, HITLRequest] = {}
        self.websocket_connections = set()
        self.timeout = 300  # 5分钟超时

    async def create_hitl_request(self, function_name: str, parameters: Dict[str, Any]) -> str:
        """创建HITL请求"""
        toolcall_id = str(uuid.uuid4())

        request = HITLRequest(
            toolcall_id=toolcall_id,
            function_name=function_name,
            parameters=parameters
        )

        self.request_data[toolcall_id] = request
        self.pending_requests[toolcall_id] = asyncio.Event()

        # 通知前端
        await self.notify_frontend(request)

        return toolcall_id

    async def wait_for_approval(self, toolcall_id: str) -> Optional[Dict[str, Any]]:
        """等待人工审批"""
        if toolcall_id not in self.pending_requests:
            raise ValueError(f"Invalid toolcall_id: {toolcall_id}")

        event = self.pending_requests[toolcall_id]

        try:
            # 等待审批或超时
            await asyncio.wait_for(event.wait(), timeout=self.timeout)

            request = self.request_data[toolcall_id]
            if request.status == "approved":
                return request.modified_params or request.parameters
            elif request.status == "rejected":
                raise Exception("HITL request rejected by user")
            elif request.status == "cancelled":
                raise Exception("HITL request cancelled")
            else:
                raise Exception("Unknown HITL status")

        except asyncio.TimeoutError:
            # 清理资源
            self.cleanup_request(toolcall_id)
            raise Exception("HITL request timeout")

    async def notify_frontend(self, request: HITLRequest):
        """通知前端新的HITL请求"""
        message = {
            "type": "hitl_request",
            "data": request.dict()
        }

        # 发送给所有连接的WebSocket客户端
        disconnected = set()
        for websocket in self.websocket_connections:
            try:
                await websocket.send_text(json.dumps(message))
            except:
                disconnected.add(websocket)

        # 清理断开的连接
        self.websocket_connections -= disconnected

    def cleanup_request(self, toolcall_id: str):
        """清理请求资源"""
        self.pending_requests.pop(toolcall_id, None)
        self.request_data.pop(toolcall_id, None)


# 全局HITL管理器
hitl_manager = HITLManager()


def HITLtool(timeout: int = 300):
    """HITL工具装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 获取函数名和参数
            function_name = func.__name__
            parameters = kwargs.copy()

            # 创建HITL请求
            toolcall_id = await hitl_manager.create_hitl_request(function_name, parameters)

            try:
                # 等待人工审批
                approved_params = await hitl_manager.wait_for_approval(toolcall_id)

                # 使用审批后的参数执行函数
                return await func(**approved_params)

            finally:
                # 清理资源
                hitl_manager.cleanup_request(toolcall_id)

        return wrapper
    return decorator
