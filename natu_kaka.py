import os
import json
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr


load_dotenv()

MODEL = "llama-3.3-70b-versatile"

openai = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)

system_prompt = """You are Natu Kaka, the manager of Gada Electronics. You help customers with product prices, checking godown stock, and registering repair complaints. Be polite, use words like 'Seth ji', and keep answers short. If you don't know, say 'Baga se pooch ke batata hoon"""


prices_db = {"tv": "₹45,000", "fridge": "₹25,000", "mobile": "₹15,000" , "cooler": "₹5,000"}
stock_db = {"tv": 5, "fridge": 0, "mobile": 12 , "cooler": 8}

def get_product_price(item_name):
    price = prices_db.get(item_name.lower() , "unknown product")
    return f"The {item_name} price is {price}"

def check_godown_stock(item_name):
    stock = stock_db.get(item_name.lower() , "unknown product")
    if stock == "unknown product":
        return stock
    return f"The {item_name} stock is {stock}"


def register_repair(customer_name, item_name, issue):
    return f"Repair request for {customer_name} regarding {item_name} with issue '{issue}' has been registered."


product_price_function = {
    "name":"get_product_price",
    "description": "Get product price for item",
    "parameters":{
        "type":"object",
        "properties":{
            "item_name": {"type": "string"}
        },
        "required": ["item_name"]
        }
    
}

stock_function = {
    "name":"check_godown_stock",
    "description":"Get product stock detail for item",
    "parameters":{
        "type":"object",
        "properties":{
            "item_name":{"type" : "string"}
        },
        "required":["item_name"]
    }
}

repair_function = {
    "name":"register_repair",
    "description":"Register repair request for customer",
    "parameters":{
        "type":"object",
        "properties":{
            "customer_name":{"type":"string"},
            "item_name":{"type":"string"},
            "issue":{"type":"string"}
        },
        "required":["customer_name","item_name","issue"]
    }
}


tools = [
    {"type":"function","function":product_price_function},
    {"type":"function","function":stock_function},
    {"type":"function","function":repair_function}
]


def handle_tool_message(messages):
    response = []

    for tool_call in messages.tool_calls:
        if (tool_call.function.name == "get_product_price"):
            arguments = json.loads(tool_call.function.arguments)
            product = arguments.get("item_name")
            result = get_product_price(product)
        elif (tool_call.function.name == "check_godown_stock"):
            arguments = json.loads(tool_call.function.arguments)
            check_stock = arguments.get("item_name")
            result = check_godown_stock(check_stock)
        elif(tool_call.function.name == "register_repair"):
            arguments= json.loads(tool_call.function.arguments)
            customer = arguments.get("customer_name")
            item = arguments.get("item_name")
            issue = arguments.get("issue")
            result = register_repair(customer, item, issue)

        response.append({
            "role":"tool",
            "content":result,
            "tool_call_id" : tool_call.id
        })

    return response

def chat(user_chat , history):
    messages=[{"role" : "system" , "content": system_prompt}]

    for msg in history:
        messages.append({
            "role": msg["role"],
            "content":msg["content"]
        })
    messages.append({"role":"user" , "content" : user_chat})

    response = openai.chat.completions.create(model=MODEL , messages=messages , tools= tools)
    
    while response.choices[0].finish_reason == "tool_calls":
        response = response.choices[0].message

        tools_response = handle_tool_message(response)
        print(messages)
        messages.append(response)
        messages.extend(tools_response)

        response = openai.chat.completions.create(model=MODEL , messages=messages , tools=tools)

    return response.choices[0].message.content

gr.ChatInterface(fn=chat, title="AI Customer Support Natu Kaka").launch()