"""Backend: l'LLM interpreta la domanda, il filtro spaziale è deterministico."""
import json, math, os
from pathlib import Path

import anthropic
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

DATA = json.loads((Path(__file__).parent.parent / "data" / "luoghi.geojson").read_text())
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
client = anthropic.Anthropic()  # legge ANTHROPIC_API_KEY dall'ambiente

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["POST"],
    allow_headers=["*"],
)

TOOL = {
    "name": "filtra_luoghi",
    "description": "Filtra i luoghi della mappa per categoria e, opzionalmente, per distanza da un altro luogo.",
    "input_schema": {
        "type": "object",
        "properties": {
            "categoria": {"type": "string", "enum": ["borgo", "spiaggia", "castello", "montagna", "qualsiasi"]},
            "vicino_a": {"type": "string", "description": "Nome di un luogo presente nei dati (opzionale)."},
            "raggio_km": {"type": "number", "description": "Raggio in km da 'vicino_a'."},
        },
        "required": ["categoria"],
    },
}


def haversine_km(a, b):
    (lon1, lat1), (lon2, lat2) = a, b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def apply_filter(args):
    feats = DATA["features"]
    cat = args.get("categoria", "qualsiasi")
    if cat != "qualsiasi":
        feats = [f for f in feats if f["properties"]["categoria"] == cat]
    ref_name, radius = args.get("vicino_a"), args.get("raggio_km")
    if ref_name and radius:
        ref = next((f for f in DATA["features"]
                    if f["properties"]["nome"].lower() == ref_name.lower()), None)
        if ref is None:
            return None, f"Non trovo «{ref_name}» nei dati."
        c = ref["geometry"]["coordinates"]
        feats = [f for f in feats if haversine_km(c, f["geometry"]["coordinates"]) <= radius]
    return feats, None


class Query(BaseModel):
    message: str


@app.post("/api/chat")
def chat(q: Query):
    resp = client.messages.create(
        model=MODEL,
        max_tokens=300,
        system="Traduci la richiesta in un filtro per i luoghi del Lago di Garda. Usa solo lo strumento.",
        tools=[TOOL],
        tool_choice={"type": "tool", "name": "filtra_luoghi"},
        messages=[{"role": "user", "content": q.message[:500]}],
    )
    args = next(b.input for b in resp.content if b.type == "tool_use")
    feats, err = apply_filter(args)
    if err:
        return {"message": err, "geojson": {"type": "FeatureCollection", "features": []}, "filter": args}
    return {
        "message": f"Trovati {len(feats)} luoghi.",
        "geojson": {"type": "FeatureCollection", "features": feats},
        "filter": args,
    }
