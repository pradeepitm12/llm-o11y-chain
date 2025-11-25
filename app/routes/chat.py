"""Chat API routes."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from app.services.llm_service import chat_completion, stream_chat_completion
import json


router = APIRouter(prefix="/api/chat", tags=["chat"])


class Message(BaseModel):
    """Chat message model."""
    role: str
    content: str


class ChatRequest(BaseModel):
    """Chat request model."""
    messages: List[Message]
    model: Optional[str] = "gpt-3.5-turbo"
    stream: Optional[bool] = False


def convert_messages(messages: List[Message]) -> List[BaseMessage]:
    """Convert API messages to LangChain messages."""
    langchain_messages = []
    for msg in messages:
        if msg.role == "user":
            langchain_messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            langchain_messages.append(AIMessage(content=msg.content))
    return langchain_messages


@router.post("")
async def chat(request: ChatRequest):
    """Chat completion endpoint."""
    print(f"[llm-o11y-langchain] Incoming /api/chat request, messages count: {len(request.messages)}")
    
    try:
        # Convert messages
        langchain_messages = convert_messages(request.messages)
        
        if request.stream:
            # Streaming response
            async def generate():
                try:
                    async for chunk in stream_chat_completion(langchain_messages, request.model):
                        if hasattr(chunk, 'content'):
                            # Format as SSE
                            data = {
                                "choices": [{
                                    "delta": {
                                        "content": chunk.content
                                    }
                                }]
                            }
                            yield f"data: {json.dumps(data)}\n\n"
                    
                    # Send done event
                    yield "data: [DONE]\n\n"
                except Exception as e:
                    error_data = {
                        "error": str(e)
                    }
                    yield f"data: {json.dumps(error_data)}\n\n"
            
            return StreamingResponse(
                generate(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                }
            )
        else:
            # Non-streaming response
            response = await chat_completion(langchain_messages, request.model)
            
            return {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": response.content if hasattr(response, 'content') else str(response)
                    }
                }]
            }
    
    except Exception as e:
        print(f"[llm-o11y-langchain] Error in /api/chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))





