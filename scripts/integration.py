"""Run infrastructure acceptance in an isolated project, preserving every volume."""

from pathlib import Path
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]


def main():
    project = "therma-it-" + uuid.uuid4().hex[:12]
    artifacts = ROOT / ".artifacts" / project
    artifacts.mkdir(parents=True)
    compose = ["docker", "compose", "-p", project, "-f", "compose.yaml", "-f", "compose/integration.yaml"]
    print("Isolated integration project:", project, flush=True)

    def run(*arguments):
        command = compose + list(arguments)
        print(" ".join(command), flush=True)
        with (artifacts / "commands.log").open("a") as output:
            output.write("\n$ " + " ".join(command) + "\n")
            output.flush()
            result = subprocess.run(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f"Command failed ({result.returncode}); inspect {artifacts / 'commands.log'}")

    def check(*arguments):
        run("--profile", "integration", "run", "--rm", "--no-deps", "integration", *arguments)

    try:
        run("--profile", "integration", "build", "postgres", "api", "science-api", "science-worker", "tile-server", "web", "integration")
        for service in ("api", "science-api", "science-worker", "tile-server", "web"):
            run("up", "-d", "--wait", "--wait-timeout", "180", service)
        run("up", "-d", "--wait", "--wait-timeout", "180")
        check()
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_database.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_workspace.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_gis.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "-e", "THERMA_GIS_SCAFFOLD=1", "--entrypoint", "python", "integration", "check_gis_scaffold.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_tiles.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_vegetation.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_hotspots.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_urban_objects.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_spatial_context.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_heat_profile.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_heat_diagnosis.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_exposure.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_recommendations.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_scenarios.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_validation.py")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_catalogue.py")
        run("stop", "science-worker")
        try:
            run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_jobs.py", "manual")
        finally:
            run("up", "-d", "--wait", "--wait-timeout", "180", "science-worker")
        run("--profile", "integration", "run", "--rm", "--no-deps", "--entrypoint", "python", "integration", "check_jobs.py", "consumer")
        for dependency in ("postgres", "redis", "seaweedfs"):
            run("stop", dependency)
            try:
                check("--expect-down", dependency)
            finally:
                run("up", "-d", "--wait", "--wait-timeout", "180", dependency)
            check()
        marker = str(uuid.uuid4())
        check("--persistence", "seed", "--marker", marker)
        # Recreate containers while retaining isolated named volumes.
        run("up", "-d", "--force-recreate", "--wait", "--wait-timeout", "180", "postgres", "seaweedfs")
        check()
        check("--persistence", "verify", "--marker", marker)
        check("--persistence", "cleanup", "--marker", marker)
        print("Infrastructure acceptance passed:", project, flush=True)
    finally:
        with (artifacts / "services.log").open("w") as output:
            subprocess.run(compose + ["logs", "--no-color", "--tail", "200"], cwd=ROOT,
                           stdout=output, stderr=subprocess.STDOUT)
        run("down", "--remove-orphans")
        print("All volumes retained for inspection; no volume deletion requested.", flush=True)


if __name__ == "__main__":
    main()
