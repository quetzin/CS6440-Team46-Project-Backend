#!/bin/bash

# Create patient
curl -X POST "http://127.0.0.1:8000/api/patient" \
  -H "Content-Type: application/json" \
  -d '{
    "resourceType": "Patient",
    "id": "12345",
    "name": [{"use": "official", "family": "Doe", "given": ["John"]}],
    "gender": "male",
    "birthDate": "1980-01-01"
  }'

# Create a Lab using effectiveDateTime:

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

# Create a Lab using effectivePeriod:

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

# Monitor one of the labs
curl -X POST "http://127.0.0.1:8000/api/patient/12345/labs/monitored" \
  -H "Content-Type: application/json" \
  -d '{
    "lab_code": "2339-0",
    "display": "Glucose [Mass/volume] in Blood",
    "department": "ICU"
    }'

# Create Lab bundle
curl -X 'POST' \
  'http://127.0.0.1:8000/api/observations/bundle' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "bundle_id": "111",
  "lab_codes": [
    "2339-0", "2889-4"
  ],
  "display": "Heart Treatment Labs Example",
  "department": "ICU"
}'

