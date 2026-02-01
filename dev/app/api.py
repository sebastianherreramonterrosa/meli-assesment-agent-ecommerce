import json
import uvicorn

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import agent_ecommerce

app = FastAPI()


class ChatRequest(BaseModel):
    user_input: str
    thread_id: str


async def stream_generator(user_input: str, thread_id: str):
    """Convierte los eventos del agente a Server-Sent Events (SSE)."""
    async for event in agent_ecommerce.astream_chat(
        user_input,
        thread_id,
        include_metadata=True,
    ):
        # Enviar cada evento como JSON seguido de doble newline (formato SSE)
        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@app.post("/chat-stream")
async def chat_stream(req: ChatRequest):
    try:
        return StreamingResponse(
            stream_generator(req.user_input, req.thread_id),
            media_type="text/event-stream",  # SSE
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8000)
