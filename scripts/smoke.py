import json, urllib.request, subprocess
for port, path in [(3000, "/"), (8080, "/actuator/health"), (8000, "/health"), (8001, "/health")]:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=10) as response:
        assert response.status == 200
        print(port, "HTTP OK")
subprocess.run(["docker", "compose", "exec", "-T", "postgres", "sh", "-c", 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT PostGIS_Version();"'], check=True)
subprocess.run(["docker", "compose", "exec", "-T", "redis", "redis-cli", "ping"], check=True)
subprocess.run(["docker", "compose", "exec", "-T", "science-worker", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8002/health')"], check=True)
print("Scaffold smoke checks passed; S3 round-trip and functional readiness are not tested.")
