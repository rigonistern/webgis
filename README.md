# WebGIS + AI: mappa con ricerca in linguaggio naturale

Esempio minimo: l'utente scrive una frase, un LLM (Claude) la traduce in un filtro strutturato,
il backend applica il filtro spaziale in modo deterministico e la mappa MapLibre mostra il risultato.

## Avvio in locale
```bash
# backend
cd api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY="la-tua-chiave"
uvicorn main:app --reload

# frontend (altro terminale)
cd web && python -m http.server 5500   # poi apri http://localhost:5500
```

## Deploy
1. Pubblica `api/` su un servizio che esegue Python (Render, Fly.io, Railway, Cloud Run...).
   Imposta lì `ANTHROPIC_API_KEY` e `CORS_ORIGINS` (es. `https://tuonome.github.io`).
2. Su GitHub: Settings → Pages → Source: **GitHub Actions**.
3. Settings → Secrets and variables → Actions → Variables: crea `API_URL` con l'URL del backend.
4. Fai push su `main`: il workflow valida i dati e pubblica `web/`.

La chiave API sta solo sul backend, mai nel frontend né nel repository.

## Struttura
- `web/` mappa MapLibre
- `api/` FastAPI + chiamata al modello
- `data/` GeoJSON di esempio (coordinate indicative, da sostituire con dati reali)
- `.github/workflows/` deploy su Pages
