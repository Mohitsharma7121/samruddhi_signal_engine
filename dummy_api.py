from fastapi import FastAPI
from typing import List, Dict

app = FastAPI()

stored_signals = []

@app.post("/signals")
def receive_signals(data: List[Dict]):
    global stored_signals
    
    stored_signals.extend(data)
    
    return {
        "status": "success",
        "records_received": len(data)
    }

@app.get("/signals")
def get_signals():
    return stored_signals