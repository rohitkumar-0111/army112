from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import assistant, auth, cases, core_routes, emails, oversight
from seed_demo import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_all()
    yield


app = FastAPI(title="ADN · Indian Army Multi-Agent C2 API (Offline-First)", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(core_routes.router)
app.include_router(cases.router)
app.include_router(emails.router)
app.include_router(assistant.router)
app.include_router(oversight.router)
