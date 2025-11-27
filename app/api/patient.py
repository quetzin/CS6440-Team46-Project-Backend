from datetime import datetime
from typing import Dict, List, Optional
from fastapi.responses import JSONResponse
from fastapi import APIRouter, HTTPException
from starlette.requests import Request
from app.api.observation import observations_db
# from api.monitoring import monitored_labs
from app.services.auth import BASE_URL
# from utils.labs import generate_fake_labs
from fhir.resources.patient import Patient
import httpx

router = APIRouter()

def format_patient_name(patient: Dict) -> str:
  names = patient.get("name", [])
  if not names:
    return "Unknown"
  name = names[0]
  prefix = " ".join(name.get("prefix", []))
  given = " ".join(name.get("given", []))
  family = name.get("family", "")
  full_name = " ".join(part for part in [prefix, given, family] if part)
  return full_name.strip() or "Unknown"

def calculate_age(birth_date: Optional[str]) -> Optional[int]:
  if not birth_date:
    return None
  birth_date = datetime.strptime(birth_date, "%Y-%m-%d")
  age = (datetime.now() - birth_date).days // 365
  return age

def calculate_status(vitals: Dict[str, Optional[float]]) -> str:

  status = "normal"
  heart_rate = vitals.get("heartRate")
  bp_sys = vitals.get("bpSys")
  bp_dia = vitals.get("bpDia")
  oxygen = vitals.get("spo2")
  resp_rate = vitals.get("respRate")
  temp = vitals.get("temp")

  # Logic to calculate status based on vitals
  if heart_rate >= 130 or heart_rate <= 50:
    status = "critical"
  elif 50 < heart_rate < 60:
    status = "abnormal"
  elif 100 < heart_rate < 130:
    status = "abnormal"

  if bp_sys >= 140 or bp_sys <= 80:
    status = "critical"
  elif 80 < bp_sys < 90:
    status = "abnormal"
  elif 120 < bp_sys < 140:
    status = "abnormal"

  if bp_dia >= 100 or bp_dia <= 50:
    status = "critical"
  elif 50 < bp_dia < 60:
    status = "abnormal"
  elif 80 < bp_dia < 100:
    status = "abnormal"

  if oxygen <= 80:
    status = "critical"
  elif 80 < oxygen < 90:
    status = "abnormal"

  if resp_rate >= 25 or resp_rate <= 10:
    status = "critical"
  elif 10 < resp_rate < 12:
    status = "abnormal"
  elif 18 < resp_rate < 25:
    status = "abnormal"

  if temp >= 103 or temp <= 92:
    status = "critical"
  elif 92 < temp < 97.8:
    status = "abnormal"
  elif 99.1 < temp < 103:
    status = "abnormal"

  return status

# Get all patients
@router.get("/patients")
async def get_patients(request: Request):

  # check cache first
  if hasattr(request.app.state, "patient_cache"):
    return JSONResponse(request.app.state.patient_cache)

  token = request.session.get("token")
  if not token:
    raise HTTPException(status_code=401, detail="No SMART token found")

  headers = {
    "Authorization": f"Bearer {token['access_token']}",
    "Accept": "application/fhir+json"
  }

  async with httpx.AsyncClient() as client:
    resp = await client.get(f"{BASE_URL}/Patient?_sort=_id&_count=16", headers=headers)
    resp.raise_for_status()
    bundle = resp.json()

    patients = []
    for entry in bundle.get("entry", []):
      patient = entry["resource"]
      pid = str(patient["id"])

      # Calculate age
      birth_date = patient.get("birthDate")
      age = calculate_age(birth_date)

      # Get the sex (gender in FHIR)
      sex = patient.get("gender", "Unknown")

      #TODO: Replace the code below with an actual request
      # Fetch vitals (replace with an actual fetch from the EHR system)
      import random
      vitals = {
        "heartRate": random.randint(80, 140),
        "bpSys": random.randint(90, 160),
        "bpDia": random.randint(60, 100),
        "spo2": random.randint(85, 100),
        "respRate": random.randint(12, 30),
        "temp": round(random.uniform(92, 103), 1)
      }
      #TODO: Replace the code above with an actual request

      # Fetch weight from Observation
      weight_lb = None
      weight_resp = await client.get(f"{BASE_URL}/Observation?patient={pid}&category=vital-signs&code=29463-7&_count=1", headers=headers)
      weight_resp.raise_for_status()
      weight_data = weight_resp.json().get("entry", [])
      if weight_data:
        weight_lb = "%.2f" % weight_data[0].get("resource", {}).get("valueQuantity", {}).get("value")

      # Fetch lab results
      labs = []
      labs_resp = {}
      LABS = ["89579-7", "19224-5", "32693-4", "11558-4", "2703-7", "2019-8", "30934-4"] # LOINC CODES

      #for lab in LABS:
      #labs_resp = await client.get(f"{BASE_URL}/Observation?patient={pid}&category=laboratory&_count=5&code={lab}", headers=headers)
      labs_resp = await client.get(f"{BASE_URL}/Observation?patient={pid}&category=laboratory&_count=5", headers=headers)

      labs_resp.raise_for_status()
      labs_data = labs_resp.json().get("entry", [])
      for lab_entry in labs_data:
        lab_resource = lab_entry.get("resource", {})
        lab_name = lab_resource.get("code", {}).get("text")
        lab_value = lab_resource.get("valueQuantity", {}).get("value")
        lab_unit = lab_resource.get("valueQuantity", {}).get("unit")
        lab_date = lab_resource.get("effectiveDateTime")

        if lab_name and lab_value is not None:
          labs.append({
            "name": lab_name,
            "value": lab_value,
            "unit": lab_unit,
            "date": lab_date
          })

      #TODO: Replace the code below with an actual request
      # Fetch vitals (replace with an actual fetch from the EHR system)
      '''labs = {
        "mixedVenousO2": random.randint(80, 140),
        "lactate": random.randint(90, 160),
        "pH": random.randint(60, 100),
        "pO2": random.randint(85, 100),
        "pCO2": random.randint(12, 30),
        "bnp": round(random.uniform(35.0, 39.5), 1)
      }'''
      #TODO: Replace the code above with an actual request

      time_series = {
          'Current': [{'time': '2025-09-11T14:30:00Z', 'value': 123}, {'time': '2025-09-12T14:30:00Z', 'value': 123}, {'time': '2025-09-13T14:30:00Z', 'value': 123}],
          'Predicted': [{'time': '2025-09-11T14:30:00Z', 'value': 1}]
        }

      # Calculate status based on vitals and labs
      status = calculate_status(vitals)

      patients.append({
        "id": pid,
        "name": format_patient_name(patient),
        "age": age,
        "sex": sex,
        "weightLb": weight_lb or "Not Available",
        "status": status,
        "vitals": vitals,
        "latestLabs": labs or "Not Available",
        "timeSeries": time_series
      })

  # Store first request in app state (IN-MEMORY CACHE)
  request.app.state.patient_cache = patients

  return JSONResponse(patients)

@router.get("/patients/{pid}")
async def get_patient_by_id(pid: str, request: Request):
  # ensure cache exists
  cache = getattr(request.app.state, "patient_cache", None)
  if cache is None:
    raise HTTPException(404, "Patient list not loaded yet. Call /patients first.")

  # search cache
  for patient in cache:
    if patient["id"] == pid:
      return patient

  raise HTTPException(404, "Patient not found")

# Temporary patient list
patients_db: List[Patient] = []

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