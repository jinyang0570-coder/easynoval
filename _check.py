import httpx
import sys
print(f"Python: {sys.version}")
print(f"httpx: {httpx.__version__}")
resp = httpx.get("https://api.deepseek.com/v1/chat/completions", 
                  headers={"Authorization": "Bearer test"},
                  timeout=10)
print(f"Status: {resp.status_code}")
