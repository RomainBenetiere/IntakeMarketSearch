import json
import urllib.request
import urllib.error
import os

key = None

# check settings.json
try:
    with open("backend/data/settings.json", "r") as f:
        data = json.load(f)
        key = data.get("openai_api_key")
except Exception:
    pass

# fallback check .env
if not key:
    try:
        with open("backend/.env", "r") as f:
            for line in f:
                if line.startswith("OPENAI_API_KEY="):
                    key = line.split("=", 1)[1].strip()
    except Exception:
        pass

if not key:
    print("Could not find the API key in settings.json or .env.")
else:
    print(f"Testing key ending in ...{key[-4:]} against OpenAI API")
    req = urllib.request.Request(
        "https://api.openai.com/v1/models",
        headers={"Authorization": f"Bearer {key}"}
    )
    try:
        resp = urllib.request.urlopen(req)
        print("Success! HTTP Status:", resp.getcode())
    except urllib.error.HTTPError as e:
        print("Failed! HTTP Status:", e.code)
        print("Error content:", e.read().decode())
    except Exception as e:
        print("Other Error:", str(e))
