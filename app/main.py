from contextlib import asynccontextmanager
from typing import Literal

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Request,
)
from pydantic import BaseModel, Field

from app.config import get_settings
from app.cordis import CordisRunner
from app.direct import DirectRunner
from app.harness import HarnessRunner


# ---------------------------------------------------------
# Requests
# ---------------------------------------------------------


class DirectRequest(BaseModel):
    message: str = Field(min_length=1)

    reasoning: str | None = None


class HarnessRequest(BaseModel):
    message: str = Field(min_length=1)

    session_id: str | None = None

    reasoning: str | None = None


class ToolDefineRequest(BaseModel):
    # New plugin:
    id_prefix: str | None = Field(
        default=None,
        pattern=r"^[a-z]{3,6}$",
    )

    # Existing plugin:
    plugin_id: str | None = None

    name: str = Field(min_length=1)

    purpose: str = Field(min_length=1)

    host_code: str | None = None

    client_code: str | None = None

    session_id: str | None = None

    reasoning: str | None = None


class ToolRunRequest(BaseModel):
    plugin_id: str = Field(min_length=1)

    package_id: str = Field(min_length=1)

    mode: Literal[
        "run",
        "update",
    ] = "run"

    session_id: str = Field(min_length=1)

    reasoning: str | None = None


class ToolPluginRequest(BaseModel):
    plugin_id: str = Field(min_length=1)

    session_id: str = Field(min_length=1)

    reasoning: str | None = None


# ---------------------------------------------------------
# App
# ---------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    app.state.direct = DirectRunner(
        settings
    )

    app.state.harness = HarnessRunner(
        settings
    )

    app.state.cordis = CordisRunner(
        app.state.harness
    )

    yield

    app.state.harness.close()


app = FastAPI(
    title="BridgeLLM",
    version="0.3.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------
# Health
# ---------------------------------------------------------


@app.get("/health")
def health():
    return {
        "status": "ok",
    }


# ---------------------------------------------------------
# Direct
# ---------------------------------------------------------


@app.post("/v1/direct")
def direct_chat(
    body: DirectRequest,
    request: Request,
):
    try:
        answer = request.app.state.direct.run(
            message=body.message,
            reasoning=body.reasoning,
        )

        return {
            "answer": answer,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


# ---------------------------------------------------------
# Harness
# ---------------------------------------------------------


@app.post("/v1/harness")
def harness_chat(
    body: HarnessRequest,
    request: Request,
):
    try:
        answer, session_id = (
            request.app.state.harness.run(
                message=body.message,
                session_id=body.session_id,
                reasoning=body.reasoning,
            )
        )

        return {
            "answer": answer,
            "session_id": session_id,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


# ---------------------------------------------------------
# Type 3: Cordis dynamic tools
# ---------------------------------------------------------


@app.get("/v1/tools")
def tools_list(
    request: Request,
    session_id: str = Query(
        min_length=1,
    ),
    reasoning: str | None = None,
):
    try:
        result = (
            request.app.state.cordis.list_plugins(
                session_id=session_id,
                reasoning=reasoning,
            )
        )

        return {
            "session_id": session_id,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@app.post("/v1/tools/define")
def tools_define(
    body: ToolDefineRequest,
    request: Request,
):
    try:
        result, session_id = (
            request.app.state.cordis.define(
                id_prefix=body.id_prefix,
                plugin_id=body.plugin_id,
                name=body.name,
                purpose=body.purpose,
                host_code=body.host_code,
                client_code=body.client_code,
                session_id=body.session_id,
                reasoning=body.reasoning,
            )
        )

        return {
            "session_id": session_id,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@app.post("/v1/tools/run")
def tools_run(
    body: ToolRunRequest,
    request: Request,
):
    try:
        result = (
            request.app.state.cordis.run(
                plugin_id=body.plugin_id,
                package_id=body.package_id,
                mode=body.mode,
                session_id=body.session_id,
                reasoning=body.reasoning,
            )
        )

        return {
            "session_id": body.session_id,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@app.post("/v1/tools/stop")
def tools_stop(
    body: ToolPluginRequest,
    request: Request,
):
    try:
        result = (
            request.app.state.cordis.stop(
                plugin_id=body.plugin_id,
                session_id=body.session_id,
                reasoning=body.reasoning,
            )
        )

        return {
            "session_id": body.session_id,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@app.post("/v1/tools/undefine")
def tools_undefine(
    body: ToolPluginRequest,
    request: Request,
):
    try:
        result = (
            request.app.state.cordis.undefine(
                plugin_id=body.plugin_id,
                session_id=body.session_id,
                reasoning=body.reasoning,
            )
        )

        return {
            "session_id": body.session_id,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc