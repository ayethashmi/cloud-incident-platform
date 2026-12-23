import subprocess
import time
from urllib.request import urlopen
from urllib.error import URLError

def recover():
    result = subprocess.run(
        ["docker", "inspect", "--format",
         "{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}",
         "incident-demo"],
        capture_output=True,
        text=True,
        check=True,
        timeout=10
    )

    state = result.stdout.strip()
    print("Container state:", state)

    if state != "exited 137 false":
        print("Recovery skipped: unexpected container state")
        return False

    print("Attempting recovery...")

    subprocess.run(
        ["docker", "start", "incident-demo"],
        check=True,
        timeout=15
    )

    time.sleep(2)

    try:
        with urlopen("http://127.0.0.1:8080/", timeout=3) as response:
            if response.status == 200:
                print("Recovery verified")
                return True
    except (URLError, TimeoutError):
        pass

    print("Recovery failed")
    return False

if __name__ == "__main__":
    recover()
