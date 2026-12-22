import os
import json
import time
import requests

from dotenv import load_dotenv


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(os.path.join(BASE_DIR, ".env"))


GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    "models/gemini-2.5-flash:generateContent"
)

FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]
TRANSIENT_STATUSES = {429, 500, 502, 503, 504}


def generate_json(
    prompt,
    required_keys=None,
    timeout=60,
    temperature=0.3
):
    """Generate and validate structured JSON using Gemini."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your .env file."
        )

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("A valid, non-empty prompt is required.")

    request_body = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": temperature
        }
    }

    try:
        response = None
        last_error = None

        urls = [GEMINI_API_URL] + [
            f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            for m in FALLBACK_MODELS
            if f"models/{m}:" not in GEMINI_API_URL
        ]

        for url in urls:
            for attempt in range(2):
                response = requests.post(
                    url,
                    params={"key": api_key},
                    json=request_body,
                    timeout=timeout
                )

                if response.ok:
                    break

                try:
                    error_data = response.json()
                    error_message = error_data.get(
                        "error", {}
                    ).get("message", response.text)
                except ValueError:
                    error_message = response.text

                last_error = (
                    f"Gemini API error ({response.status_code}): "
                    f"{error_message}"
                )

                if response.status_code in TRANSIENT_STATUSES and attempt == 0:
                    time.sleep(1.5)
                    continue
                break

            if response is not None and response.ok:
                break

            if response is not None and response.status_code not in (*TRANSIENT_STATUSES, 404):
                break

        if response is None or not response.ok:
            raise RuntimeError(last_error or "Gemini API request failed.")

        try:
            response_data = response.json()
        except ValueError:
            raise RuntimeError(
                "Gemini returned an invalid API response."
            )

        candidates = response_data.get("candidates")

        if not candidates:
            error_message = response_data.get(
                "error", {}
            ).get(
                "message",
                "No candidates returned by Gemini."
            )

            raise RuntimeError(
                f"Gemini did not generate a response: {error_message}"
            )

        parts = candidates[0].get(
            "content", {}
        ).get("parts", [])

        generated_text = "".join(
            part.get("text", "")
            for part in parts
        ).strip()

        if not generated_text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        try:
            result = json.loads(generated_text)
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"Gemini returned invalid JSON: {error}"
            )

        if not isinstance(result, dict):
            raise RuntimeError(
                "Gemini response must be a JSON object."
            )

        if required_keys:
            missing_keys = [
                key for key in required_keys
                if key not in result
            ]

            if missing_keys:
                raise RuntimeError(
                    "Gemini response is missing required fields: "
                    f"{missing_keys}"
                )

        return result

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "Gemini API request timed out. Please try again."
        )

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not connect to Gemini API. "
            "Check your internet connection."
        )
