from typing import List, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

# Temporary monitored labs per patient (to be stored in DB later)
monitored_labs: Dict[str, List[str]] = {}

# MonitoredLab type definition
class MonitoredLab(BaseModel):
  lab_code: str  # e.g. "2339-0" AKA the lab's category ID
  display: str = None  # optional display name
  department: str = None  # optional for future expansion
  lab_id: str = None # Track lab ID

# Get monitored labs for a patient
@router.get("/patient/{patient_id}/labs/monitored", response_model=List[str])
async def get_monitored_labs(patient_id: str):
  return monitored_labs.get(patient_id, [])

# Monitor a lab for a patient
@router.post("/patient/{patient_id}/labs/monitored")
async def add_monitored_lab(patient_id: str, lab: MonitoredLab):
  lab_list = monitored_labs.setdefault(patient_id, [])
  if lab.lab_code not in lab_list:
    lab_list.append(lab.lab_code)
  return {"message": f"Lab {lab.lab_code} is now monitored for patient {patient_id}"}

# Stop monitoring a lab for a patient
@router.delete("/patient/{patient_id}/labs/monitored/{lab_code}")
async def remove_monitored_lab(patient_id: str, lab_code: str):
  if patient_id not in monitored_labs or lab_code not in monitored_labs[patient_id]:
    raise HTTPException(status_code=404, detail="Lab code not found for this patient")
  monitored_labs[patient_id].remove(lab_code)
  return {"message": f"Lab {lab_code} removed from monitored list for patient {patient_id}"}
