from langgraph.graph import StateGraph, START
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_community.tools import DuckDuckGoSearchRun
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

llm = ChatGroq(model="llama-3.1-8b-instant")

client = MultiServerMCPClient(
    {
        "expense": {
            "transport": "stdio",
            "command": r"c:\Users\Gayatri_dasari\OneDrive\Desktop\langgraph projects\.venv\Scripts\python.exe",
            "args": ["expense-server.py"],
        }
    }
)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

async def build_graph():
    tools = await client.get_tools()
    print(tools)
    llm_with_tools = llm.bind_tools(tools)

    async def chat_node(state: ChatState):
        messages = state["messages"]
        response = await llm_with_tools.ainvoke(messages)
        return {'messages': [response]}
    
    tool_node = ToolNode(tools)
    graph = StateGraph(ChatState)

    graph.add_node("chat_node", chat_node)
    graph.add_node("tools",tool_node)

    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge("tools", "chat_node")

    chatbot = graph.compile()

    return chatbot

async def main():

    chatbot = await build_graph()

    result = await chatbot.ainvoke({"messages": [SystemMessage(content="""If the user asks about expenses, you MUST call the get_expenses tool. Do NOT answer directly."""), 
                                                 HumanMessage(content="Give me all my expenses for Nov 2024 from 2024-11-01 to 2024-11-30")]})

    print(result['messages'][-1].content)

if __name__ == '__main__':
    asyncio.run(main())