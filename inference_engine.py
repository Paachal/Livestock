from typing import List, Dict, Any
from models import ExtractedSymptoms, DiagnosisResult
from database import get_diseases_collection

FALLBACK_DIAGNOSIS = DiagnosisResult(
    rank=1,
    disease="No Confident Match Found",
    confidence=0.0,
    severity="unknown",
    causes=["Insufficient symptom data for confident diagnosis"],
    treatments=[
        "Isolate the affected animal immediately",
        "Ensure clean water and adequate nutrition",
        "Monitor vital signs (temperature, breathing, appetite)",
        "Document all observed symptoms with timestamps",
        "Contact a licensed veterinarian for proper examination"
    ],
    vet_required=True
)


def _normalize(text: str) -> str:
    return text.lower().strip()


def _symptom_overlap_score(
    extracted: List[str],
    disease_weights: Dict[str, float]
) -> float:
    """
    Confidence = sum of weights for matched symptoms / sum of all weights in disease.
    Uses fuzzy substring matching to handle phrasing variations.
    """
    if not disease_weights:
        return 0.0

    total_weight = sum(disease_weights.values())
    if total_weight == 0:
        return 0.0

    matched_weight = 0.0
    normalized_extracted = [_normalize(s) for s in extracted]

    for disease_symptom, weight in disease_weights.items():
        ds_norm = _normalize(disease_symptom)
        for user_symptom in normalized_extracted:
            # Match if either contains the other (handles plurals and short phrases)
            if ds_norm in user_symptom or user_symptom in ds_norm:
                matched_weight += weight
                break

    return matched_weight / total_weight


async def run_inference(extracted: ExtractedSymptoms) -> List[DiagnosisResult]:
    """
    Match extracted symptoms against the disease knowledge base.
    Returns top 3 matches with confidence >= 15%, or fallback if none qualify.
    """
    collection = get_diseases_collection()
    animal = _normalize(extracted.animal_type)

    # Filter diseases by animal type
    cursor = collection.find({
        "animal_types": {"$elemMatch": {"$regex": f"^{animal}$", "$options": "i"}}
    })
    diseases = await cursor.to_list(length=100)

    if not diseases:
        # Broaden search to all diseases if no animal match
        cursor = collection.find({})
        diseases = await cursor.to_list(length=100)

    scored: List[Dict] = []
    for disease in diseases:
        weights = disease.get("symptom_weights", {})
        confidence = _symptom_overlap_score(extracted.symptoms, weights)
        if confidence >= 0.15:
            scored.append({
                "disease": disease["disease_name"],
                "confidence": round(confidence, 4),
                "severity": disease.get("severity", "unknown"),
                "causes": disease.get("causes", []),
                "treatments": disease.get("treatments", []),
                "vet_required": disease.get("vet_required", True),
            })

    if not scored:
        return [FALLBACK_DIAGNOSIS]

    # Sort by confidence descending, take top 3
    scored.sort(key=lambda x: x["confidence"], reverse=True)
    top_3 = scored[:3]

    results = []
    for i, item in enumerate(top_3, start=1):
        results.append(DiagnosisResult(rank=i, **item))

    return results