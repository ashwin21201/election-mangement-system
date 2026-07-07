import multiprocessing
import uvicorn
import sys
import os
import time
import subprocess

def get_bundle_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def start_frontend():
    print("Launching Live Results Dashboard on port - 8501")

    dashboard_path = get_bundle_path("dashboard.py")

    frontend_command = [
        sys.executable, "-m", "streamlit", "run",
        dashboard_path, "--global.developmentMode=false"
    ]
    global frontend_process
    frontend_process = subprocess.Popen(frontend_command)


def start_backend():
    from api import app as fastapi_app
    print("Launching FastAPI Listener on port - 8000")
    uvicorn.run(fastapi_app, host="0.0.0.0", port=8000, log_level="warning")


if __name__ == "__main__":
    multiprocessing.freeze_support()

    print("INITIALIZING CENTRAL ELECTION SERVER SYSTEM")

    backend_process = multiprocessing.Process(target=start_backend, daemon=True)
    backend_process.start()

    time.sleep(1.0)

    print("Launching Live Results Dashboard on port 8501")
    dashboard_path = get_bundle_path("dashboard.py")

    frontend_command = [
        sys.executable, "-m", "streamlit", "run",
        dashboard_path, "--global.developmentMode=false"
    ]

    frontend_process = subprocess.Popen(frontend_command)

    try:
        frontend_process.communicate()
    except (KeyboardInterrupt, SystemExit):
        print("\nReceived termination signal")
    finally:
        print("Shutting down Central Server...")
        if frontend_process and frontend_process.poll() is None:
            frontend_process.terminate()
            frontend_process.wait()
        if backend_process.is_alive():
            backend_process.terminate()
            backend_process.join()
        print("Server architecture offline.")