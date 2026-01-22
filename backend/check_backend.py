import requests
import json

def check_backend():
    url = "http://127.0.0.1:8000/version"
    output = {"status": "starting"}
    try:
        # First try to add a version endpoint if it's not there
        res = requests.get(url, timeout=2)
        output["res_version"] = res.json()
    except Exception as e:
        output["error_version"] = str(e)

    try:
        # Check if we can hit the docs
        res = requests.get("http://127.0.0.1:8000/docs", timeout=2)
        output["docs_status"] = res.status_code
    except Exception as e:
        output["error_docs"] = str(e)

    with open("backend_check.json", "w") as f:
        json.dump(output, f, indent=2)

if __name__ == "__main__":
    check_backend()
