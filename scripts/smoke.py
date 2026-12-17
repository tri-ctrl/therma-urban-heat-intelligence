"""Run dependency readiness and authenticated storage checks on the local stack."""

import subprocess
import urllib.request

for service, port, path in [("web", 80, "/"), ("api", 8080, "/actuator/health/readiness"), ("science-api", 8000, "/ready"), ("tile-server", 8001, "/ready")]:
    address = subprocess.check_output(["docker", "compose", "port", service, str(port)], text=True).strip()
    with urllib.request.urlopen(f"http://{address}{path}", timeout=10) as response:
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP status on port {port}")
        print(service, "HTTP readiness OK", flush=True)
subprocess.run(["docker", "compose", "--profile", "integration", "run", "--build", "--rm", "--no-deps", "integration"], check=True)
print("Infrastructure smoke checks passed; consult task evidence and run manifests for scientific capabilities.")
