import os
import json
import requests

from dotenv import load_dotenv


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(os.path.join(BASE_DIR, ".env"))


GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    "models/gemini-2.5-flash:generateContent"
)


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
        response = requests.post(
            GEMINI_API_URL,
            params={"key": api_key},
            json=request_body,
            timeout=timeout
        )

        if not response.ok:
            try:
                error_data = response.json()
                error_message = error_data.get(
                    "error", {}
                ).get("message", response.text)
            except ValueError:
                error_message = response.text

            raise RuntimeError(
                f"Gemini API error ({response.status_code}): "
                f"{error_message}"
            )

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
