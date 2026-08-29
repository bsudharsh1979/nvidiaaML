# Launch / Modal runbook

Adversarial Twin Academy deploys as **two** Modal apps so the API (Python) and
the web UI (Next.js) scale independently. While SQLite is the store, the API is
pinned to **one container** (`MODAL_MAX_CONTAINERS=1`) with `@modal.concurrent(max_inputs=100)`.

CLI profile: whichever `modal` profile is already authenticated on this machine
(typically `modal profile current`). App names: `adversarial-twin-academy-api`
and `adversarial-twin-academy-web`.

Auth: `modal token new`, or export `MODAL_TOKEN_ID` + `MODAL_TOKEN_SECRET`.

Optional keys live in Modal secret `academy-env` (empty is fine — zero-key demo).
Create it once if it does not exist:

```bash
modal secret create academy-env PLACEHOLDER=1
```

## 1. API

```bash
MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_app.py
```

Copy the printed `https://…modal.run` URL. That is `NEXT_PUBLIC_API_BASE`.

Credits: after you have verified the app, redeploy with `MODAL_MIN_CONTAINERS=0`
so idle containers scale to zero (shared Modal allowance).

## 2. Web

```bash
NEXT_PUBLIC_API_BASE=<api URL from step 1> MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_web.py
```

`NEXT_PUBLIC_API_BASE` is **required**. The deploy hard-exits with a message if it is unset.

## 3. Live verify

```bash
API=<api URL>
WEB=<web URL>

# notebooks list
curl -sS "$API/api/notebooks" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['total'], d['notebooks'][0]['id'], d['notebooks'][0]['filename'])"

# detail by returned id, twice (ids must be stable)
ID=$(curl -sS "$API/api/notebooks" | python3 -c "import sys,json; print(json.load(sys.stdin)['notebooks'][0]['id'])")
curl -sS -o /tmp/n1.json "$API/api/notebooks/$ID"
curl -sS -o /tmp/n2.json "$API/api/notebooks/$ID"
python3 -c "import json; a=json.load(open('/tmp/n1.json')); b=json.load(open('/tmp/n2.json')); assert a['id']==b['id']=='$ID'"

# detail by file name
curl -sS -o /dev/null -w "%{http_code}\n" "$API/api/notebooks/1_evasion-open-box.ipynb"

# walkthrough simple (default) and expert
curl -sS -o /dev/null -w "%{http_code}\n" "$API/api/notebooks/$ID/walkthrough"
curl -sS -o /dev/null -w "%{http_code}\n" "$API/api/notebooks/$ID/walkthrough?depth=expert"

curl -sS -o /dev/null -w "%{http_code}\n" "$API/api/voice/status"
curl -sS -o /dev/null -w "%{http_code}\n" "$WEB/notebooks"
```

All of the above should be HTTP 200.

## Local (no Modal)

```bash
pip install -e services/twin-engine
pip install -r services/api/requirements.txt
cd services/api && uvicorn app.main:app --port 8000

# other terminal
cd apps/web && npm install && npm run dev
```
