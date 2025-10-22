from fastapi import FastAPI
from api.patient import router as patients_router
from api.monitoring import router as monitored_labs_router
from api.observation import router as labs_router
#from backend.app.api.prediction import router as prediction_router

app = FastAPI()

app.include_router(patients_router, prefix="/api")
app.include_router(monitored_labs_router, prefix="/api")
app.include_router(labs_router, prefix="/api")
#app.include_router(prediction_router, prefix="/api")

# Get root status
@app.get("/")
def read_root():
  return {"message": "FastAPI backend is online. Browse to /docs for the API UI."}

