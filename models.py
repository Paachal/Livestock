from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime


class DiagnoseRequest(BaseModel):
    description: str = Field(..., min_length=5, description="Free-text symptom description")
    animal_type: str = Field(..., description="Type of animal (cow, goat, sheep, poultry, pig)")


class ExtractedSymptoms(BaseModel):
    animal_type: str
    symptoms: List[str]
    duration_days: Optional[int] = None
    severity_hint: Optional[str] = None


class DiseaseDocument(BaseModel):
    disease_name: str
    animal_types: List[str]
    symptoms: List[str]
    causes: List[str]
    severity: str
    treatments: List[str]
    vet_required: bool
    symptom_weights: Dict[str, float]


class DiagnosisResult(BaseModel):
    rank: int
    disease: str
    confidence: float
    severity: str
    causes: List[str]
    treatments: List[str]
    vet_required: bool


class InputSummary(BaseModel):
    animal: str
    symptoms: List[str]
    duration: Optional[int] = None


class DiagnoseResponse(BaseModel):
    input_summary: InputSummary
    diagnoses: List[DiagnosisResult]
    disclaimer: str = "This is an AI-assisted first-response tool. Always consult a licensed veterinarian."


class DiagnosisLog(BaseModel):
    timestamp: datetime
    animal_type: str
    description: str
    extracted_symptoms: List[str]
    top_diagnosis: Optional[str]
    confidence: Optional[float]