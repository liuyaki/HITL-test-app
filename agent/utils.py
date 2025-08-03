from qwen_agent.llm.schema import ASSISTANT, FUNCTION
from typing import List, Generator
import json

# Constants for message formatting
ANSWER_S = '[ANSWER]'
TOOL_CALL_S = '[TOOL_CALL]'
TOOL_RESULT_S = '[TOOL_RESPONSE]'
THOUGHT_S = '[THINK]'


def typewriter_print(messages: List[dict], text: str) -> str:
    """
    Print messages with typewriter effect and clear section markers.
    Adds [think] and [answer] markers to clearly separate reasoning from answers.

    Args:
        messages: List of message dictionaries
        text: Previous text to compare against for typewriter effect

    Returns:
        str: The full formatted text
    """
    full_text = ''
    content = []

    for msg in messages:
        if msg["role"] == ASSISTANT:
            # Handle reasoning content with think marker
            if msg.get("reasoning_content"):
                assert isinstance(msg["reasoning_content"],
                                  str), 'Now only supports text messages'
                content.append(f'{THOUGHT_S}\n{msg["reasoning_content"]}')

            # Handle main content with answer marker
            if msg.get("content"):
                assert isinstance(
                    msg["content"], str), 'Now only supports text messages'
                content.append(f'{ANSWER_S}\n{msg["content"]}')

            # Handle function calls
            if msg.get("function_call"):
                content.append(
                    f'{TOOL_CALL_S}\n{msg["function_call"]["name"]}\n{msg["function_call"]["arguments"]}')

        elif msg["role"] == FUNCTION:
            content.append(f'{TOOL_RESULT_S}\n{msg["name"]}\n{msg["content"]}')

        else:
            raise TypeError(f'Unsupported message role: {msg["role"]}')

    if content:
        full_text = '\n'.join(content)
        print(full_text[len(text):], end='', flush=True)

    return full_text


def typewriter_stream(messages: List[dict], previous_text: str = "") -> Generator[str, None, None]:
    """
    Stream messages with typewriter effect and clear section markers.
    Yields chunks of content as they are processed, only yielding the delta (new content).

    Args:
        messages: List of message dictionaries
        previous_text: Previous text to compare against for delta calculation

    Yields:
        str: JSON formatted chunks of content with specific message types
    """
    content = []
    current_text = ""

    for msg in messages:
        if msg["role"] == ASSISTANT:
            # Handle reasoning content
            if msg.get("reasoning_content"):
                assert isinstance(msg["reasoning_content"],
                                  str), 'Now only supports text messages'
                content.append(msg["reasoning_content"])
                current_text = '\n'.join(content)
                delta = current_text[len(previous_text):]
                if delta:
                    yield json.dumps({
                        "type": "thinking",
                        "content": delta
                    }) + "\n"

            # Handle main content
            if msg.get("content"):
                assert isinstance(
                    msg["content"], str), 'Now only supports text messages'
                content.append(msg["content"])
                current_text = '\n'.join(content)
                delta = current_text[len(previous_text):]
                if delta:
                    yield json.dumps({
                        "type": "answer",
                        "content": delta
                    }) + "\n"

            # Handle function calls
            if msg.get("function_call"):
                content.append(
                    f'{msg["function_call"]["name"]}\n{msg["function_call"]["arguments"]}')
                current_text = '\n'.join(content)
                delta = current_text[len(previous_text):]
                if delta:
                    yield json.dumps({
                        "type": "tool_call",
                        "content": delta
                    }) + "\n"

        elif msg["role"] == FUNCTION:
            content.append(f'{msg["name"]}\n{msg["content"]}')
            current_text = '\n'.join(content)
            delta = current_text[len(previous_text):]
            if delta:
                yield json.dumps({
                    "type": "tool_call",
                    "content": delta
                }) + "\n"

        else:
            raise TypeError(f'Unsupported message role: {msg["role"]}')

    if content:
        full_text = '\n'.join(content)
        return full_text
    return ""
