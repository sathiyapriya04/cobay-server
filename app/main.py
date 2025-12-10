from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.task_routes import router as task_router
from app.utils.scheduler import start_scheduler


app = FastAPI(
    title="Task Automation Backend",
    version="1.0.0",
)

# Basic CORS – adjust for your frontend URL
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # change to ["http://localhost:5173"] etc in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    start_scheduler()


@app.get("/")
async def root():
    return {"message": "Task Automation API is running"}


app.include_router(task_router)