from typing import List, Dict
from fhir.resources.observation import Observation
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

# Temporary lab list
observations_db: List[Observation] = []
bundles_db: Dict[str, List[str]] = {}

# ObservationBundle type definition
class ObservationBundle(BaseModel):
  bundle_id: str  # e.g. "1" AKA the bundle's ID
  lab_codes: List[str] # list of lab codes
  display: str = None  # optional display name
  department: str = None  # optional for future expansion

# Create an observation (lab)
@router.post("/observation")
def add_observation(obs: Observation):
  observations_db.append(obs)
  return {"message": "Observation added", "id": obs.id}

# Get lab bundles
@router.get("/observations/bundles")
def bundle_observations():
  return bundles_db

# Get a specific lab bundle
@router.get("/observations/bundle/{bundle_id}")
def bundle_observations(bundle_id: str):
  bundle = bundles_db[bundle_id]
  return bundle

# Create a lab bundle
@router.post("/observations/bundle")
def bundle_observations(bundle: ObservationBundle):
  if bundle.bundle_id not in bundles_db.keys():
    bundles_db.update({bundle.bundle_id:bundle})
  return {"message": "Observation bundle created", "id": bundle.bundle_id}

# Delete a lab bundle
@router.delete("/observations/bundle/{bundle_id}")
def bundle_observations(bundle_id: str):
  if bundle_id not in bundles_db:
    raise HTTPException(status_code=404, detail="Lab code not found for this patient")
  bundles_db.pop(bundle_id)
  return {"message": "Observation bundle {bundle_id} deleted"}
