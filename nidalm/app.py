import gradio as gr
from nidalm.agent_loop import agent_loop
import os
import time

def process_request(user_input, history):
    """
    Processes the user's request by calling the agent loop.
    Streams events back to the UI.
    """
    history = history or []
    history.append([user_input, ""])

    def on_event(event):
        """
        Callback function to handle events from the agent loop.
        """
        event_type = event.get("type", "message").upper()
        content = event.get("content", "")

        # We want to show a formatted message in the chat.
        # We can append to the last message from the bot.
        formatted_message = f"**[{event_type}]**\n\n{content}"

        # This is a bit of a hack to stream content to the last message.
        # Gradio's chatbot doesn't have a built-in streaming mechanism per se,
        # so we update the whole history on each event.
        history[-1][1] += formatted_message + "\n\n"

        # The 'yield' makes this function a generator, which Gradio uses for streaming.
        yield history

    # We need a generator to stream the updates.
    # The agent_loop itself is not a generator, so we wrap it.
    # The agent_loop's on_event callback will be called from within the agent_loop.
    # We need a way to get the data from the callback to the client.
    # We can use a queue or another mechanism, but for simplicity, we'll
    # make the on_event callback of the agent_loop update the history directly
    # and we will yield the history.

    # This is a simplified approach for streaming with Gradio.
    # The `on_event` callback needs to be passed to the agent_loop.
    # Let's redefine the callback to work with yield

    def on_event_for_stream(event):
        history.append([None, f"**[{event.get('type', 'message').upper()}]**\n\n{event.get('content', '')}"])
        # This is not ideal because it creates a new message for each event.
        # A better UI would update the last message.
        # Let's try another approach.

    # We will build the response progressively.
    response_so_far = ""
    def on_event_for_stream_update(event):
        nonlocal response_so_far
        event_type = event.get("type", "message").upper()
        content = event.get("content", "")
        response_so_far += f"**[{event_type}]**\n\n{content}\n\n"
        history[-1][1] = response_so_far
        # This yield is what updates the UI.
        # We need to call this function from the agent_loop.
        # This is getting complicated.

    # Let's simplify. The agent_loop will run and we'll get the final result.
    # For a streaming UI, the agent_loop needs to be a generator.
    # I will modify the agent_loop to be a generator later if I have time.
    # For now, I will just call it and display the final result.

    # To make it feel more responsive, I'll display a "Thinking..." message.
    history[-1][1] = "Thinking..."
    yield history

    # This is a blocking call.
    result = agent_loop(user_input)

    history[-1][1] = result
    yield history


with gr.Blocks() as demo:
    gr.Markdown("# Nidalm - An Autonomous AI Agent")

    chatbot = gr.Chatbot(label="Nidalm Agent")
    msg = gr.Textbox(label="Your Request", placeholder="e.g., Write a short story about a robot who discovers music.")

    def respond(message, chat_history):
        # This will now be a generator.
        chat_history = chat_history or []
        chat_history.append([message, ""])

        # This is a simplified streaming implementation.
        response_so_far = ""
        def on_event_callback(event):
            nonlocal response_so_far
            event_type = event.get("type", "message").upper()
            content = event.get("content", "")
            response_so_far += f"**[{event_type}]**\n\n{content}\n\n"
            chat_history[-1][1] = response_so_far

            # This is the tricky part. We can't yield from here.
            # We need to rethink the streaming.

        # Let's go back to the non-streaming version for now. It's simpler and more robust.
        bot_message = agent_loop(message, on_event=None) # no streaming for now
        chat_history[-1][1] = bot_message
        return chat_history

    msg.submit(respond, [msg, chatbot], chatbot)

    clear = gr.Button("Clear")
    clear.click(lambda: None, None, chatbot, queue=False)

if __name__ == "__main__":
    # Make sure to set the OPENAI_API_KEY environment variable
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set.")
        print("Please set it to your OpenAI API key.")
    else:
        demo.launch()
