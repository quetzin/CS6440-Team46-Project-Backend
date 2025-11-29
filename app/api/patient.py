from datetime import datetime
from typing import Dict, List, Optional
from fastapi.responses import JSONResponse
from fastapi import APIRouter, HTTPException
from starlette.requests import Request
from api.observation import observations_db
from api.monitoring import monitored_labs
from services.auth import BASE_URL
from utils.labs import generate_fake_labs
from fhir.resources.patient import Patient
from api.prediction import predict_timeseries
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

def calculate_status_labs(labs) -> str:

  status = "normal"

  trop_dte = ''
  mixed_dte = ''
  lac_dte = ''
  ph_dte = ''
  p02_dte = ''
  pC02_dte = ''
  bN_dte = ''

  trop = None
  mixed = None
  lac = None
  ph = None
  p02 = None
  pC02 = None
  bN = None

  # Logic to calculate status based on most recent lab
  # Get most recent lab first
  for lab in labs:
    match lab['name']:
      case "Troponin":
          if trop_dte == '':
            trop_dte = lab['date']
            trop = lab['value']
          elif trop_dte is not None and trop_dte < lab['date']:
            trop_dte = lab['date']
            trop = lab['value'] 
      case "Mixed Venous Oxygen Saturation":
          if mixed_dte == '':
            mixed_dte = lab['date']
            mixed = lab['value']
          elif mixed_dte is not None and mixed_dte < lab['date']:
            mixed_dte = lab['date']
            mixed = lab['value']
      case "Lactate":
          if lac_dte == '':
            lac_dte = lab['date']
            lac = lab['value']
          elif lac_dte is not None and lac_dte < lab['date']:
            lac_dte = lab['date']
            lac = lab['value'] 
      case "pH":
          if ph_dte == '':
            ph_dte = lab['date']
            ph = lab['value']
          elif ph_dte is not None and ph_dte < lab['date']:
            ph_dte = lab['date']
            ph = lab['value']
      case "pO2 Arterial":
          if p02_dte == '':
            p02_dte = lab['date']
            p02 = lab['value']
          elif p02_dte is not None and p02_dte < lab['date']:
            p02_dte = lab['date']
            p02 = lab['value'] 
      case "pCO2 Arterial":
          if pC02_dte == '':
            pC02_dte = lab['date']
            pC02 = lab['value']
          elif pC02_dte is not None and pC02_dte < lab['date']:
            pC02_dte = lab['date']
            pC02 = lab['value'] 
      case "B Natriuretic Peptide":
          if bN_dte == '':
            bN_dte = lab['date']
            bN = lab['value']
          elif bN_dte is not None and bN_dte < lab['date']:
            bN_dte = lab['date']
            bN = lab['value'] 
      case _: ''
    
  # Calculate based on thresholds provided by Dr. Hicks
  # 
  # Chemistry/Lab Category Critical Range
  #        
  # Troponin: >= 34
  # Mixed Venous Oxygen Saturation: < 60 or > 85
  # Lactate: >= 4
  # pH: < 7.3 or >= 7.6
  # pO2 Arterial: <= 60 
  # pCO2 Arterial: <= 30 or >= 60
  # B Natriuretic Peptide: >= 1000

  # Troponin: >= 34
  if trop is not None and trop >= 34:
    status = "critical"
  # Mixed Venous Oxygen Saturation: < 60 or > 85
  if mixed is not None and (mixed < 60 or mixed > 85):
    status = "critical"
  # Lactate: >= 4
  if lac is not None and lac >= 4:
    status = "critical"
  # pH: < 7.3 or >= 7.6
  if ph is not None and (ph <= 7.3 or ph >= 7.6):
    status = "critical"
  # pO2 Arterial: <= 60 
  if p02 is not None and p02 <= 60:
    status = "critical"
  # pCO2 Arterial: <= 30 or >= 60
  if pC02 is not None and (pC02 <= 30 or pC02 >= 60):
    status = "critical"
  # B Natriuretic Peptide: >= 1000
  if bN is not None and bN >= 1000:
    status = "critical"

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

    # This call is going to return the defined CS6440 Team 46's list of patients that we are going to use
    # for our final app testing. We created our own data within https://r4.smarthealthit.org/ with a suffix
    # of T46 for each patient. Since this is a shared instance, we had to come up with a key that we could
    # use to retrieve our data. This data will be preloaded with the shock/emergency labs provided by our
    # mentors. Note: Our ICU unit consists of 16 beds, hence we can only retrieve 16 patients at any given
    # time. This is simulated data.
    resp = await client.get(f"{BASE_URL}/Patient?_sort=_id&_count=16&name:contains=%20T46", headers=headers) 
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

      # Fetch vitals (replace with an actual fetch from the EHR system)
      # Since we are simulating the ICU unit here, we are randomly generating current/real time
      # vitals for the patient
      import random
      vitals = {
        "heartRate": random.randint(80, 140),
        "bpSys": random.randint(90, 160),
        "bpDia": random.randint(60, 100),
        "spo2": random.randint(85, 100),
        "respRate": random.randint(12, 30),
        "temp": round(random.uniform(92, 103), 1)
      }

      # Fetch weight from Observation
      weight_lb = None
      weight_resp = await client.get(f"{BASE_URL}/Observation?patient={pid}&category=vital-signs&code=29463-7&_count=1", headers=headers)
      weight_resp.raise_for_status()
      weight_data = weight_resp.json().get("entry", [])
      if weight_data:
        weight_lb = "%.2f" % weight_data[0].get("resource", {}).get("valueQuantity", {}).get("value")

      # Fetch lab results
      labs = []
      time_series = {}
      labs_results = []
      labs_resp = {}

      # Per assignment's scope, our app will focus on 7 Shocking/Emergency labs in the ICU unit
      # Troponin - 89579-7
      # Mixed Venous Oxygen Saturation - 19224-5
      # Lactate - 32693-4
      # pH - 11558-4
      # pO2 Arterial - 2703-7
      # pCO2 Arterial - 2019-8
      # B Natriuretic Peptide - 30934-4      
      LABS = ["89579-7", "19224-5", "32693-4", "11558-4", "2703-7", "2019-8", "30934-4"] # LOINC CODES

      for lab in LABS:
        #labs_resp += await client.get(f"{BASE_URL}/Observation?patient={pid}&category=laboratory&_count=5", headers=headers)
        # Save all 7 different labs into a list of dictionaries. += does not work for Python dictionary
        labs_resp = await client.get(f"{BASE_URL}/Observation?patient={pid}&category=laboratory&_count=5&code={lab}", headers=headers)
        labs_results.append(labs_resp)

      for lab_resp in labs_results:
        #Reset labs_time_series for a new lab
        labs_time_series = []
        lab_resp.raise_for_status()
        labs_data = lab_resp.json().get("entry", [])
        for lab_entry in labs_data:
          lab_resource = lab_entry.get("resource", {})
          lab_name = lab_resource.get("code", {}).get("coding")[0]['display'] # Coding dict has 3 keys (system, code, and display, which is the name of lab)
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

            labs_time_series.append({
              "time": lab_date,
              "value": lab_value   
            })

        # Add labs to time series
        if len(labs_data) > 0:
          # Short Lab Names for better display in Front-End
          match lab_name:
            case "Mixed Venous Oxygen Saturation":
                lab_name = "Mixed VOS"
            case "B Natriuretic Peptide":
                lab_name = "B Natr Peptide"
            case _: lab_name
          time_series[lab_name] = labs_time_series
      
      #Add ML Prediction tab here. Replace time for future time and value with ML function returned variable
      ml_time_series_dict = {}
      ml_time_series_dict["timeSeries"] = time_series
      ml_time_series_result = predict_timeseries(ml_time_series_dict)

      # Patient status. We will check both vitals and labs
      # If based on vitals this patient is Abnormal or Critical, then no need
      # to check labs. If the patient based on vitals is Normal or Abnormal,
      # we still need to check for lab results to see if it falls into Critical
      # based on that parameter

      # Calculate status based on vitals first
      status = calculate_status(vitals)

      # Calculate status based on labs next. 
      # If the patient is already in critical condition, no need to check labs as he/she
      # is already in red. Otherwise, look for labs that are in a critical range and set
      # the patient's status accordingly.
      if status != "critical":
        status = calculate_status_labs(labs)

      patients.append({
        "id": pid,
        "name": format_patient_name(patient),
        "age": age,
        "sex": sex,
        "weightLb": weight_lb or "Not Available",
        "status": status,
        "vitals": vitals,
        "latestLabs": labs or "Not Available",
        "timeSeries": ml_time_series_result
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