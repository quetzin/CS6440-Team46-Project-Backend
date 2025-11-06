# FastAPI Backend for EMR Dashboard

## Project Structure
```
app/
├── api/
│   ├── observation.py    # Lab retrevial (Needs refactoring)
│   ├── monitoring.py     # Patient monitoring (Needs refactoring)
│   ├── patients.py       # Patient retrevial (Needs refactoring)
│   └── prediction.py     # ML Prediction API
├── services/
│   └── auth.py           # SMART on FHIR/Auth logic
├── utils/
│   ├── labs.py           # Lab helper functions
│   └── filter.py         # Filter helper functions
└── main.py               # Entry point
```

## Quick start
```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Endpoints
```
http://127.0.0.1:8000/docs      # API's web UI
http://127.0.0.1:8000/login     # Dummy login - redirects to frontend
http://127.0.0.1:8000/launch    # HAPI FHIR Launcher entry point
http://127.0.0.1:8000/authorize # Auth entrypoint
http://127.0.0.1:8000/callback  # Auth callback

```

# Most information below requires refactoring:
Use the following below for data creation:

## Creating a Patient (ID 12345)
```bash
curl -X POST "http://127.0.0.1:8000/api/patient" \
  -H "Content-Type: application/json" \
  -d '{
    "resourceType": "Patient",
    "id": "12345",
    "name": [{"use": "official", "family": "Doe", "given": ["John"]}],
    "gender": "male",
    "birthDate": "1980-01-01"
  }'
```

## Creating a Lab For a Patient (ID 12345)
```bash

Lab using effectiveDateTime:

curl -X POST "http://127.0.0.1:8000/api/observation" \
  -H "Content-Type: application/json" \
  -d '{
    "resourceType": "Observation",
    "id": "lab1",
    "status": "final",
    "effectiveDateTime": "2025-10-22T08:15:00Z",
    "category": [{
      "coding": [{
        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
        "code": "laboratory"
      }]
    }],
    "code": {
      "coding": [{
        "system": "http://loinc.org",
        "code": "2339-0",
        "display": "Glucose [Mass/volume] in Blood"
      }]
    },
    "subject": {
      "reference": "Patient/12345"
    },
    "valueQuantity": {
      "value": 100,
      "unit": "mg/dL"
    }
  }'

Lab using effectivePeriod:

curl -X POST "http://127.0.0.1:8000/api/observation" \
  -H "Content-Type: application/json" \
  -d '{
  "resourceType": "Observation",
  "id": "urine-protein-24h",
  "status": "final",
  "category": [
    {
      "coding": [
        {
          "system": "http://terminology.hl7.org/CodeSystem/observation-category",
          "code": "laboratory",
          "display": "Laboratory"
        }
      ]
    }
  ],
  "code": {
    "coding": [
      {
        "system": "http://loinc.org",
        "code": "2889-4",
        "display": "Protein [Mass/time] in 24 hour Urine"
      }
    ],
    "text": "24-hour Urine Protein"
  },
  "subject": {
    "reference": "Patient/12345"
  },
  "effectivePeriod": {
    "start": "2025-10-21T07:00:00Z",
    "end": "2025-10-22T07:00:00Z"
  },
  "issued": "2025-10-22T09:00:00Z",
  "valueQuantity": {
    "value": 160,
    "unit": "mg/24hr",
    "system": "http://unitsofmeasure.org",
    "code": "mg/24hr"
  },
  "interpretation": [
    {
      "coding": [
        {
          "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
          "code": "H",
          "display": "High"
        }
      ]
    }]
  }'
```

## Monitor a Lab For a Patient (ID 12345)
```bash
curl -X POST "http://127.0.0.1:8000/api/patient/12345/labs/monitored" \
  -H "Content-Type: application/json" \
  -d '{
    "lab_code": "2339-0",
    "display": "Glucose [Mass/volume] in Blood",
    "department": "ICU"
    }'
```

## Stop Monitoring a Lab For a Patient (ID 12345)
```bash
curl -X DELETE "http://127.0.0.1:8000/api/patient/12345/labs/monitored/2339-0" \
  -H "Content-Type: application/json"
```

## Create a Lab/Observation Bundle
```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/api/observations/bundle' \
  -H 'Content-Type: application/json' \
  -d '{
  "bundle_id": "1",
  "lab_codes": [
    "2339-0", "2889-4"
  ],
  "display": "Heart Treatment Labs Example",
  "department": "ICU"
}'
```

## Delete a Lab/Observation Bundle
```bash
curl -X DELETE "http://127.0.0.1:8000/api/observations/bundle/1" \
  -H "Content-Type: application/json"
```