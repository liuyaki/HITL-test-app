import asyncio
import websockets
import json
import requests
from typing import Dict, Any


class HITLClient:
    def __init__(self, websocket_url: str = "ws://localhost:8002/ws/hitl",
                 api_url: str = "http://localhost:8002"):
        self.websocket_url = websocket_url
        self.api_url = api_url

    async def listen_for_requests(self):
        """监听HITL请求"""
        async with websockets.connect(self.websocket_url) as websocket:
            print("连接到HITL WebSocket服务器...")

            while True:
                try:
                    message = await websocket.recv()
                    data = json.loads(message)

                    if data["type"] == "hitl_request":
                        await self.handle_hitl_request(data["data"])

                except Exception as e:
                    print(f"WebSocket错误: {e}")
                    break

    async def handle_hitl_request(self, request_data: Dict[str, Any]):
        """处理HITL请求"""
        print(f"\n=== 新的HITL请求 ===")
        print(f"工具调用ID: {request_data['toolcall_id']}")
        print(f"函数名: {request_data['function_name']}")
        print(
            f"参数: {json.dumps(request_data['parameters'], indent=2, ensure_ascii=False)}")

        # 这里可以实现你的前端UI逻辑
        # 例如：显示对话框让用户审批

        # 等待用户输入
        user_input = input("请输入审批结果（approved/rejected）：")
        if user_input == "approved":
            await self.approve_request(
                request_data['toolcall_id'],
                "approved",
                request_data['parameters']
            )
        elif user_input == "rejected":
            await self.approve_request(
                request_data['toolcall_id'],
                "rejected",
                request_data['parameters']
            )

        # # 示例：自动审批（实际应用中应该等待用户输入）
        # await self.approve_request(
        #     request_data['toolcall_id'],
        #     "approved",
        #     request_data['parameters']
        # )

    async def approve_request(self, toolcall_id: str, status: str,
                              modified_params: Dict[str, Any] = None):
        """审批HITL请求"""
        url = f"{self.api_url}/api/hitl/approve"

        payload = {
            "toolcall_id": toolcall_id,
            "status": status,
            "modified_params": modified_params,
            "user_comment": "自动审批"
        }

        response = requests.post(url, json=payload)
        if response.status_code == 200:
            print(f"请求 {status} 成功")
        else:
            print(f"审批失败: {response.text}")

# 使用示例


async def main():
    client = HITLClient()
    await client.listen_for_requests()

if __name__ == "__main__":
    asyncio.run(main())
