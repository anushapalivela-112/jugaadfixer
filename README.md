# JugaadFixer

Safety-first household appliance triage and local technician routing for Indian homes — **Built on AWS**.

Upload a photo of a faulty household appliance (or pick a quick symptom chip) and JugaadFixer uses a **Strands Agents** workflow on **AWS Lambda** backed by **Amazon Bedrock** to classify hazard risk, estimate indicative INR part costs, and either walk you through a safe DIY checklist (**Green Card**) or **block dangerous DIY repairs** and route you to nearby verified electricians/plumbers via **Amazon Location Service** (**Red Guardrail Banner**) with a 1-tap WhatsApp summary.

## Built on AWS: Where Each Service Fits

![Built on AWS: Where Each Service Fits](architecture_diagram.svg)

| AWS Service | Role in JugaadFixer |
| --- | --- |
| **AWS Amplify Hosting** | Hosts the mobile-first HTML/Tailwind CSS/JavaScript frontend with GitHub CI/CD. |
| **Amazon API Gateway** | Exposes the CORS-enabled `POST /diagnose` endpoint. |
| **AWS Lambda + Strands Agents** | Runs Python triage logic with custom `@tool` functions (`assess_hazard_risk`, `lookup_part_pricing`, `find_nearby_technicians`). |
| **Amazon Bedrock** | Multimodal inference on base64 photo + symptom text returning strict JSON. |
| **Amazon Location Service** | Place Index routing to top 3 verified nearby technicians when `hazard_level == "HIGH"`. |
| **Amazon DynamoDB** | Logs every diagnosis and safety refusal in `JugaadFixerLogs` (`session_id` partition key). |

## Project Structure

- `backend/agent.py` — Strands Agent, safety tripwire guardrail, INR pricing lookup, Bedrock & Location Service integration.
- `backend/lambda_function.py` — AWS Lambda handler for `POST /diagnose` with CORS and DynamoDB logging.
- `backend/requirements.txt` — Python dependencies (`strands-agents`, `strands-agents-tools`, `boto3`).
- `frontend/index.html` & `frontend/app.js` — Mobile-first web app with Green DIY card, Red Guardrail Banner, quick test chips, and 1-tap WhatsApp copy.
- `architecture_diagram.svg` — Architecture diagram titled *"Built on AWS: Where Each Service Fits"*.
- `DEMO_SCRIPT.md` — Sub-3-minute demo video script (2:45 runtime).

## Quick Local Test

```bash
# Test backend locally (works with or without live AWS credentials)
python3 backend/lambda_function.py

# Preview mobile-first frontend
cd frontend && python3 -m http.server 8080
```

Open `http://localhost:8080` in a browser (resize to `390×844` mobile viewport). By default it runs in **Demo Mode** so every triage state works immediately; paste your live **API Gateway** `/diagnose` URL inside **API Gateway Endpoint Settings** to switch to live AWS calls.

## AWS Deployment Checklist

1. **DynamoDB:** Create table `JugaadFixerLogs` with partition key `session_id` (String).
2. **Location Service:** Create Place Index `JugaadFixerPlaceIndex`.
3. **IAM Role:** Attach permissions for Bedrock (`InvokeModel`), DynamoDB (`PutItem`), and Location Service (`SearchPlaceIndexForText`).
4. **Lambda + API Gateway:** Package `backend/`, set env vars `USE_LIVE_BEDROCK=true`, `USE_LIVE_DYNAMODB=true`, `USE_LIVE_LOCATION=true`, and expose `POST /diagnose` with CORS enabled.
5. **Amplify Hosting:** Connect this GitHub repo and set publish directory to `frontend`.

## Test Scenarios Included

- **Safe (LOW):** Clogged washing machine drain filter, blinking Wi-Fi router.
- **High-Risk (HIGH — DIY Blocked):** Burnt MCB breaker, sparking wall socket, leaking high-pressure geyser pipe.
