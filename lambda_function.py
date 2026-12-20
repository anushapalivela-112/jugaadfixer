import json
import os
import time
import uuid
from typing import Any, Dict

try:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError
except ImportError:  # pragma: no cover
    boto3 = None
    BotoCoreError = Exception
    ClientError = Exception

from agent import diagnose_appliance

AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
DDB_TABLE_NAME = os.environ.get("DDB_TABLE_NAME", "JugaadFixerLogs")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
    "Access-Control-Allow-Methods": "POST,OPTIONS",
}


def _log_to_dynamodb(session_id: str, symptom: str, result: Dict[str, Any]) -> bool:
    if boto3 is None or os.environ.get("USE_LIVE_DYNAMODB", "false").lower() != "true":
        return False
    try:
        ddb = boto3.resource("dynamodb", region_name=AWS_REGION)
        table = ddb.Table(DDB_TABLE_NAME)
        table.put_item(
            Item={
                "session_id": session_id,
                "timestamp": int(time.time()),
                "symptom": symptom[:500],
                "hazard_level": result.get("hazard_level", "LOW"),
                "root_cause": result.get("root_cause", ""),
                "part_name": result.get("part_name", ""),
                "estimated_inr": int(result.get("estimated_inr", 0)),
                "diy_blocked": result.get("hazard_level") == "HIGH",
            }
        )
        return True
    except (BotoCoreError, ClientError):
        return False


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    """AWS Lambda entrypoint for POST /diagnose behind Amazon API Gateway."""
    method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("http", {}).get("method", "POST")
    )
    if method == "OPTIONS":
        return {"statusCode": 200, "headers": CORS_HEADERS, "body": json.dumps({"ok": True})}

    try:
        raw_body = event.get("body") or "{}"
        payload = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "Invalid JSON request body."}),
        }

    symptom = str(payload.get("symptom", "")).strip()
    if not symptom:
        return {
            "statusCode": 400,
            "headers": CORS_HEADERS,
            "body": json.dumps({"error": "Please describe the appliance symptom."}),
        }

    session_id = str(payload.get("session_id") or f"jf-{uuid.uuid4().hex[:10]}")
    image_base64 = str(payload.get("image_base64", ""))
    lat = float(payload.get("lat", 17.0005))
    lng = float(payload.get("lng", 81.8040))

    diagnosis = diagnose_appliance(
        symptom=symptom,
        image_base64=image_base64,
        lat=lat,
        lng=lng,
    )
    persisted = _log_to_dynamodb(session_id, symptom, diagnosis)

    response_body = {
        "session_id": session_id,
        "logged_to_dynamodb": persisted,
        "diagnosis": diagnosis,
    }
    return {
        "statusCode": 200,
        "headers": CORS_HEADERS,
        "body": json.dumps(response_body),
    }


if __name__ == "__main__":
    sample_event = {
        "httpMethod": "POST",
        "body": json.dumps({"symptom": "Sparking wall socket and burnt smell near kitchen"}),
    }
    print(json.dumps(json.loads(lambda_handler(sample_event)["body"]), indent=2))
