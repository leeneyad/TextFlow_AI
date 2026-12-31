from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai
from google.genai import errors


def main():
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    if not key:
        print("Missing GEMINI_API_KEY in .env.")
        return 1

    try:
        with genai.Client(api_key=key) as client:
            response = client.models.generate_content(
                model=model,
                contents="Reply with just OK if these greetings match: Hello / مرحبا",
            )
            if (response.text or "").strip() == "OK":
                print("Connection passed:", model)
                return 0
            print("Connected, but the reply was unexpected.")
    except errors.APIError as error:
        # Raw errors may contain private request details.
        print("Gemini API error. HTTP status:", error.code)
    except Exception:
        print("Connection failed. Check the network and SDK configuration.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
