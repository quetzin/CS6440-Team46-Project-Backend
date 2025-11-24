from fastapi import FastAPI
import uvicorn
from api.patient import router as patients_router
from api.monitoring import router as monitored_labs_router
from api.observation import router as labs_router
from services.auth import router as auth_router
from api.prediction import router as prediction_router
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# session middleware for SMART auth callbacks
app.add_middleware(
    SessionMiddleware,
    secret_key="test-secret-key",
    same_site="lax",
    https_only=False
)

# CORS for local frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core API routers
app.include_router(patients_router, prefix="/api")
app.include_router(monitored_labs_router, prefix="/api")
app.include_router(labs_router, prefix="/api")

# ML prediction router (now supports /api/patient/{id}/predict)
app.include_router(prediction_router, prefix="/api")

# SMART on FHIR auth routes (/launch, /authorize, /callback, /logout)
app.include_router(auth_router, prefix="")

@app.get("/")
def read_root():
    return {"message": "FastAPI backend is online. Browse to /docs for the API UI."}

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.DEBUG)
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)
