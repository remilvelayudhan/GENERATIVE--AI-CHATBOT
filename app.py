import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pymongo import MongoClient
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
mongodb_uri =os.getenv("MONGO_URI")
mongo_client = MongoClient(mongodb_uri)
db =mongo_client["chatbot"]
collection = db["chats"]
app=FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

class ChatRequest(BaseModel):
    user_id: str
    message: str

@app.post("/chat")
def chat(chat_request: ChatRequest):
    user_id = chat_request.user_id
    message = chat_request.message
    history=get_chat_history(user_id)
    response = chain.invoke({"history": history,"input": message})
    collection.insert_one({"user_id": user_id,
                            "message": message,
                            "role": "user",
                            "timestamp": datetime.now()
                            })
    collection.insert_one({"user_id": user_id,
                            "message": response.content,
                            "role": "assistant",
                            "timestamp": datetime.now()
                            })
    return {"response": response.content}

llm = ChatGroq(groq_api_key=groq_api_key,model="openai/gpt-oss-20b")
prompt = ChatPromptTemplate.from_messages([("system", "You are a helpful study assistant."),
                                           ("placeholder", "{history}"),
                                           ("human", "{input}")])
chain = prompt | llm

def get_chat_history(user_id):
    chat_history = collection.find({"user_id": user_id}).sort("timestamp", 1)
    history = []
    for chat in chat_history:
        role = chat["role"]
        message = chat["message"]
        history.append((role, message))
    return history

