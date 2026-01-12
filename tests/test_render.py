import base64
import json

# Read the diagram
with open('polymarket_architecture.mmd', 'r') as f:
    diagram = f.read()

# Create mermaid object
mermaid_obj = {"code": diagram, "mermaid": {"theme": "default"}}
mermaid_json = json.dumps(mermaid_obj)

# Base64 encode
encoded = base64.b64encode(mermaid_json.encode('utf-8')).decode('utf-8')

# Create URL
url = f"https://mermaid.ink/img/{encoded}?type=png"

print("Mermaid.ink URL:")
print(url)
print()
print("You can also test it at mermaid.live:")
print("https://mermaid.live/edit")
