from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from authlib.integrations.starlette_client import OAuth
from starlette.requests import Request
import httpx

router = APIRouter()
oauth = OAuth()

#SMART_FHIR_BASE = "https://r4.smarthealthit.org"
BASE_URL = "https://launch.smarthealthit.org/v/r4/fhir"
SCOPE = "patient/*.* user/*.* launch launch/patient launch/encounter fhirUser profile offline_access"
#SCOPE = "patient/*.* user/*.* launch launch/patient launch/encounter openid fhirUser profile offline_access"

server_metadata_url = f"{BASE_URL}/.well-known/smart-configuration"
#AUTHORIZE_URL = "https://launch.smarthealthit.org/v/r4/auth/authorize"
#TOKEN_URL = "https://launch.smarthealthit.org/v/r4/auth/token"
CLIENT_ID = "example-client-id"
REDIRECT_URI = "http://localhost:8000/callback"

@router.get("/launch") # Launch URL
async def launch(request: Request):

  request.session["launch"] = request.query_params.get("launch")
  iss = request.session["iss"] = request.query_params.get("iss")
  #redirect_uri = request.query_params.get("authorization_endpoint")

  assert iss == BASE_URL, f"ISS {iss} differs from provided BASE_URL {BASE_URL}"

  return RedirectResponse(url="http://localhost:5173/login")
  #return await oauth.smart.authorize_redirect(request, redirect_uri)

@router.get("/authorize")
async def authorize(request: Request):
  import uuid
  state = request.session["state"] = uuid.uuid4().hex
  print("state",state)
  launch = request.session.get("launch")
  print("launch",launch)
  async with httpx.AsyncClient() as client:
    config_data = await client.get(server_metadata_url)
  
  metadata = config_data.json()
  
  request.session["authorization_endpoint"] = metadata["authorization_endpoint"]
  request.session["token_endpoint"] = metadata["token_endpoint"]

  oauth.register(
    name="smart",
    client_id=CLIENT_ID,
    authorize_url=metadata["authorization_endpoint"],
    access_token_url=metadata["token_endpoint"],
    #client_kwargs={"scope": "launch openid fhirUser patient/*.read"},
    client_kwargs={"scope": SCOPE}
  )

  if launch != None:
    return await oauth.smart.authorize_redirect(
      request,
      redirect_uri=REDIRECT_URI,
      scope=SCOPE,
      aud=BASE_URL,
      launch=launch,
      state=state,  # only include if valid
    )
  else:
    return await oauth.smart.authorize_redirect(
      request,
      redirect_uri=REDIRECT_URI,
      scope=SCOPE,
      aud=BASE_URL,
      launch="WzIsIjAyNGIxYjliLTU3YmMtNGZhZS05ODM5LWZhMDY1NjI0NmI0MSIsIiIsIkFVVE8iLDAsMSwwLCIiLCIiLCIiLCIiLCIiLCIiLCIiLDAsMSwiIl0", 
      # Using Provider standalone launch with "Skip authorization screen" selected and patient 024b1b9b-57bc-4fae-9839-fa0656246b41
    )

@router.get("/callback")
async def callback(request: Request):
  print(request.session["state"])
  token = request.session["token"] = await oauth.smart.authorize_access_token(request)
  if not token:
    raise HTTPException(status_code=400, detail="Token exchange failed")

  # Extract SMART launch context (if present)
  patient_id = token.get("patient") or token.get("patient_id")
  encounter_id = token.get("encounter")
  fhir_user = token.get("fhirUser")

  request.session["patient_id"] = patient_id
  request.session["encounter_id"] = encounter_id
  request.session["fhir_user"] = fhir_user

  #print("TOKEN RECEIVED:", token)
  #print("Patient:", patient_id, "FHIR User:", fhir_user)

  # Redirects to the EMR dashboard (frontend route)
  return RedirectResponse(url="http://localhost:5173/")

@router.get("/login")
def login_page():
  return HTMLResponse("""
  <h2>Welcome to the Team 46's EMR Dashboard</h2>
  <button onclick="window.location.href='http://localhost:5173/login'">Connect to SMART Sandbox</button>
  """)

@router.get("/logout")
async def logout(request: Request):
  request.session.clear()
  return JSONResponse({"message": "Logged out"})
