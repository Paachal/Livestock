import os
from datetime import datetime, timezone
from typing import List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

from database import connect_db, close_db, get_diseases_collection, get_logs_collection
from models import DiagnoseRequest, DiagnoseResponse, InputSummary
from gemini_extractor import extract_symptoms
from inference_engine import run_inference

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="Livestock Disease Expert System",
    description="AI-powered Knowledge-Based Expert System for livestock disease diagnosis",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/")
async def serve_frontend():
    return FileResponse("frontend/index.html")


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "Livestock Disease Expert System"
    }


@app.post("/api/diagnose", response_model=DiagnoseResponse)
async def diagnose(request: DiagnoseRequest):
    """
    Main diagnosis endpoint.
    1. Extracts structured symptoms via Gemini
    2. Runs weighted inference engine against knowledge base
    3. Logs result to MongoDB
    4. Returns ranked diagnoses
    """
    try:
        # Step 1: Extract symptoms via Gemini
        extracted = await extract_symptoms(request.description, request.animal_type)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Symptom extraction failed (Gemini API error): {str(e)}"
        )

    # Step 2: Run inference engine
    diagnoses = await run_inference(extracted)

    # Step 3: Log to MongoDB
    top = diagnoses[0] if diagnoses else None
    log_entry = {
        "timestamp": datetime.now(timezone.utc),
        "animal_type": request.animal_type,
        "description": request.description,
        "extracted_symptoms": extracted.symptoms,
        "top_diagnosis": top.disease if top else None,
        "confidence": top.confidence if top else None,
    }
    await get_logs_collection().insert_one(log_entry)

    # Step 4: Build response
    return DiagnoseResponse(
        input_summary=InputSummary(
            animal=extracted.animal_type,
            symptoms=extracted.symptoms,
            duration=extracted.duration_days
        ),
        diagnoses=diagnoses
    )


@app.get("/api/diseases")
async def get_diseases():
    """Return the full disease knowledge base."""
    collection = get_diseases_collection()
    diseases = await collection.find({}, {"_id": 0}).to_list(length=200)
    return {"count": len(diseases), "diseases": diseases}


@app.get("/api/logs")
async def get_logs():
    """Return the last 20 diagnosis logs."""
    collection = get_logs_collection()
    logs = await collection.find(
        {}, {"_id": 0}
    ).sort("timestamp", -1).limit(20).to_list(length=20)

    # Serialize datetime to ISO string
    for log in logs:
        if isinstance(log.get("timestamp"), datetime):
            log["timestamp"] = log["timestamp"].isoformat()

    return {"count": len(logs), "logs": logs}