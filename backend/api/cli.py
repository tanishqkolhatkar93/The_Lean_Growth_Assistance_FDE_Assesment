"""
CLI / JSON-stdio runner for Lenny Growth Assistant API.
Takes JSON input on stdin or via CLI argument, dispatches through APIRouter, and prints JSON output to stdout.
"""
import json
import logging
import sys

# Ensure all logs go to stderr so stdout is strictly pure JSON
handler = logging.StreamHandler(sys.stderr)
handler.setFormatter(logging.Formatter('%(levelname)s:%(name)s:%(message)s'))
logging.root.handlers = [handler]
logging.root.setLevel(logging.INFO)

from backend.api.router import APIRouter

def main():
    router = APIRouter()
    
    if len(sys.argv) > 1:
        raw_input = sys.argv[1]
    else:
        raw_input = sys.stdin.read()
        
    try:
        data = json.loads(raw_input)
    except Exception as e:
        print(json.dumps({"status": 400, "body": {"error": f"Invalid JSON payload: {e}"}}))
        sys.exit(0)
        
    method = data.get("method", "GET")
    path = data.get("path", "/api/health")
    body = data.get("body", {})
    query = data.get("query", {})
    
    status, res_body = router.dispatch(method=method, path=path, body=body, query=query)
    print(json.dumps({"status": status, "body": res_body}))

if __name__ == "__main__":
    main()
