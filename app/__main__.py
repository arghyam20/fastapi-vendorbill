"""Run the FastAPI application via `python -m app`."""

import uvicorn


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=1001, reload=True)
