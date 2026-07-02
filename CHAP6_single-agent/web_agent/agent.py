
from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch

from typing import TypedDict, Annotated

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from dotenv import load_dotenv

load_dotenv()

tool = TavilySearch(max_result=3)
tools = [tool]

llm = ChatOpenAI(model="gpt-4o")
llm_with_tools = llm.bind_tools(tools)

class State(TypedDict):
  messages: Annotated[list, add_messages]

graph_builder = StateGraph(State)

#LLM의 답변을 생성하는 노드
def chatbot(state:State):
  response = llm_with_tools.invoke(state["messages"])
  return {"messages": [response]}

graph_builder.add_node("chatbot", chatbot)

#LLM이 호출한 도구를 실행하는 노드 만들기
import json
from langchain_core.messages import ToolMessage

class BasicToolNode:
    """
        마지막 AIMessage에서 요청된 도구를 실행하는 노드
    """
    def __init__(self, tools:list)-> None:
      self.tools_by_name = {tool.name: tool for tool in tools}

    def __call__(self, inputs:dict):
        if messages := inputs.get("messages",[]):
           message = messages[-1]
        else:
           raise ValueError("ERROR: 입력에 메시지가 없습니다")
        
        outputs = []
        for tool_call in message.tool_calls:
            tool_result = self.tools_by_name[tool_call["name"]].invoke(
                tool_call["args"]
            )

            outputs.append(
                ToolMessage(
                    content=json.dumps(tool_result, ensure_ascii=False),
                    name=tool_call["name"],
                    tool_call_id=tool_call["id"],
                )
            )
        return {"messages": outputs}
    
tool_node = BasicToolNode(tools=[tool])
graph_builder.add_node("tools", tool_node)

def route_tools(
    state:State,
):
    """
    마지막 메시지에 도구 호출이 있는 경우 ToolNode로 라우팅하고 그렇지 않으면 END로 라우팅
    """

    if isinstance(state, list):
       ai_message = state[-1]
    elif messages := state.get("messages",[]):
       ai_message = messages[-1]
    else:
       raise ValueError(f"ERROR: 입력에 메시지가 없습니다. 상태: {state}")
    
    if hasattr(ai_message, "tool_calls") and len(ai_message.tool_calls) > 0:
       return "tools"
    return END

graph_builder.add_conditional_edges(
   "chatbot",
   route_tools,
   {"tools":"tools", END:END},
)

graph_builder.add_edge("tools","chatbot")
graph_builder.add_edge(START, "chatbot")
graph = graph_builder.compile()

#그래프를 시각화하여 저장하고 실행하기
if __name__=="__main__":

    print("그래프 이미지 생성 중")
    try:
        image = graph.get_graph().draw_mermaid_png()


        with open("web_agent/graph.png", "wb") as f:
           f.write(image)
        print("🎉 성공: web_agent/graph.png 파일이 저장되었습니다.")
    except Exception as e:
        print(f"❌ 실패: 이미지 생성 중 오류가 발생했습니다. (사유: {e})")
        print("💡 팁: 파워셸에 'pip install grandalf'를 설치하시면 에러가 해결될 수 있습니다.")

    response = graph.invoke(
       {
          "messages":["Langgraph가 무엇인가요?"]
       }
    )
    print(response)


def invoke():
    response = graph.invoke(
        {
           "messages":["Langgraph가 무엇인가요"]
        }
    )

    for msg in response["messages"]:
       msg.pretty_print()

# if __name__ == "__main__":
#     invoke()


async def ainvoke():
    response = await graph.ainvoke(
       {
          "messages":["Langgraph가 무엇인가요?"]
       }
    )

    for msg in response["messages"]:
        msg.pretty_print()

if __name__=="__main__":
   import asyncio
   asyncio.run(ainvoke())

def stream():
   response = graph.stream(
      {
         "messages":["Langgraph가 무엇인가요?"]
      }
   )

   for chunk in response:
      for node, state in chunk.items():
         print("---", node, "---")
         print(state)
         print("=" * 60)

if __name__=="__main__":
   stream()


def stream_values():
   response = graph.stream(
      {
         "messages":["Langgraph가 무엇인가요?"]
      },
      stream_mode="values"
   )

   for chunk in response:
      for state_key, state_value in chunk.items():
        print("---현재 상태---")
        for msg in state_value:
            print(f"{type(msg).__name__}:{msg.content[:50]}")
        if state_key == "messages":
            state_value[-1].pretty_print()
        print("=" * 60)

if __name__=="__main__":
    stream_values()


def stream_messages():
   response = graph.stream(
      {
         "messages":["Langgraph가 무엇인가요?"]
      },
      stream_mode="messages"
   )

   for token, metadata in response:
      print(token.content)
      #print(metadata["langgraph_node"])

if __name__=="__main__":
   stream_messages()

async def astream():
   response = graph.astream(
      {
         "messages":["Langgraph가 무엇인가요?"]
      }
   )
   async for chunk in response:
      for node, state in chunk.items():
         print("---",node,"---")
         print(state)
         print("="*60)

if __name__=="__main__":
   import asyncio
   asyncio.run(astream())