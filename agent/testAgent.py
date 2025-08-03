import os
import logging
import json
from dotenv import load_dotenv
from qwen_agent.agents import Assistant
from qwen_agent.gui import WebUI
from qwen_agent.utils.output_beautify import typewriter_print as typewriter_print_qwen
from utils import typewriter_print, typewriter_stream
from prompts import GENERAL_ASSISTANT_PROMPT

# Load environment variables from .env file
load_dotenv(override=True)


class GeneralAgent:
    def __init__(self, enable_thinking=False, system_prompt=GENERAL_ASSISTANT_PROMPT):
        """
        Initialize a QwenAgent with thinking mode enabled or disabled
        For thinking mode (enable_thinking=True):
            temperature = 0.6 (lower temperature for more focused/deterministic responses)
            top_p = 0.95 (higher nucleus sampling for more diverse thinking)
            top_k = 20 (limit token choices to top 20)
            min_p = 0 (no minimum probability threshold)
        For non-thinking mode (enable_thinking=False):
            temperature = 0.7 (slightly higher temperature for more creative answers)
            top_p = 0.8 (more conservative nucleus sampling)
            top_k = 20 (still limit token choices to top 20)
            min_p = 0 (no minimum probability threshold)        
        Args:
            enable_thinking (bool): Whether to enable the thinking mode
            system_prompt (str, optional): Custom system prompt to use. 
        """
        logging.info(
            f"Initializing QwenAgent with enable_thinking: {str(enable_thinking)}")

        # Verify that the API key is loaded
        if not os.environ.get('DASHSCOPE_API_KEY'):
            logging.info(
                "WARNING: DASHSCOPE_API_KEY environment variable is not set!")

        # Set the system message from parameter or use default
        self.system_message = system_prompt
        logging.info(
            f"Using system prompt of length: {len(self.system_message)}")

        # Error message for system failures
        self.error_message = "很抱歉，K.AI智能助手目前遇到了一些技术问题，无法处理您的请求。请稍后再试或联系IT部门获取帮助。(错误代码: KAI-500)"

        # Set different generation parameters based on thinking mode
        if enable_thinking:
            # Settings for thinking mode
            generation_config = {
                'top_p': 0.95,
                'temperature': 0.6,
                'top_k': 20,
                'min_p': 0,
                'enable_thinking': True
            }
        else:
            # Settings for non-thinking mode
            generation_config = {
                'top_p': 0.8,
                'temperature': 0.7,
                'top_k': 20,
                'min_p': 0,
                'enable_thinking': False
            }

        self.llm_config = {
            'model': 'qwen3-235b-a22b',
            'model_server': 'dashscope',
            # Generation parameters
            'generate_cfg': generation_config
            # API key will be automatically taken from the DASHSCOPE_API_KEY environment variable
        }

        logging.info(f"LLM config: {self.llm_config}")

        self.tools = [
            {
                'mcpServers': {
                    'weather': {
                        'type': 'streamable-http',
                        'url': 'http://127.0.0.1:8001/mcp',
                    },
                }
            }
        ]
        # Create the assistant agent
        try:
            self.assistant = Assistant(
                llm=self.llm_config,
                name="testAgent 小助手",
                description="负责回答通用问题",
                system_message=self.system_message,
                function_list=self.tools
            )
            logging.info(
                f"Assistant agent created successfully with enable_thinking {str(enable_thinking)}")
        except Exception as e:
            logging.info(f"Error creating Assistant agent: {str(e)}")
            import traceback
            logging.info(traceback.format_exc())
            raise

        # Dictionary to store conversation histories by session ID
        # Format: {session_id: [messages]}
        self.conversations = {}

    def process_message(self, user_input: str, session_id: str = "default"):
        """Process a user message and return the agent's response"""
        # Initialize conversation history if this is a new session
        if session_id not in self.conversations:
            self.conversations[session_id] = []

        # Get the current conversation messages and add system message for processing
        messages = [{"role": "system", "content": self.system_message}]
        messages.extend(self.conversations[session_id].copy())

        # Add user message to history
        messages.append({"role": "user", "content": user_input})

        try:
            response_plain_text = ''

            # Process each batch of responses from the single LLM call
            for response_batch in self.assistant.run(messages=messages):
                response_plain_text = typewriter_print(
                    response_batch, response_plain_text)

            # Store the conversation in history
            if response_plain_text:

                self.conversations[session_id].append(
                    {"role": "user", "content": user_input})
                self.conversations[session_id].append(
                    {"role": "assistant", "content": response_plain_text})

            return response_plain_text

        except Exception as e:
            logging.info(f"Error processing message: {str(e)}")
            import traceback
            logging.info(traceback.format_exc())

            # Return a user-friendly error message
            return self.error_message

    def stream_message(self, user_input: str, session_id: str = "default"):
        """Process a user message and yield streaming responses with or without thinking content
        based on the agent's configuration.

        Args:
            user_input (str): The user's message to process
            session_id (str, optional): Session ID for maintaining conversation context. Defaults to "default".

        Yields:
            str: JSON-formatted chunks containing response content
        """
        # Initialize conversation history if this is a new session
        if session_id not in self.conversations:
            self.conversations[session_id] = []

        # Get the current conversation messages and add system message for processing
        messages = [{"role": "system", "content": self.system_message}]
        messages.extend(self.conversations[session_id].copy())

        # Add user message to history
        messages.append({"role": "user", "content": user_input})

        try:
            response_plain_text = ''

            # Process each batch of responses from the single LLM call
            for response_batch in self.assistant.run(messages=messages):
                # Stream the response using typewriter_stream
                # This will handle both thinking and non-thinking cases
                response_plain_text = yield from typewriter_stream(response_batch, response_plain_text)
            logging.info(f"response_plain_text:\n{response_plain_text}")

            # Store the conversation in history
            if response_plain_text:
                self.conversations[session_id].append(
                    {"role": "user", "content": user_input})
                self.conversations[session_id].append(
                    {"role": "assistant", "content": response_plain_text})
            self.conversations[session_id] = []
            # Send done signal
            yield json.dumps({
                "type": "done",
                "content": ""
            }) + "\n"

        except Exception as e:
            logging.info(f"Error in streaming message: {str(e)}")
            import traceback
            logging.info(traceback.format_exc())

            # More detailed error classification
            error_message = self.error_message
            if hasattr(e, 'code'):
                if e.code == 'DataInspectionFailed':
                    error_message = "很抱歉，您输入的内容可能包含不适当的内容，请修改后重试。"
                    logging.info("Content safety violation detected")
                elif e.code == 'ModelServiceError':
                    error_message = "很抱歉，模型服务暂时不可用，请稍后重试。"
                    logging.info("Model service error detected")
                else:
                    logging.info(f"Unknown error code: {e.code}")

            # Return a user-friendly error message
            yield json.dumps({
                "type": "error",
                "content": error_message
            }) + "\n"

    def get_conversation_history(self, session_id: str = "default"):
        """Get the full conversation history for a session"""
        if session_id not in self.conversations:
            return []

        return self.conversations.get(session_id)

    def app_tui(self):
        # Chat
        messages = []
        while True:
            query = input('\nuser question: ')
            messages.append({'role': 'user', 'content': query})
            response_plain_text = ''
            # print("----------------response_stream_text--------------------\n" + response_plain_text)
            for response in self.assistant.run(messages=messages):
                response_plain_text = typewriter_print(
                    response, response_plain_text)
                messages.extend(response)
            # print("\n----------------response_plain_text--------------------\n" + response_plain_text)

    def app_gui(self):
        """Launch a web-based GUI interface for interacting with the agent."""
        chatbot_config = {
            'prompt.suggestions': [
                '今天天气怎么样',
                "今天天气怎么样使用非HITL工具",
                "今天天气怎么样使用HITL工具"
            ]
        }

        # Create and run the WebUI instance
        WebUI(
            self.assistant,
            chatbot_config=chatbot_config,
        ).run()


if __name__ == "__main__":
    agent = GeneralAgent()
    # Choose between TUI and GUI
    agent.app_gui()
    # agent.app_tui()
