from fastapi import FastAPI
from apps.auth.views import auth_routers
from apps.twits.views import twit_routers

app = FastAPI(title="Twit Bazar API", version="1.0.0")

app.include_router(auth_routers)
app.include_router(twit_routers)


@app.get("/")
async def root():
    return {
        "message": "Welcome to Twit Bazar API",
        "docs": "/docs",
        "redoc": "/redoc"
    }