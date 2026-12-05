import uvicorn

from .config import Settings
from .main import create_app
from .ws.voice import MAX_FRAME


if __name__ == "__main__":
    settings = Settings.from_env()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, access_log=False,
                ws_max_size=MAX_FRAME, ws_max_queue=16,
                log_level=settings.log_level.lower())
