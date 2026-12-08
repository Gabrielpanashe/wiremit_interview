from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.routers import customers, health, transfers

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Wiremit Transfers API")


@app.exception_handler(RequestValidationError)
def validation_error_handler(request: Request, exc: RequestValidationError):
    # The brief asks for 400 (not FastAPI's default 422) with a clear message.
    # Only validation errors are handled here; unexpected errors stay 500.
    messages = []
    for error in exc.errors():
        # loc looks like ("body", "amount"); drop the "body"/"query" prefix.
        field = ".".join(str(part) for part in error["loc"][1:])
        messages.append(f"{field}: {error['msg']}" if field else error["msg"])
    return JSONResponse(status_code=400, content={"detail": "; ".join(messages)})


app.include_router(health.router)
app.include_router(transfers.router)
app.include_router(customers.router)

# Mounted LAST: a mount at "/" matches every path, so if it came first it would
# hide the API routes. Same origin as the API, so no CORS setup is needed.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
