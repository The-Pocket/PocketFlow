import sys

import yaml
from pocketflow import Flow, Node

from utils import call_llm, call_tool, get_tools


class GetToolsNode(Node):
    def prep(self, shared):
        print("Getting available tools from the Floo MCP server...")
        return None

    def exec(self, prep_res):
        return get_tools()

    def post(self, shared, prep_res, exec_res):
        tools = exec_res
        shared["tools"] = tools

        tool_info = []
        for i, tool in enumerate(tools, 1):
            properties = tool.inputSchema.get("properties", {})
            required = tool.inputSchema.get("required", [])

            params = []
            for param_name, param_info in properties.items():
                param_type = param_info.get("type", "unknown")
                req_status = "(Required)" if param_name in required else "(Optional)"
                params.append(f"    - {param_name} ({param_type}): {req_status}")

            tool_info.append(
                f"[{i}] {tool.name}\n  Description: {tool.description}\n  Parameters:\n"
                + "\n".join(params)
            )

        shared["tool_info"] = "\n".join(tool_info)
        return "decide"


class DecideToolNode(Node):
    def prep(self, shared):
        tool_info = shared["tool_info"]
        question = shared["question"]

        prompt = f"""
### CONTEXT
You are an assistant that can use tools via Model Context Protocol (MCP).
The tools below come from Floo, a platform for building and running
production web apps: hosting, Postgres, auth, scheduled jobs and storage.

### ACTION SPACE
{tool_info}

### TASK
Answer this request: "{question}"

## NEXT ACTION
Decide which single Floo tool to call first and with what parameters.
Return your response in this format:

```yaml
thinking: |
    <your step-by-step reasoning about the request>
tool: <name of the tool to use>
reason: <why you chose this tool>
parameters:
    <parameter_name>: <parameter_value>
```
IMPORTANT:
1. Only use a tool name and parameter names from the ACTION SPACE above
2. Use proper indentation (4 spaces) for multi-line fields
3. Use the | character for multi-line text fields
"""
        return prompt

    def exec(self, prompt):
        print("Analyzing request and deciding which tool to use...")
        return call_llm(prompt)

    def post(self, shared, prep_res, exec_res):
        try:
            yaml_str = exec_res.split("```yaml")[1].split("```")[0].strip()
            decision = yaml.safe_load(yaml_str)

            shared["tool_name"] = decision["tool"]
            shared["parameters"] = decision.get("parameters") or {}
            shared["thinking"] = decision.get("thinking", "")

            print(f"Selected tool: {decision['tool']}")
            print(f"Parameters: {shared['parameters']}")
            return "execute"
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            print("Raw response:", exec_res)
            return None


class ExecuteToolNode(Node):
    def prep(self, shared):
        return shared["tool_name"], shared["parameters"]

    def exec(self, inputs):
        tool_name, parameters = inputs
        print(f"Executing tool '{tool_name}' with parameters: {parameters}")
        return call_tool(tool_name, parameters)

    def post(self, shared, prep_res, exec_res):
        print(f"\nFinal Answer: {exec_res}")
        return "done"


if __name__ == "__main__":
    default_question = "List my apps on Floo"
    question = default_question
    for arg in sys.argv[1:]:
        if arg.startswith("--"):
            question = arg[2:]
            break

    print(f"Processing request: {question}")

    get_tools_node = GetToolsNode()
    decide_node = DecideToolNode()
    execute_node = ExecuteToolNode()

    get_tools_node - "decide" >> decide_node
    decide_node - "execute" >> execute_node

    flow = Flow(start=get_tools_node)
    shared = {"question": question}
    flow.run(shared)
