import hashlib
import json
import logging
import os

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

# ---------------------------------------------------------------------------
# Config – set these as environment variables in Render, never hard-code them
# ---------------------------------------------------------------------------
VERIFICATION_TOKEN = os.environ.get("EBAY_VERIFICATION_TOKEN", "")
ENDPOINT_URL = os.environ.get("EBAY_ENDPOINT_URL", "")  # e.g. https://yourapp.onrender.com/ebay/account-deletion

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="eBay Webhook", version="1.0.0")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# eBay Marketplace Account Deletion endpoint
#
# GET  – eBay sends a challenge_code to verify you own the endpoint
# POST – eBay sends the actual account deletion notification
# ---------------------------------------------------------------------------
@app.get("/ebay/account-deletion")
def ebay_challenge(challenge_code: str):
    """
    Responds to eBay's ownership verification challenge.
    eBay calls: GET /ebay/account-deletion?challenge_code=<code>
    We must reply with SHA-256(challengeCode + verificationToken + endpointUrl)
    """
    if not VERIFICATION_TOKEN or not ENDPOINT_URL:
        logger.error("EBAY_VERIFICATION_TOKEN or EBAY_ENDPOINT_URL env var not set")
        return Response(status_code=500)

    # Hash order: challengeCode + verificationToken + endpointUrl  (no separators)
    hash_input = challenge_code + VERIFICATION_TOKEN + ENDPOINT_URL
    challenge_response = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()

    logger.info(f"Challenge received. Responding with hash for code: {challenge_code}")

    # IMPORTANT: must use a JSON library (not string concat) and set Content-Type
    return JSONResponse(
        content={"challengeResponse": challenge_response},
        media_type="application/json",
    )


@app.post("/ebay/account-deletion")
async def ebay_notification(request: Request):
    """
    Receives eBay account deletion notification.
    Log/store the userId so you can delete their data, then return 200.
    """
    try:
        payload = await request.json()
        logger.info(f"Account deletion notification received: {json.dumps(payload)}")

        # TODO: extract the user ID and delete their data from your system
        # user_id = payload.get("notification", {}).get("data", {}).get("userId")

    except Exception as e:
        logger.error(f"Failed to parse notification: {e}")

    # Always return 200 so eBay knows you received it
    return Response(status_code=200)
