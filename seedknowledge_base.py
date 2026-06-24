"""
Idempotent seed script — checks for existing records before inserting.
Run: python seed_knowledge_base.py
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "livestock_expert_system")

DISEASES = [
    # ─── CATTLE ───────────────────────────────────────────────────
    {
        "disease_name": "Bovine Respiratory Disease",
        "animal_types": ["cow", "cattle"],
        "symptoms": ["coughing", "nasal discharge", "fever", "labored breathing", "loss of appetite", "depression"],
        "causes": ["Bacterial infection (Mannheimia, Pasteurella)", "Viral (BVD, IBR, BRSV)", "Stress and overcrowding"],
        "severity": "high",
        "treatments": [
            "Administer broad-spectrum antibiotics (florfenicol, tulathromycin)",
            "Anti-inflammatory drugs (flunixin meglumine)",
            "Isolate the affected animal",
            "Ensure clean water and nutritious feed",
            "Vaccinate herd as preventive measure"
        ],
        "vet_required": True,
        "symptom_weights": {
            "coughing": 0.90,
            "nasal discharge": 0.85,
            "fever": 0.80,
            "labored breathing": 0.88,
            "loss of appetite": 0.60,
            "depression": 0.55
        }
    },
    {
        "disease_name": "Foot-and-Mouth Disease",
        "animal_types": ["cow", "cattle", "goat", "sheep", "pig"],
        "symptoms": ["blisters on hooves", "blisters in mouth", "excessive salivation", "lameness", "fever", "reluctance to move", "loss of appetite"],
        "causes": ["Foot-and-mouth disease virus (FMDV)", "Highly contagious viral infection", "Contact with infected animals or contaminated equipment"],
        "severity": "critical",
        "treatments": [
            "Immediately report to veterinary authorities (notifiable disease)",
            "Strict quarantine and biosecurity lockdown",
            "Supportive care: soft bedding, easy access to water",
            "Antiseptic foot baths",
            "Anti-inflammatory and pain relief medication"
        ],
        "vet_required": True,
        "symptom_weights": {
            "blisters on hooves": 0.95,
            "blisters in mouth": 0.95,
            "excessive salivation": 0.88,
            "lameness": 0.85,
            "fever": 0.75,
            "reluctance to move": 0.70,
            "loss of appetite": 0.60
        }
    },
    {
        "disease_name": "Mastitis",
        "animal_types": ["cow", "cattle", "goat", "sheep"],
        "symptoms": ["swollen udder", "hot udder", "painful udder", "abnormal milk", "reduced milk production", "fever", "depression"],
        "causes": ["Bacterial infection (Staphylococcus, Streptococcus, E. coli)", "Poor milking hygiene", "Teat injuries"],
        "severity": "moderate",
        "treatments": [
            "Intramammary antibiotic infusion",
            "Frequent milking to reduce pressure",
            "Apply warm compresses to affected quarters",
            "Strip out infected milk separately",
            "Improve milking hygiene and teat dipping"
        ],
        "vet_required": True,
        "symptom_weights": {
            "swollen udder": 0.95,
            "hot udder": 0.90,
            "painful udder": 0.88,
            "abnormal milk": 0.92,
            "reduced milk production": 0.80,
            "fever": 0.60,
            "depression": 0.50
        }
    },
    {
        "disease_name": "Bloat (Ruminal Tympany)",
        "animal_types": ["cow", "cattle", "goat", "sheep"],
        "symptoms": ["distended left abdomen", "discomfort", "kicking at abdomen", "labored breathing", "restlessness", "loss of appetite", "reduced rumination"],
        "causes": ["Excessive gas accumulation in rumen", "Grazing lush legume pastures", "Obstruction of esophagus", "Grain overload"],
        "severity": "high",
        "treatments": [
            "Pass stomach tube to release gas",
            "Anti-bloat agents (poloxalene, simethicone)",
            "Walk the animal to stimulate eructation",
            "Emergency trocarization in severe cases",
            "Restrict access to legume pastures"
        ],
        "vet_required": True,
        "symptom_weights": {
            "distended left abdomen": 0.95,
            "discomfort": 0.70,
            "kicking at abdomen": 0.85,
            "labored breathing": 0.80,
            "restlessness": 0.65,
            "loss of appetite": 0.55,
            "reduced rumination": 0.88
        }
    },

    # ─── POULTRY ──────────────────────────────────────────────────
    {
        "disease_name": "Newcastle Disease",
        "animal_types": ["poultry", "chicken", "turkey", "duck"],
        "symptoms": ["respiratory distress", "coughing", "sneezing", "nervous signs", "twisted neck", "greenish diarrhea", "sudden death", "drop in egg production"],
        "causes": ["Newcastle disease virus (NDV)", "Paramyxovirus", "Contact with infected birds or contaminated equipment"],
        "severity": "critical",
        "treatments": [
            "Report to animal health authorities immediately (notifiable disease)",
            "No specific treatment — supportive care only",
            "Strict quarantine of affected flock",
            "Emergency vaccination of exposed birds",
            "Implement strict biosecurity measures"
        ],
        "vet_required": True,
        "symptom_weights": {
            "respiratory distress": 0.85,
            "coughing": 0.80,
            "sneezing": 0.75,
            "nervous signs": 0.90,
            "twisted neck": 0.95,
            "greenish diarrhea": 0.85,
            "sudden death": 0.88,
            "drop in egg production": 0.78
        }
    },
    {
        "disease_name": "Coccidiosis",
        "animal_types": ["poultry", "chicken", "goat", "sheep", "cattle", "cow"],
        "symptoms": ["bloody diarrhea", "pale comb", "huddling", "ruffled feathers", "weight loss", "lethargy", "dehydration"],
        "causes": ["Eimeria species (protozoan parasites)", "Overcrowding and poor sanitation", "Wet litter conditions"],
        "severity": "moderate",
        "treatments": [
            "Administer anticoccidials (amprolium, toltrazuril)",
            "Add electrolytes to drinking water",
            "Improve litter management and ventilation",
            "Clean and disinfect housing",
            "Reduce stocking density"
        ],
        "vet_required": False,
        "symptom_weights": {
            "bloody diarrhea": 0.95,
            "pale comb": 0.80,
            "huddling": 0.70,
            "ruffled feathers": 0.72,
            "weight loss": 0.75,
            "lethargy": 0.65,
            "dehydration": 0.70
        }
    },
    {
        "disease_name": "Avian Influenza (Bird Flu)",
        "animal_types": ["poultry", "chicken", "turkey", "duck", "goose"],
        "symptoms": ["sudden high mortality", "respiratory distress", "swollen head", "cyanosis of comb and wattles", "greenish diarrhea", "nervous signs", "drop in egg production"],
        "causes": ["Influenza A virus (H5N1, H5N8 subtypes)", "Contact with wild birds", "Contaminated equipment, feed or water"],
        "severity": "critical",
        "treatments": [
            "Immediately notify veterinary and public health authorities",
            "Implement strict quarantine and movement controls",
            "Culling may be required under government directive",
            "Thorough disinfection of all facilities",
            "Personal protective equipment for handlers"
        ],
        "vet_required": True,
        "symptom_weights": {
            "sudden high mortality": 0.95,
            "respiratory distress": 0.85,
            "swollen head": 0.90,
            "cyanosis of comb and wattles": 0.92,
            "greenish diarrhea": 0.80,
            "nervous signs": 0.82,
            "drop in egg production": 0.75
        }
    },

    # ─── GOATS / SHEEP ────────────────────────────────────────────
    {
        "disease_name": "Peste des Petits Ruminants (PPR)",
        "animal_types": ["goat", "sheep"],
        "symptoms": ["high fever", "nasal discharge", "eye discharge", "mouth ulcers", "diarrhea", "pneumonia", "coughing", "depression"],
        "causes": ["Morbillivirus (related to rinderpest)", "Highly contagious — direct contact with infected animals", "Contaminated feed and water"],
        "severity": "critical",
        "treatments": [
            "No specific antiviral treatment — supportive care only",
            "Antibiotics to control secondary bacterial infections",
            "Oral rehydration therapy for diarrhea",
            "Strict quarantine of affected animals",
            "Emergency vaccination of at-risk animals"
        ],
        "vet_required": True,
        "symptom_weights": {
            "high fever": 0.88,
            "nasal discharge": 0.82,
            "eye discharge": 0.80,
            "mouth ulcers": 0.90,
            "diarrhea": 0.85,
            "pneumonia": 0.80,
            "coughing": 0.75,
            "depression": 0.65
        }
    },
    {
        "disease_name": "Enterotoxaemia (Pulpy Kidney Disease)",
        "animal_types": ["goat", "sheep"],
        "symptoms": ["sudden death", "convulsions", "staggering", "diarrhea", "bloated abdomen", "depression", "loss of appetite"],
        "causes": ["Clostridium perfringens type D toxin", "Overeating high-carbohydrate feeds", "Rapid change in diet"],
        "severity": "critical",
        "treatments": [
            "Administer antitoxin if available and caught early",
            "Reduce grain and concentrate feeding immediately",
            "Anti-inflammatory medication",
            "Vaccinate surviving animals and rest of flock",
            "Gradual dietary changes in future"
        ],
        "vet_required": True,
        "symptom_weights": {
            "sudden death": 0.92,
            "convulsions": 0.90,
            "staggering": 0.85,
            "diarrhea": 0.75,
            "bloated abdomen": 0.80,
            "depression": 0.60,
            "loss of appetite": 0.55
        }
    },

    # ─── PIGS ─────────────────────────────────────────────────────
    {
        "disease_name": "African Swine Fever",
        "animal_types": ["pig", "swine"],
        "symptoms": ["high fever", "loss of appetite", "reddening of skin", "hemorrhages", "vomiting", "diarrhea", "sudden death", "weakness", "labored breathing"],
        "causes": ["African swine fever virus (ASFV)", "Contact with infected pigs or contaminated pork products", "Infected ticks (Ornithodoros species)", "Contaminated feed"],
        "severity": "critical",
        "treatments": [
            "No vaccine or treatment available — report immediately to authorities",
            "Mandatory culling under government biosecurity protocols",
            "Strict quarantine and movement ban on affected farm",
            "Deep cleaning and disinfection of all facilities",
            "Compensation schemes may apply under national laws"
        ],
        "vet_required": True,
        "symptom_weights": {
            "high fever": 0.85,
            "loss of appetite": 0.70,
            "reddening of skin": 0.90,
            "hemorrhages": 0.95,
            "vomiting": 0.75,
            "diarrhea": 0.78,
            "sudden death": 0.92,
            "weakness": 0.68,
            "labored breathing": 0.72
        }
    },
    {
        "disease_name": "Porcine Reproductive and Respiratory Syndrome (PRRS)",
        "animal_types": ["pig", "swine"],
        "symptoms": ["respiratory distress", "coughing", "fever", "reproductive failure", "stillbirths", "loss of appetite", "skin discoloration", "weakness"],
        "causes": ["PRRS virus (Arterivirus)", "Direct contact with infected pigs", "Contaminated semen or equipment", "Airborne transmission"],
        "severity": "high",
        "treatments": [
            "Supportive care and anti-inflammatory medication",
            "Secondary bacterial infections treated with antibiotics",
            "Vaccination program using modified live vaccine",
            "Strict biosecurity and closed herd management",
            "Gilt acclimatization program before introduction"
        ],
        "vet_required": True,
        "symptom_weights": {
            "respiratory distress": 0.85,
            "coughing": 0.80,
            "fever": 0.75,
            "reproductive failure": 0.90,
            "stillbirths": 0.88,
            "loss of appetite": 0.65,
            "skin discoloration": 0.78,
            "weakness": 0.60
        }
    }
]


async def seed():
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db["diseases"]

    inserted = 0
    skipped = 0

    for disease in DISEASES:
        existing = await collection.find_one({"disease_name": disease["disease_name"]})
        if existing:
            print(f"  [SKIP] Already exists: {disease['disease_name']}")
            skipped += 1
        else:
            await collection.insert_one(disease)
            print(f"  [INSERT] Added: {disease['disease_name']}")
            inserted += 1

    print(f"\n✅ Seeding complete — {inserted} inserted, {skipped} skipped.")
    client.close()


if __name__ == "__main__":
    print(f"🌱 Seeding knowledge base into '{DB_NAME}'...\n")
    asyncio.run(seed())