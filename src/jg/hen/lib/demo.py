import httpx2
import stamina


def is_demo_server_error(exc: BaseException) -> bool:
    return isinstance(exc, httpx2.HTTPStatusError) and exc.response.status_code >= 500


def is_demo_blocked(response: httpx2.Response) -> bool:
    if response.status_code == 429:
        return True
    return (
        response.status_code == 403
        and response.headers.get("server", "").lower() == "cloudflare"
    )


@stamina.retry(on=is_demo_server_error, attempts=3)
async def _fetch_demo(http: httpx2.AsyncClient, homepage_url: str) -> httpx2.Response:
    response = await http.get(homepage_url, follow_redirects=True, timeout=10.0)
    response.raise_for_status()  # this must happen to trigger stamina retries
    return response


async def fetch_demo(
    http: httpx2.AsyncClient, homepage_url: str
) -> httpx2.Response | Exception:
    try:
        return await _fetch_demo(http, homepage_url)
    except httpx2.HTTPStatusError as e:
        return e.response
    except Exception as e:  # noqa: BLE001 any failure is a result the rules report on
        return e


def get_demo_url(result: httpx2.Response | Exception | None) -> str | None:
    if not result:
        return None
    if isinstance(result, Exception):
        return None
    try:
        result.raise_for_status()
    except httpx2.HTTPStatusError:
        return None
    return str(result.url)
