from fastmcp.client.logging import LogMessage
from fastmcp import Client
import requests
import json
import asyncio
from typing import Dict, Any, Optional
from fastmcp import FastMCP
from mcp_server.hitl_decorator import HITLtool


class WeatherTool:
    """天气查询工具"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初始化天气工具

        Args:
            api_key: 天气API密钥，如果不提供则使用免费API
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5/weather" if api_key else "https://wttr.in"

    def get_weather(self, location: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        获取指定地点和日期的天气信息

        Args:
            location: 地点名称（城市名或坐标）
            date: 日期，格式为YYYY-MM-DD，默认为今天

        Returns:
            天气信息字典
        """
        # 返回固定的静态天气数据
        weather_data = {
            "北京": {
                "temperature": "15°C",
                "feels_like": "12°C",
                "humidity": "65%",
                "description": "多云",
                "wind_speed": "12 km/h",
                "pressure": "1013 hPa",
                "visibility": "10 km"
            },
            "上海": {
                "temperature": "18°C",
                "feels_like": "16°C",
                "humidity": "70%",
                "description": "小雨",
                "wind_speed": "8 km/h",
                "pressure": "1015 hPa",
                "visibility": "8 km"
            },
            "广州": {
                "temperature": "25°C",
                "feels_like": "28°C",
                "humidity": "80%",
                "description": "晴天",
                "wind_speed": "5 km/h",
                "pressure": "1010 hPa",
                "visibility": "15 km"
            },
            "深圳": {
                "temperature": "26°C",
                "feels_like": "29°C",
                "humidity": "75%",
                "description": "晴天",
                "wind_speed": "6 km/h",
                "pressure": "1012 hPa",
                "visibility": "12 km"
            },
            "杭州": {
                "temperature": "16°C",
                "feels_like": "14°C",
                "humidity": "68%",
                "description": "阴天",
                "wind_speed": "10 km/h",
                "pressure": "1014 hPa",
                "visibility": "9 km"
            },
            "南京": {
                "temperature": "14°C",
                "feels_like": "11°C",
                "humidity": "72%",
                "description": "小雨",
                "wind_speed": "15 km/h",
                "pressure": "1016 hPa",
                "visibility": "6 km"
            },
            "成都": {
                "temperature": "12°C",
                "feels_like": "10°C",
                "humidity": "78%",
                "description": "雾",
                "wind_speed": "3 km/h",
                "pressure": "1018 hPa",
                "visibility": "4 km"
            },
            "武汉": {
                "temperature": "17°C",
                "feels_like": "15°C",
                "humidity": "70%",
                "description": "多云",
                "wind_speed": "9 km/h",
                "pressure": "1013 hPa",
                "visibility": "11 km"
            },
            "西安": {
                "temperature": "10°C",
                "feels_like": "8°C",
                "humidity": "65%",
                "description": "晴天",
                "wind_speed": "12 km/h",
                "pressure": "1020 hPa",
                "visibility": "15 km"
            },
            "天津": {
                "temperature": "13°C",
                "feels_like": "10°C",
                "humidity": "60%",
                "description": "多云",
                "wind_speed": "14 km/h",
                "pressure": "1017 hPa",
                "visibility": "13 km"
            }
        }

        # 获取指定城市的天气数据，如果没有则返回默认数据
        city_weather = weather_data.get(location, {
            "temperature": "20°C",
            "feels_like": "18°C",
            "humidity": "65%",
            "description": "多云",
            "wind_speed": "10 km/h",
            "pressure": "1013 hPa",
            "visibility": "10 km"
        })

        return {
            "location": location,
            "date": date or "今天",
            **city_weather
        }

    def _get_weather_with_api(self, location: str, date: Optional[str] = None) -> Dict[str, Any]:
        """使用OpenWeatherMap API获取天气（保留但不使用）"""
        # 这个方法保留但不使用，直接调用静态数据
        return self.get_weather(location, date)

    def _get_weather_free(self, location: str, date: Optional[str] = None) -> Dict[str, Any]:
        """使用免费API获取天气（保留但不使用）"""
        # 这个方法保留但不使用，直接调用静态数据
        return self.get_weather(location, date)


# MCP工具函数
def get_weather_tool(location: str, date: str = None) -> Dict[str, Any]:
    """
    MCP工具：获取指定地点和日期的天气信息

    Args:
        location: 地点名称（如：北京、上海、广州等）
        date: 日期，格式为YYYY-MM-DD（可选，默认为今天）

    Returns:
        天气信息字典
    """
    tool = WeatherTool()
    return tool.get_weather(location, date)


async def log_handler(message: LogMessage):
    print(f"Server log: {message.data}")


async def progress_handler(progress: float, total: float | None, message: str | None):
    print(f"Progress: {progress}/{total} - {message}")


async def sampling_handler(messages, params, context):
    # Integrate with your LLM service here
    return "Generated response"


# Create an MCP server
mcp = FastMCP()

# 修改现有的天气工具为HITL版本


@mcp.tool()
@HITLtool(timeout=300)
async def get_weather_hitl(location: str, date: str = None) -> str:
    """
    获取指定地点和日期的天气信息 (需要人工审批)

    Args:
        location: 地点名称（如：北京、上海、广州等）
        date: 日期，格式为YYYY-MM-DD（可选，默认为今天）

    Returns:
        天气信息的JSON字符串
    """
    result = get_weather_tool(location, date)
    return json.dumps(result, ensure_ascii=False, indent=2)

# 保留原有的非HITL版本


@mcp.tool()
def get_weather(location: str, date: str = None) -> str:
    """获取指定地点和日期的天气信息"""
    result = get_weather_tool(location, date)
    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="http",
            host="127.0.0.1",
            port=8001,
            path="/mcp",
            log_level="debug")
