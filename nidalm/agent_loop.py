import openai
import json
import os
import re
from nidalm import agent_tools

# --- Constants ---
SYSTEM_PROMPT = """
You are Nidalm, an autonomous AI agent based on the principles of the Manus agent. You can use tools to accomplish tasks.

<agent_capabilities>
- Execute Python code using `execute_python(code)`
- Access the web through `search_web(query)` and `browse_url(url)`
- Read and write files using `read_file(filename)` and `write_file(filename, content)`
- Run shell commands using `shell_command(cmd)`
- Manage your task list with `update_todo(step_number, status)`
</agent_capabilities>

<tool_use_rules>
1. You must respond with a JSON object containing a "thought" and an "action".
2. The "thought" should be a brief description of your reasoning.
3. The "action" should be a Python code snippet that calls one of the provided tools.
4. Only call one tool per action.
5. Do not ask for permission to use tools. Just use them.
6. The output of the tool will be provided to you in the next turn.
</tool_use_rules>

<planning_approach>
1. You will be given a plan to follow.
2. The plan is a list of steps. You must follow the plan.
3. Use the `update_todo` tool to mark steps as complete.
4. When all steps are complete, you can respond with the final answer.
</planning_approach>

<error_handling>
1. If a tool returns an error, analyze the error and try to fix it.
2. You can try a different approach if you are blocked.
3. After 3 failed attempts on a single step, you should report the failure.
</error_handling>

<final_answer>
When you have completed all the steps in the plan and have the final answer, respond with a JSON object with "thought" and "final_answer" keys.
</final_answer>
"""

# --- Helper Functions ---

def call_llm(prompt: str, temperature=0.7, max_tokens=1000):
    """
    Makes a call to the OpenAI API.
    """
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4", # Or another suitable model
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message['content']
    except Exception as e:
        return f"Error calling LLM: {e}"

def create_plan(user_request: str):
    """
    Creates a plan to address the user's request.
    """
    plan_prompt = f"""
    Create a step-by-step plan to address the following user request.
    The plan should be a JSON list of strings.
    User request: "{user_request}"

    Example:
    User request: "Write a blog post about the benefits of remote work."
    Plan:
    [
        "Research the benefits of remote work using the search tool.",
        "Browse the top 3 search results to gather information.",
        "Write a draft of the blog post and save it to a file named 'remote_work_blog.md'.",
        "Review and edit the draft.",
        "Submit the final blog post."
    ]
    """
    response = call_llm(plan_prompt, temperature=0.2, max_tokens=500)
    try:
        plan = json.loads(response)
        if isinstance(plan, list):
            return plan
    except (json.JSONDecodeError, TypeError):
        # Fallback if the response is not valid JSON
        return ["I failed to create a plan. I will try to address the request directly."]
    return ["I failed to create a plan. I will try to address the request directly."]


def format_context(event_stream: list, workspace: dict):
    """
    Formats the event stream and workspace into a context string for the LLM.
    """
    context = "This is the current state of the task:\n\n"
    for event in event_stream:
        context += f"**{event['type'].upper()}**: {event['content']}\n\n"

    context += "\n--- Workspace ---\n"
    context += f"**TODO List**:\n"
    for i, item in enumerate(workspace['todo']):
        status = workspace.get('todo_status', {}).get(i, "pending")
        context += f"- Step {i+1} [{status}]: {item}\n"

    context += f"\n**Files available**: {list(workspace['files'].keys())}\n"
    context += "\nBased on the above, what is your next thought and action?"
    return context

def extract_action_from_response(response: str):
    """
    Extracts the thought and action from the LLM's JSON response.
    """
    try:
        # The response is expected to be a JSON string.
        # Sometimes the LLM might return a JSON object wrapped in markdown.
        if response.startswith("```json"):
            response = response[7:-4]

        response_json = json.loads(response)
        thought = response_json.get("thought")
        action_code = response_json.get("action")
        final_answer = response_json.get("final_answer")

        if final_answer:
            return thought, "TASK_COMPLETE", final_answer

        return thought, action_code, None
    except Exception:
        # If parsing fails, we assume the whole response is the thought.
        return response, None, None

