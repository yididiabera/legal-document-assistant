from dotenv import load_dotenv

from app.api.app import app, settings

load_dotenv()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
