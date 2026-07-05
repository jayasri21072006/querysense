import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"


def build_frontend_command() -> list[str]:
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    return [npm_cmd, "run", "dev", "--", "--hostname", "127.0.0.1", "--port", "3000"]


def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        try:
            sock.connect(("127.0.0.1", port))
        except OSError:
            return False
        return True


def main() -> None:
    backend = None
    frontend = None

    if not is_port_in_use(8001):
        backend = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8001"],
            cwd=str(ROOT),
            stdout=sys.stdout,
            stderr=sys.stderr,
            stdin=sys.stdin,
            shell=False,
        )
    else:
        print("Backend already running on http://127.0.0.1:8001")

    if not is_port_in_use(3000):
        frontend = subprocess.Popen(
            build_frontend_command(),
            cwd=str(FRONTEND_DIR),
            stdout=sys.stdout,
            stderr=sys.stderr,
            stdin=sys.stdin,
            shell=False,
        )
    else:
        print("Frontend already running on http://127.0.0.1:3000")

    print("Starting QuerySense...")
    print("Backend: http://127.0.0.1:8001")
    print("Frontend: http://127.0.0.1:3000")
    print("Press Ctrl+C to stop both services.")

    try:
        while True:
            time.sleep(1)
            if backend is not None and backend.poll() is not None:
                break
            if frontend is not None and frontend.poll() is not None:
                break
    except KeyboardInterrupt:
        print("\nStopping services...")
    finally:
        for process in (backend, frontend):
            if process is not None and process.poll() is None:
                if os.name == "nt":
                    process.send_signal(signal.CTRL_BREAK_EVENT)
                else:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()


if __name__ == "__main__":
    main()
