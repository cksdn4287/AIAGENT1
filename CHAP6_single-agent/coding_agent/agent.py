from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from tools import python_exec_tool

load_dotenv()

tools = [python_exec_tool]

llm = ChatOpenAI(model="gpt-4o")

graph = create_agent(llm, tools)



if __name__=="__main__":
  response = graph.stream(
    {
      "messages":[
        "첫 번째 항이 1인 피보나치 수열을 출력하는 파이썬 코드를 작성하고, 제공된 python_exec_tool을 사용하여 실제로 실행한 '출력 결과값'까지 검증해서 보여주세요."
      ]
    }
  )

  for chunk in response:
    for node, value in chunk.items():
      if node:
        print("---", node, "---")
      if "messages" in value:
        print(value["messages"][-1].content)