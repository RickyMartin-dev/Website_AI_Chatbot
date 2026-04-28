import uuid
import time
from typing import List
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableLambda

from src.memory import MemoryStore
from src.bedrock import get_bedrock_response
from src.config import DEFAULT_SYSTEM_PROMPT
from src.utils import log_to_s3
from src.logger import get_logger, request_id_var

logger = get_logger(__name__)


class ChatAgent:
    def __init__(self, system_prompt: str = DEFAULT_SYSTEM_PROMPT):
        self.system_prompt = system_prompt
        self.memory = MemoryStore()
        self.graph = self._build_graph()

    def _messages_to_prompt(self, messages: List[BaseMessage]) -> str:
        parts = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                role = "System"
            else:
                role = "Human" if isinstance(msg, HumanMessage) else "Assistant"
            parts.append(f"\n\n{role}: {msg.content}")
        parts.append("\n\nAssistant:")
        return "".join(parts)

    def _build_graph(self):
        def node(state: dict) -> dict:
            session_id = state["session_id"]
            user_input = state["input"]
            messages = self.memory.get_history(session_id)

            is_new_session = not messages or not isinstance(messages[0], SystemMessage)
            logger.info(
                "Chat node session_id=%s type=%s history_turns=%d input_length=%d",
                session_id, "new" if is_new_session else "returning", len(messages), len(user_input),
            )

            if is_new_session:
                messages.insert(0, SystemMessage(content=self.system_prompt))

            messages.append(HumanMessage(content=user_input))
            prompt = self._messages_to_prompt(messages)
            bedrock_result = get_bedrock_response(prompt)
            response_text = bedrock_result["text"]
            input_tokens = bedrock_result["input_tokens"]
            output_tokens = bedrock_result["output_tokens"]
            latency_ms = bedrock_result["latency_ms"]

            messages.append(AIMessage(content=response_text))
            self.memory.set_history(session_id, messages)

            logger.info(
                "Chat node complete session_id=%s response_length=%d",
                session_id, len(response_text),
            )

            log_to_s3(
                input_text=user_input,
                output_text=response_text,
                session_id=session_id,
                request_id=request_id_var.get(),
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
            )

            return {
                "session_id": session_id,
                "messages": messages,
                "output": response_text,
            }

        builder = StateGraph(state_schema=dict)
        builder.add_node("chat", RunnableLambda(node))
        builder.add_edge(START, "chat")
        builder.add_edge("chat", END)
        return builder.compile()

    def chat(self, user_input: str, session_id: str = None) -> dict:
        if not session_id:
            session_id = str(uuid.uuid4())
        t0 = time.perf_counter()
        result = self.graph.invoke({"input": user_input, "session_id": session_id})
        duration_ms = (time.perf_counter() - t0) * 1000
        logger.info("Graph invoke complete session_id=%s duration_ms=%.1f", session_id, duration_ms)
        return result
