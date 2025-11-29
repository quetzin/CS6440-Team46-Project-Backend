from fastapi import FastAPI
import uvicorn
from app.api.patient import router as patients_router
from app.api.monitoring import router as monitored_labs_router
from app.api.observation import router as labs_router
from app.services.auth import router as auth_router
from app.api.prediction import router as prediction_router
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="test-secret-key", same_site="lax", https_only=False)

app.add_middleware(
  CORSMiddleware,
  allow_origins=["http://localhost:5173"],  # Frontend dev server
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

app.include_router(patients_router, prefix="/api")
app.include_router(monitored_labs_router, prefix="/api")
app.include_router(labs_router, prefix="/api")
app.include_router(prediction_router, prefix="/api")
app.include_router(auth_router, prefix="")

# Get root status
@app.get("/")
def read_root():
  return {"message": "FastAPI backend is online. Browse to /docs for the API UI."}

if __name__ == "__main__":
  import logging
  logging.basicConfig(level=logging.DEBUG)
  
  uvicorn.run("main:app", host="localhost", port=8000, reload=True)