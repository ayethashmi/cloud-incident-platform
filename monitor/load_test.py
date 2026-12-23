import time

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

URL = "http://127.0.0.1:8000/api/services"
REQUESTS = 50
WORKERS = 8


def request(_):
    try:
        with urlopen(URL, timeout=5) as response:
            response.read()
            return response.status

    except HTTPError as error:
        return error.code

    except (URLError, TimeoutError):
        return "ERROR"


started = time.monotonic()

with ThreadPoolExecutor(max_workers=WORKERS) as executor:
    results = Counter(executor.map(request, range(REQUESTS)))

print("Total requests:", REQUESTS)
print("Duration:", round(time.monotonic() - started, 2), "seconds")

for status, count in results.items():
    print(f"HTTP {status}: {count}")

if (
    results[200] > 0
    and results[429] > 0
    and results[200] + results[429] == REQUESTS
):
    print("RATE LIMITING VERIFIED")
else:
    raise SystemExit("RATE LIMITING TEST FAILED")
