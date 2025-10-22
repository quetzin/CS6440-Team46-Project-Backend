from typing import List
from fhir.resources.patient import Patient
from fastapi import APIRouter, HTTPException
from api.observation import observations_db
from api.monitoring import monitored_labs

router = APIRouter()

# Temporary patient list
patients_db: List[Patient] = []

# Get all patients
@router.get("/patients/", response_model=List[Patient])
async def get_all_patients():
  return patients_db

# Create a patient
@router.post("/patient")
async def create_patient(patient: Patient):
  patients_db.append(patient)
  return {"message": "Patient stored", "id": patient.id}

# Get a patient's lab results
@router.get("/patient/{patient_id}/labs", response_model=List[dict])
def get_patient_labs(patient_id: str):
  # Check if the patient exists
  patient = next((p for p in patients_db if p.id == patient_id), None)
  if not patient:
    raise HTTPException(status_code=404, detail="Patient not found")

  # Filter labs (Observations with category=laboratory and correct subject)
  patient_labs = []
  for obs in observations_db:
    # Some observations may have its category or subject missing
    category = obs.category[0].coding[0].code if obs.category else None
    subject_ref = obs.subject.reference if obs.subject else None

    if category == "laboratory" and subject_ref == f"Patient/{patient_id}":
      
      #TODO: Explore sending the lab monitoring status from this endpoint. \
      # Currently throws a TypeError: 'Observation' object does not \
      # support item assignment for obs["monitored"] = True
      '''lab_code = obs.code.coding[0].code
      if lab_code in monitored_labs.get(patient_id, []):
        obs["monitored"] = True
      else:
        obs["monitored"] = False'''

      patient_labs.append(obs.model_dump()) # Convert Pydantic model to model_dump

  return patient_labs