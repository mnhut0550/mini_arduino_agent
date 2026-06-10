import asyncio
import json
import os
import queue as queue_module
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from .schema import (
    InvokeRequest, InvokeResponse,
    GenerateTitleRequest, GenerateTitleResponse,
    FixCodeRequest, FixCodeResponse,
)
from .supervisor_agent import SupervisorAgent
from .title_agent import TitleAgent


#// FastAPI lifespan — init/teardown agent on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting agents...")
    SupervisorAgent.initialize()
    print("Agents ready.")
    yield
    print("Agent service shutting down.")


app = FastAPI(
    title="Agent Service",
    description="AI Agent",
    version="1.0.0",
    lifespan=lifespan,
)


#// POST /invoke — run agent, return reply
@app.post("/invoke", response_model=InvokeResponse)
async def invoke(request: InvokeRequest):
    try:
        # Run blocking LangGraph invocation in thread pool — không block event loop
        reply = await asyncio.to_thread(
            SupervisorAgent.invoke,
            message=request.message,
            user_id=request.user_id,
            session_id=request.session_id,
            message_id=request.message_id,
        )
        return InvokeResponse(reply=reply)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



#// POST /stream — run agent, stream step events + reply tokens
@app.post("/stream")
async def stream_invoke(request: InvokeRequest):
    step_queue = queue_module.Queue()
    result_holder: dict = {}

    def _run():
        try:
            reply = SupervisorAgent.invoke_with_stream(
                message=request.message,
                user_id=request.user_id,
                session_id=request.session_id,
                message_id=request.message_id,
                step_queue=step_queue,
            )
            result_holder["reply"] = reply
        except Exception as exc:
            result_holder["error"] = str(exc)
        finally:
            step_queue.put(None)  # sentinel

    async def generate():
        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

        # Forward step events as they arrive
        while True:
            item = await asyncio.to_thread(step_queue.get)
            if item is None:
                break
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

        if "error" in result_holder:
            yield f"data: {json.dumps({'event': 'error', 'message': result_holder['error']})}\n\n"
            return

        reply = result_holder.get("reply", "")

        # Chunk reply để simulate token streaming (6 chars/chunk, 15ms delay)
        CHUNK = 6
        for i in range(0, len(reply), CHUNK):
            chunk = reply[i:i + CHUNK]
            yield f"data: {json.dumps({'event': 'token', 'token': chunk}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.015)

        yield f"data: {json.dumps({'event': 'done', 'message_id': request.message_id})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


#// POST /generate-title — generate session title
@app.post("/generate-title", response_model=GenerateTitleResponse)
async def generate_title(request: GenerateTitleRequest):
    try:
        title = await asyncio.to_thread(TitleAgent.generate, request.message)
        return GenerateTitleResponse(title=title)
    except Exception as e:
        return GenerateTitleResponse(title=request.message[:50])


#// POST /fix-code — fix compile errors
@app.post("/fix-code", response_model=FixCodeResponse)
async def fix_code(request: FixCodeRequest):
    try:
        result = await SupervisorAgent.fix_code(
            session_id=request.session_id,
            code_source=request.code_source,
            errors=request.errors,
            board=request.board,
        )
        return FixCodeResponse(
            fixed_code=result.get("fixed_code"),
            explanation=result.get("explanation"),
        )
    except Exception as e:
        return FixCodeResponse(fixed_code=None, explanation=str(e))


#// GET /health — health check
@app.get("/health")
def health():
    return {"status": "ok"}
