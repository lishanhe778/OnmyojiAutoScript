# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
from pathlib import Path

from contextlib import asynccontextmanager

import argparse
import asyncio
import base64
import binascii
from hmac import compare_digest
from ipaddress import ip_address
from urllib.parse import urlsplit
from starlette import status
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from module.logger import logger
from module.config.utils import InvalidConfigName
from module.server.home_router import home_app
from module.server.script_router import script_app
from module.server.tool_router import tool_app
from module.server.setting import State
from module.server.main_manager import mm
from starlette.staticfiles import StaticFiles


@asynccontextmanager
async def lifespan(app: FastAPI):
    await on_startup()
    push_task = asyncio.create_task(mm.push_data_handle())
    try:
        yield
    finally:
        push_task.cancel()
        await asyncio.gather(push_task, return_exceptions=True)
        await on_shutdown()

app = FastAPI(
    title='OAS',
    description='OAS web service',
    version='0.0.0',
    lifespan=lifespan,
)

class WebAccessControl:
    def __init__(self, app, state):
        self.app = app
        self.state = state

    async def __call__(self, scope, receive, send):
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        password = self.state.web_password
        scheme, _, credentials = headers.get("authorization", "").partition(" ")
        scheme = scheme.lower()
        origin = headers.get("origin")
        try:
            origin_ok = (headers.get("sec-fetch-site") != "cross-site"
                         and (not origin or urlsplit(origin).netloc == headers.get("host")))
        except ValueError:
            origin_ok = False
        allowed = False
        if password and (scheme == "bearer" or origin_ok):
            if scheme == "basic":
                try:
                    credentials = base64.b64decode(credentials, validate=True).decode("utf-8").partition(":")[2]
                except (binascii.Error, UnicodeError, ValueError):
                    credentials = ""
            if scheme in {"basic", "bearer"}:
                allowed = compare_digest(credentials.encode("utf-8"), password.encode("utf-8"))
        elif not password and origin_ok:
            client = scope.get("client")
            try:
                allowed = bool(client and ip_address(client[0]).is_loopback)
            except ValueError:
                pass
        if allowed:
            await self.app(scope, receive, send)
        elif scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
        else:
            response = JSONResponse(
                {"detail": "Authentication required" if password else "Local access only"},
                status_code=401 if password else 403,
                headers={"WWW-Authenticate": 'Basic realm="OAS"'} if password else None,
            )
            await response(scope, receive, send)


app.state.web_password = State.deploy_config.Password
app.add_middleware(WebAccessControl, state=app.state)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(home_app)
app.include_router(script_app)
app.include_router(tool_app)

annotator_static_dir = Path(__file__).resolve().parent / "web" / "annotator" / "static"


class NoCacheStaticFiles(StaticFiles):
    """
    静态资源响应加 Cache-Control: no-cache：
    浏览器仍可缓存，但每次都携带 ETag 回源校验，未变更返回 304。
    StaticFiles 默认不下发 Cache-Control，Edge 等按启发式缓存旧 JS，
    前端更新后页面会继续执行旧脚本（表现为控件读不到数据/点了没反应）。
    """

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


if annotator_static_dir.exists():
    app.mount("/tool/annotator/static", NoCacheStaticFiles(directory=str(annotator_static_dir)), name="annotator_static")


async def on_startup():
    """
    app.state 的生命周期在定义app的时候就有了
    :return:
    """
    logger.info('OAS web service startup done')
    if app.state.script_instances:
        await mm.restart_processes(app.state.script_instances)


async def on_shutdown():
    for process in list(mm.script_process.values()):
        await process.stop()
    logger.info('OAS web service shutdown done')


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Internal Server Error: ", exc_info=True)

    message = ', '.join(str(arg) for arg in exc.args) if exc.args else str(exc)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            'message': message
        },
    )


@app.exception_handler(InvalidConfigName)
async def invalid_config_name(request: Request, exc: InvalidConfigName):
    return JSONResponse({"detail": str(exc)}, status_code=400)


def fastapi_app():
    parser = argparse.ArgumentParser(description="OAS web service")
    parser.add_argument(
        "-k", "--key", type=str, help="Password of OAS. No password by default"
    )
    parser.add_argument(
        "--cdn",
        action="store_true",
        help="Use jsdelivr cdn for pywebio static files (css, js). Self host cdn by default.",
    )
    parser.add_argument(
        "--run",
        nargs="+",
        type=str,
        help="Run OAS by config names on startup",
    )
    args, _ = parser.parse_known_args()
    app.state.web_password = args.key or State.deploy_config.Password
    # ------------------------------------------------------------------------------------------------------------------

    runs = None
    if args.run:
        runs = args.run
    elif State.deploy_config.Run:
        # TODO: refactor poor_yaml_read() to support list
        tmp = State.deploy_config.Run.split(",")
        runs = [l.strip(" ['\"]") for l in tmp if len(l)]
    # ------------------------------------------------------------------------------------------------------------------
    app.state.script_instances = runs

    return app
