import os
from typing import TypedDict, Dict, List, Annotated

from langchain_core.messages import AIMessage
from langchain_core.messages import BaseMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END, add_messages
from langchain_ollama import ChatOllama
from dotenv import load_dotenv


load_dotenv()


class GraphState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


def assistant(state: GraphState) -> Dict:
    system_message = SystemMessage(
        content="""
        You are a helpful assistant.   
        """
    )

    chat_model = ChatOllama(
        model="gpt-oss:120b-cloud",
        base_url="https://ollama.com",
        client_kwargs={
            "headers": {"Authorization": f"Bearer {os.environ.get('OLLAMA_API_KEY')}"}
        },
    )

    context = [system_message, *state["messages"]]
    response: AIMessage = chat_model.invoke(context)
    return {"messages": [response]}


graph = (
    StateGraph(GraphState)
    .add_node(assistant.__name__, assistant)
    .add_edge(START, assistant.__name__)
    .add_edge(assistant.__name__, END)
    .compile()
)
