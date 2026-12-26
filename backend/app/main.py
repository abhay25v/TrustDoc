from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import process_and_store_document, router
from app.config import CORS_ORIGINS, PAGES_DIR
from app.database import init_db, list_documents
from app.samples.generator import ensure_sample_file

INITIAL_SEED_SCENARIOS = [
    "clean_bank_statement",
    "missing_information",
    "contradictory_sections",
    "incorrect_total",
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    # Seed the 4 core hackathon demo scenarios on first launch if DB is empty
    if not list_documents(limit=1):
        for scenario_id in INITIAL_SEED_SCENARIOS:
            sample_path, mime, info = ensure_sample_file(scenario_id)
            process_and_store_document(
                file_path=sample_path,
                filename=info.filename,
                file_type=mime,
                sample_scenario=scenario_id,
            )
    yield


app = FastAPI(
    title="TrustDoc AI – Zero Silent Errors",
    description="Document intelligence reliability and verification engine for BharatGen Patram 1.5.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/pages", StaticFiles(directory=str(PAGES_DIR)), name="pages")
app.include_router(router)
