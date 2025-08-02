import subprocess
import requests
from bs4 import BeautifulSoup
import os

def search_web(query: str):
    """
    Searches the web using DuckDuckGo and returns a list of URLs.
    """
    try:
        search_url = f"https://duckduckgo.com/html/?q={query}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36"
        }
        response = requests.get(search_url, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        links = soup.find_all('a', class_='result__url')

        results = []
        for link in links:
            results.append(link['href'])

        return results
    except Exception as e:
        return f"Error searching web: {e}"

def browse_url(url: str):
    """
    Browses a URL and returns its text content.
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36"
        }
        response = requests.get(url, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.extract()

        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)

        return text
    except Exception as e:
        return f"Error browsing URL {url}: {e}"

def execute_python(code: str):
    """
    Executes a string of Python code in a subprocess.
    """
    try:
        # It's important to run this in a sandboxed environment in a real application.
        # For this implementation, we'll use a simple subprocess.
        result = subprocess.run(
            ["python", "-c", code],
            capture_output=True,
            text=True,
            timeout=30  # Add a timeout for safety
        )
        if result.returncode == 0:
            return result.stdout
        else:
            return f"Error executing code:\n{result.stderr}"
    except Exception as e:
        return f"Error executing Python code: {e}"

def shell_command(cmd: str):
    """
    Executes a shell command with a whitelist of safe commands.
    """
    safe_cmds = ["ls", "cat", "echo", "mkdir", "touch", "pwd", "grep", "find"]
    try:
        cmd_base = cmd.split()[0]
        if cmd_base not in safe_cmds:
            return f"Error: Command '{cmd_base}' is not allowed."

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            return result.stdout
        else:
            return f"Error executing command:\n{result.stderr}"
    except Exception as e:
        return f"Error executing shell command: {e}"

def write_file(filename: str, content: str):
    """
    Writes content to a file. Creates the file if it doesn't exist, and overwrites it if it does.
    """
    try:
        # In a real-world scenario, you'd want to restrict file access to a workspace directory.
        # For example: workspace_dir = "/app/workspace"
        # safe_path = os.path.join(workspace_dir, filename)
        # if not os.path.realpath(safe_path).startswith(workspace_dir):
        #     return "Error: Path is outside the workspace."

        with open(filename, 'w') as f:
            f.write(content)
        return f"File '{filename}' written successfully."
    except Exception as e:
        return f"Error writing to file '{filename}': {e}"

def read_file(filename: str):
    """
    Reads the content of a file.
    """
    try:
        with open(filename, 'r') as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File '{filename}' not found."
    except Exception as e:
        return f"Error reading file '{filename}': {e}"

def update_todo(step_number: int, status: str):
    """
    Updates the status of a step in the todo list.
    This is a placeholder function. The actual todo list is managed in the agent loop.
    """
    # In a real implementation, this would modify a todo.md file or a state object.
    return f"Todo step {step_number} status updated to '{status}'. This is a mock response."
