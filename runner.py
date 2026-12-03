import os
import subprocess
import tempfile
import time
import modal

# Define the Modal app and lightweight Linux container with Java 21 + FastAPI
app = modal.App("debugrep-java-sandbox")
image = (
    modal.Image.debian_slim()
    .apt_install("openjdk-21-jdk-headless")
    .pip_install("fastapi[standard]")
)

# Hard resource limits to prevent infinite loops or log-flooding attacks
COMPILE_TIMEOUT_SEC = 10
RUN_TIMEOUT_SEC = 5
MAX_OUTPUT_CHARS = 10_000  # 10 KB cap on stdout/stderr


def truncate(text: str) -> str:
    """Caps output length so massive print loops don't blow up the JSON response."""
    if not text:
        return ""
    if len(text) > MAX_OUTPUT_CHARS:
        return text[:MAX_OUTPUT_CHARS] + "\n... [Output truncated: exceeded 10KB limit]"
    return text

# Keep idle containers available for up to 5 minutes
# to reduce repeated cold starts during debugging.

@app.function(image=image, timeout=30 , scaledown_window = 60)
@modal.fastapi_endpoint(method="POST")
def run_java(payload: dict):
    # Start total sandbox timer (excludes network & Modal cold-start overhead)
    sandbox_start = time.perf_counter()
    entry_class = payload.get("entryClass", "Main")
    files = payload.get("files", {})

    if not files:
        return {"success": False, "stage": "validation", "stderr": "No files provided."}

    # Create an isolated temp directory that auto-deletes as soon as the run finishes
    with tempfile.TemporaryDirectory() as tmp_dir:
        base_dir = os.path.realpath(tmp_dir)
        java_files = []

        # Write all incoming VFS files into the temp folder
        for filename, content in files.items():
            full_path = os.path.realpath(os.path.join(base_dir, filename))

            # Defense-in-depth: block path traversal (e.g., ../../evil.java) even if Next.js is bypassed
            if not full_path.startswith(base_dir + os.sep):
                return {
                    "success": False,
                    "stage": "validation",
                    "stderr": f"Sandbox Security Violation: Path escape attempt ({filename}).",
                }

            # Create nested package folders (e.g., src/main/java/com/debugrep/...)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)

            if full_path.endswith(".java"):
                java_files.append(full_path)

        # ==================== 1. COMPILE STAGE (javac) ====================
        t_compile_start = time.perf_counter()
        try:
            # Compile all .java files (user code + injected hidden tests) into base_dir
            # Restrict javac's JVM to lightweight C1 compilation.
# This can reduce JIT overhead for short-lived compilation tasks.
            compile_proc = subprocess.run(
                ["javac", "-J-XX:TieredStopAtLevel=1", "-d", base_dir] + java_files,
                capture_output=True,
                text=True,
                timeout=COMPILE_TIMEOUT_SEC,
            )
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "stage": "compile",
                "stdout": "",
                "stderr": f"Compilation Timed Out ({COMPILE_TIMEOUT_SEC}s limit).",
                "timings": {
                    "compileMs": round((time.perf_counter() - t_compile_start) * 1000),
                    "runMs": 0,
                    "sandboxMs": round((time.perf_counter() - sandbox_start) * 1000),
                },
            }
        compile_ms = round((time.perf_counter() - t_compile_start) * 1000)

        # Stop early and return compiler errors if javac failed
        if compile_proc.returncode != 0:
            return {
                "success": False,
                "stage": "compile",
                "stdout": truncate(compile_proc.stdout),
                "stderr": truncate(compile_proc.stderr),
                "timings": {
                    "compileMs": compile_ms,
                    "runMs": 0,
                    "sandboxMs": round((time.perf_counter() - sandbox_start) * 1000),
                },
            }

        # ==================== 2. RUN STAGE (java) ====================
        t_run_start = time.perf_counter()
        try:
            # Use lightweight C1 JIT compilation for short-lived programs.
# Retain the 128 MB JVM heap limit to restrict memory usage.
            run_proc = subprocess.run(
               ["java", "-XX:TieredStopAtLevel=1", "-Xmx128m", "-cp", base_dir, entry_class],
                capture_output=True,
                text=True,
                timeout=RUN_TIMEOUT_SEC,
            )
        except subprocess.TimeoutExpired as e:
            # Cleanly catch infinite loops and return any partial stdout printed before timeout
            partial_out = (
                e.stdout.decode("utf-8", errors="replace")
                if isinstance(e.stdout, bytes)
                else (e.stdout or "")
            )
            return {
                "success": False,
                "stage": "run",
                "stdout": truncate(partial_out),
                "stderr": f"Time Limit Exceeded ({RUN_TIMEOUT_SEC}s limit). Check for infinite loops.",
                "timings": {
                    "compileMs": compile_ms,
                    "runMs": round((time.perf_counter() - t_run_start) * 1000),
                    "sandboxMs": round((time.perf_counter() - sandbox_start) * 1000),
                },
            }

        run_ms = round((time.perf_counter() - t_run_start) * 1000)
        sandbox_ms = round((time.perf_counter() - sandbox_start) * 1000)

        # Return execution output along with exact stage-by-stage latency breakdown
        return {
            "success": run_proc.returncode == 0,
            "stage": "run",
            "stdout": truncate(run_proc.stdout),
            "stderr": truncate(run_proc.stderr),
            "timings": {
                "compileMs": compile_ms,
                "runMs": run_ms,
                "sandboxMs": sandbox_ms,
            },
        }
