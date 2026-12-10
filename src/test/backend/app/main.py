from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from test.backend.app.api.routes.register import router as register_router
from test.backend.app.api.routes.login import router as login_router
from test.backend.app.api.routes.logout import router as logout_router
from test.backend.app.api.routes.refresh import router as refresh_router
from test.backend.app.api.routes.files.files import router as file_router

import test.backend.app.models
from test.backend.app.core.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(register_router)
app.include_router(login_router)
app.include_router(refresh_router)
app.include_router(logout_router)
app.include_router(file_router)
