import requests


CHECK_URLS = (
    "https://www.google.com/generate_204",
    "https://duckduckgo.com",
)


def is_internet_available(timeout=2):
    for url in CHECK_URLS:
        try:
            resp = requests.get(url, timeout=timeout)
            if resp.status_code < 500:
                return True
        except Exception:
            continue
    return False
