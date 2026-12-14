
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from google import genai
from langfuse import get_client
from pydantic import BaseModel, Field

LANGFUSE_ENABLED = bool(
    os.getenv("LANGFUSE_PUBLIC_KEY")
    and os.getenv("LANGFUSE_SECRET_KEY")
)

langfuse = get_client() if LANGFUSE_ENABLED else None

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

gemini_client = (
    genai.Client(api_key=GEMINI_API_KEY)
    if GEMINI_API_KEY
    else None
)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

    if langfuse is not None:
        langfuse.flush()
        langfuse.shutdown()


app = FastAPI(
    title="Day18Lab Observable API",
    description="A deployable and observable FastAPI application",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def langfuse_request_tracing(request: Request, call_next):
    if langfuse is None:
        return await call_next(request)

    with langfuse.start_as_current_observation(
        as_type="span",
        name=f"{request.method} {request.url.path}",
        input={
            "method": request.method,
            "path": request.url.path,
        },
    ) as span:
        try:
            response = await call_next(request)

            output = {"status_code": response.status_code}

            if response.status_code >= 400:
                span.update(
                    output=output,
                    level="ERROR",
                    status_message=f"HTTP {response.status_code}",
                )
            else:
                span.update(output=output)

            return response

        except Exception as exc:
            span.update(
                level="ERROR",
                status_message=type(exc).__name__,
            )
            raise


@app.get("/")
def root():
    return {
        "message": "Day18Lab API is running",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/items")
def get_items():
    return {
        "items": [
            {"id": 1, "name": "Laptop"},
            {"id": 2, "name": "Keyboard"},
            {"id": 3, "name": "Mouse"},
        ]
    }


@app.post("/api/generate")
def generate(request: GenerateRequest):
    if gemini_client is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured",
        )

    try:
        if langfuse is not None:
            with langfuse.start_as_current_observation(
                as_type="generation",
                name="gemini-generation",
                model=GEMINI_MODEL,
                input={"prompt": request.prompt},
            ) as generation:

                response = gemini_client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=request.prompt,
                )

                usage = response.usage_metadata

                usage_details = {}
                if usage is not None:
                    usage_details = {
                        "input": usage.prompt_token_count or 0,
                        "output": usage.candidates_token_count or 0,
                    }

                result = response.text or ""

                generation.update(
                    output=result,
                    usage_details=usage_details,
                )

        else:
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=request.prompt,
            )
            result = response.text or ""

        return {
            "model": GEMINI_MODEL,
            "response": result,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini generation failed: {type(exc).__name__}",
        ) from exc
