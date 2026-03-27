from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routes import detections, devices, analytics

app = FastAPI(title="EchoSense API")

# Setup CORS so the dashboard can talk to the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create the database tables on startup
@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)

app.include_router(detections.router)
app.include_router(devices.router)
app.include_router(analytics.router)

@app.get("/")
def read_root():
    return {"message": "EchoSense API is online", "version": "1.0.0"}
