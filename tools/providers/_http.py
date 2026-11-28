"""Tiny HTTP helper for provider adapters (standard library only)."""
import http.client, json, sys, time, urllib.error, urllib.request

DOWNLOAD_ATTEMPTS = 3
RETRY_WAIT = 3  # seconds between download attempts; the offline test sets it to 0


class HttpError(Exception):
    def __init__(self, code, body):
        super().__init__(f"HTTP {code}: {body}")
        self.code, self.body = code, body


class NetworkError(Exception):
    """The connection broke mid-response (cut-off body, reset, timeout). Usually worth retrying."""


def request(method, url, body=None, headers=None, timeout=120):
    """Return (bytes, content_type). Raises HttpError on an HTTP error status, NetworkError if the
    response is cut off.

    Exits with `unreachable` text if the host can't be reached at all.
    Never put secrets in the URL: error messages include it.
    """
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.read(), res.headers.get("Content-Type", "")
    except urllib.error.HTTPError as err:
        raise HttpError(err.code, err.read().decode(errors="replace")[:2000])
    except urllib.error.URLError as err:
        sys.exit(f"Can't reach {url.split('/')[2]}: {err.reason}")
    except (http.client.HTTPException, ConnectionError, TimeoutError) as err:
        raise NetworkError(f"{type(err).__name__} from {url.split('/')[2]}: {err}")


def download(url, headers=None, attempts=None):
    """GET a finished result, retrying a cut-off or failed transfer. Returns (bytes, content_type).

    Only for downloading something that already exists: retrying never creates a new job.
    Raises NetworkError (or HttpError for a 4xx) once the attempts are used up.
    """
    attempts = attempts or DOWNLOAD_ATTEMPTS
    for n in range(1, attempts + 1):
        try:
            return request("GET", url, headers=headers)
        except HttpError as e:
            if e.code < 500:
                raise
            err = e
        except NetworkError as e:
            err = e
        except SystemExit as e:  # host unreachable: may be a blip
            err = NetworkError(str(e))
        print(f"download attempt {n} of {attempts} failed: {str(err)[:200]}", file=sys.stderr, flush=True)
        if n < attempts:
            time.sleep(RETRY_WAIT)
    raise err if isinstance(err, NetworkError) else NetworkError(str(err))


def get_json(method, url, body=None, headers=None):
    return json.loads(request(method, url, body, headers)[0] or b"{}")


def ext_for(content_type, default):
    ct = (content_type or "").split(";")[0].strip().lower()
    return {"video/mp4": "mp4", "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(ct, default)
