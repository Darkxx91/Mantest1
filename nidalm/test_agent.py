import unittest
from unittest.mock import patch, Mock
import os
from nidalm import agent_tools
from nidalm import agent_loop

class TestAgentTools(unittest.TestCase):

    def test_search_web(self):
        # This is a live test, it will make a real request to DuckDuckGo.
        results = agent_tools.search_web("What is the capital of France?")
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)
        self.assertTrue(any("paris" in r.lower() for r in results))

    def test_browse_url(self):
        # This is a live test.
        content = agent_tools.browse_url("https://www.google.com")
        self.assertIsInstance(content, str)
        self.assertIn("Google", content)

    @patch('subprocess.run')
    def test_execute_python(self, mock_subprocess_run):
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "Hello from Python"
        mock_subprocess_run.return_value = mock_result

        result = agent_tools.execute_python("print('Hello from Python')")
        self.assertEqual(result, "Hello from Python")

    @patch('subprocess.run')
    def test_shell_command_allowed(self, mock_subprocess_run):
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "file.txt"
        mock_subprocess_run.return_value = mock_result

        result = agent_tools.shell_command("ls")
        self.assertEqual(result, "file.txt")

    @patch('subprocess.run')
    def test_shell_command_not_allowed(self, mock_subprocess_run):
        result = agent_tools.shell_command("rm -rf /")
        self.assertIn("is not allowed", result)
        mock_subprocess_run.assert_not_called()

    def test_write_and_read_file(self):
        filename = "/tmp/test_file.txt"
        content = "This is a test."

        write_result = agent_tools.write_file(filename, content)
        self.assertIn("successfully", write_result)

        read_result = agent_tools.read_file(filename)
        self.assertEqual(read_result, content)

        # Clean up the test file
        os.remove(filename)

class TestAgentLoop(unittest.TestCase):

    @patch('nidalm.agent_loop.call_llm')
    def test_agent_loop(self, mock_call_llm):
        # Set a dummy API key
        os.environ["OPENAI_API_KEY"] = "test_key"

        # Mock the LLM responses
        mock_call_llm.side_effect = [
            # First call for planning
            '["Search for the capital of France.", "State the capital."]',
            # First action
            '{"thought": "I should search for the capital of France.", "action": "agent_tools.search_web(\'capital of France\')"}',
            # Second action, after getting search results
            '{"thought": "The search results mention Paris. I should state the final answer.", "action": "TASK_COMPLETE", "final_answer": "The capital of France is Paris."}'
        ]

        with patch('nidalm.agent_tools.search_web', return_value=["https://en.wikipedia.org/wiki/Paris"]):
            result = agent_loop.agent_loop("What is the capital of France?")

        self.assertEqual(result, "The capital of France is Paris.")

if __name__ == '__main__':
    unittest.main()
