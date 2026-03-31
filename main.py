import os
import json
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr

load_dotenv()

MODEL = "gemini-2.5-flash-lite"
openai = OpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=os.getenv("GEMINI_API_KEY")
)

system_message = """You are a helpful AI customer support assistant.

You can help users with:
- Ticket price queries
- Order tracking
- Refund requests

Tool usage rules:
- For ticket price questions → use get_ticket_price
- For order tracking → use track_order
- For refunds → use refund_order

Important rules:
- Always use tools when available for accurate answers
- Never guess values like price or order status
- If required input (like order_id or city) is missing, ask the user for it
- Keep responses short (1–2 sentences)
- Be polite and professional

If you don’t know something, say "I don’t know"
"""

ticket_prices = {"london": "$799", "paris": "$899", "tokyo": "$1400", "berlin": "$499"}

orders = {
  "123": "Out for delivery",
  "456": "Delivered",
  "789": "Processing"
}

# ---------------- FUNCTIONS ----------------

def get_ticket_price(destination_city):
    price = ticket_prices.get(destination_city.lower(), "Unknown ticket price")
    return f"The price of a ticket to {destination_city} is {price}"

def track_order(order_id):
    return orders.get(order_id)

def refund_order(order_id):
    return f"Refund for order {order_id} has been initiated"

# ---------------- TOOL DEFINITIONS ----------------

price_function = {
    "name": "get_ticket_price",
    "description": "Get ticket price for a city",
    "parameters": {
        "type": "object",
        "properties": {
            "destination_city": {"type": "string"}
        },
        "required": ["destination_city"]
    }
}

order_tracking_function = {
    "name": "track_order",
    "description": "Track order status",
    "parameters": {
        "type": "object",
        "properties": {
            "order_id": {"type": "string"}
        },
        "required": ["order_id"]
    }
}

refund_function = {
    "name": "refund_order",
    "description": "Initiate refund",
    "parameters": {
        "type": "object",
        "properties": {
            "order_id": {"type": "string"}
        },
        "required": ["order_id"]
    }
}

tools = [
    {"type": "function", "function": price_function},
    {"type": "function", "function": order_tracking_function},
    {"type": "function", "function": refund_function}
]

# ---------------- TOOL HANDLER ----------------

def handle_message(message):
    responses = []
    for tool_call in message.tool_calls:

        if tool_call.function.name == "get_ticket_price":
            arguments = json.loads(tool_call.function.arguments)
            city = arguments.get('destination_city')
            result = get_ticket_price(city)

        elif tool_call.function.name == "track_order":
            arguments = json.loads(tool_call.function.arguments)
            order = arguments.get("order_id")
            result = orders.get(order)

        elif tool_call.function.name == "refund_order":
            arguments = json.loads(tool_call.function.arguments)
            order = arguments.get("order_id")
            result = refund_order(order)

        responses.append({
            "role": "tool",
            "content": result,
            "tool_call_id": tool_call.id
        })

    return responses



# ---------------- CHAT FUNCTION ----------------

def chat(user_message, history):
    
    messages = [{"role": "system", "content": system_message}] 
    for msg in history:
        
        messages.append({
            "role": msg["role"], 
            "content": msg["content"]
        })
    
    messages.append({"role": "user", "content": user_message})

    response = openai.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools
    )

    while response.choices[0].finish_reason == "tool_calls":
        bot_reply = response.choices[0].message
        
        tool_responses = handle_message(bot_reply)

        messages.append(bot_reply)
        messages.extend(tool_responses)

        response = openai.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools
        )

    return response.choices[0].message.content


# ---------------- GRADIO UI ----------------
gr.ChatInterface(fn=chat, title="AI Customer Support Assistant").launch(share=True)