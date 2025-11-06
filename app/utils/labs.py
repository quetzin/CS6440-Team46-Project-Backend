import random
from datetime import datetime, timedelta

def generate_fake_labs(patient_id):
  tests = [
    ("Hemoglobin", "718-7", "g/dL", 13.0, 17.0),
    ("Glucose", "2345-7", "mg/dL", 70, 120),
    ("Sodium", "2951-2", "mmol/L", 135, 145),
    ("Potassium", "2823-3", "mmol/L", 3.5, 5.0)
  ]

  labs = []
  for name, loinc, unit, low, high in tests:
    value = round(random.uniform(low, high), 1)
    labs.append({
      "resourceType": "Observation",
      "id": f"fake-{patient_id}-{loinc}",
      "status": "final",
      "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
      "code": {"coding": [{"system": "http://loinc.org", "code": loinc, "display": name}]},
      "subject": {"reference": f"Patient/{patient_id}"},
      "effectiveDateTime": (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
      "valueQuantity": {"value": value, "unit": unit}
    })
  return labs