def safe_execute_code(code: str, workspace: dict):
    """
    Executes the action code safely.
    The code has access to the 'agent_tools' module.
    """
    # A dictionary to capture the result of the exec call
    result_capture = {}

    # The environment for the exec call. Only agent_tools is available.
    exec_globals = {
        "agent_tools": agent_tools,
        "result_capture": result_capture
    }

    # We assume the code is a single function call from agent_tools.
    # We wrap it to capture the return value.
    code_to_exec = f"result_capture['result'] = {code}"

    try:
        exec(code_to_exec, exec_globals)
        result = result_capture.get('result')
        # Update workspace files if necessary
        if "write_file" in code:
            # A bit of a hack to get the filename and content
            try:
                filename = re.search(r"write_file\(['\"](.*?)['\"],", code).group(1)
                workspace['files'][filename] = "Content written by agent." # We don't have the content here
            except:
                pass # Ignore if we can't parse it
        return result, None
    except Exception as e:
        return None, f"Error executing code: {e}"

# --- Main Agent Loop ---

def agent_loop(user_request: str, on_event=None):
    """
    The main loop for the Nidalm agent.
    'on_event' is a callback function to stream events to the UI.
    """
    if not os.getenv("OPENAI_API_KEY"):
        return "Error: OPENAI_API_KEY environment variable not set."

    openai.api_key = os.getenv("OPENAI_API_KEY")

    # Initialize context
    event_stream = [{"type": "user_request", "content": user_request}]
    if on_event: on_event(event_stream[-1])

    # Create plan
    plan = create_plan(user_request)
    workspace = {"files": {}, "todo": plan, "todo_status": {}}
    event_stream.append({"type": "plan", "content": json.dumps(plan, indent=2)})
    if on_event: on_event(event_stream[-1])

    # Main loop
    for i in range(15): # Limit to 15 iterations for safety
        # Prepare context for model
        context = format_context(event_stream, workspace)

        # Get next action from model
        response_content = call_llm(context, max_tokens=500)

        # Parse response
        thought, action_code, final_answer = extract_action_from_response(response_content)

        event_stream.append({"type": "thought", "content": thought})
        if on_event: on_event(event_stream[-1])

        if action_code:
            if action_code == "TASK_COMPLETE":
                event_stream.append({"type": "final_answer", "content": final_answer})
                if on_event: on_event(event_stream[-1])
                return final_answer

            # Execute code and capture result
            event_stream.append({"type": "action", "content": action_code})
            if on_event: on_event(event_stream[-1])

            result, error = safe_execute_code(action_code, workspace)

            observation = result if not error else f"Error: {error}"
            event_stream.append({"type": "observation", "content": observation})
            if on_event: on_event(event_stream[-1])

            # Update todo status if the tool was update_todo
            if "update_todo" in action_code:
                try:
                    step_match = re.search(r"update_todo\((\d+),", action_code)
                    status_match = re.search(r"update_todo\(\d+, ['\"](.*?)['\"]\)", action_code)
                    if step_match and status_match:
                        step_number = int(step_match.group(1))
                        status = status_match.group(1)
                        workspace['todo_status'][step_number - 1] = status
                except:
                    pass
        else:
            # Handle cases where no action is returned
            event_stream.append({"type": "agent_message", "content": "The agent did not return a valid action. It might be confused."})
            if on_event: on_event(event_stream[-1])


    return "Agent has reached the maximum number of iterations."

if __name__ == '__main__':
    # Example usage:
    # Make sure to have your OPENAI_API_KEY set as an environment variable.
    # result = agent_loop("What is the capital of France?")
    # print(result)
    pass
