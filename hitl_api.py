from fastapi import FastAPI, WebSocket, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import json
from mcp_server.hitl_decorator import hitl_manager

app = FastAPI(title="HITL API")


class ApprovalRequest(BaseModel):
    toolcall_id: str
    status: str  # approved, rejected, cancelled
    modified_params: Optional[Dict[str, Any]] = None
    user_comment: Optional[str] = None


@app.websocket("/ws/hitl")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    hitl_manager.websocket_connections.add(websocket)

    try:
        while True:
            # 保持连接活跃
            await websocket.receive_text()
    except:
        pass
    finally:
        hitl_manager.websocket_connections.discard(websocket)


@app.post("/api/hitl/approve")
async def approve_hitl_request(request: ApprovalRequest):
    """审批HITL请求"""
    if request.toolcall_id not in hitl_manager.request_data:
        raise HTTPException(status_code=404, detail="Request not found")

    # 更新请求状态
    hitl_request = hitl_manager.request_data[request.toolcall_id]
    hitl_request.status = request.status
    hitl_request.modified_params = request.modified_params
    hitl_request.user_comment = request.user_comment

    # 通知等待的线程
    event = hitl_manager.pending_requests.get(request.toolcall_id)
    if event:
        event.set()

    return {"status": "success", "message": f"Request {request.status}"}


@app.get("/api/hitl/requests")
async def get_pending_requests():
    """获取所有待处理的HITL请求"""
    return {
        "pending_requests": [
            request.dict() for request in hitl_manager.request_data.values()
            if request.status == "pending"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002, reload=True)
