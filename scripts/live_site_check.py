#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.public_site_check import CORE_ROUTES, DEFAULT_SITE_URL  # noqa: E402

CORE_LIVE_ROUTES = CORE_ROUTES
DEFAULT_TIMEOUT_SECONDS = 10.0

REQUIRED_LIVE_LLMS_ENTRIES = [
    "15-minute Quickstart",
    "One Request Journey",
    "Latest Release",
    "Good First Issues",
    "GitHub Release",
    "GitHub Good First Issues",
    "OpenAI-compatible Backend Adapter",
]

STATIC_ASSETS = {
    "sitemap.xml": "xml",
    "llms.txt": "text",
    "og-image.png": "image/",
}

GITHUB_ENTRYPOINTS = [
    (
        "release",
        "https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.1.0-learning-site",
    ),
    (
        "good first issues",
        "https://github.com/wdkang123/ai-infra-handbook/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22",
    ),
]


@dataclass(frozen=True)
class LiveResponse:
    status: int
    content_type: str
    text: str
    final_url: str


Fetcher = Callable[[str, float], LiveResponse]


def check_live_site(
    site_url: str = DEFAULT_SITE_URL,
    *,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    fetcher: Fetcher | None = None,
    include_github: bool = True,
) -> list[str]:
    normalized_site_url = site_url.rstrip("/") + "/"
    fetch = fetcher or fetch_url
    issues: list[str] = []

    issues.extend(check_core_routes(normalized_site_url, timeout, fetch))
    issues.extend(check_static_assets(normalized_site_url, timeout, fetch))
    if include_github:
        issues.extend(check_github_entrypoints(timeout, fetch))
    return issues


def check_core_routes(site_url: str, timeout: float, fetcher: Fetcher) -> list[str]:
    issues: list[str] = []
    for route in CORE_LIVE_ROUTES:
        url = live_url(site_url, route)
        response = fetcher(url, timeout)
        route_label = route or "home"
        if not is_success(response.status):
            issues.append(f"core route {route_label} returned HTTP {response.status}")
            continue
        if "text/html" not in response.content_type:
            issues.append(f"core route {route_label} should return text/html, got {response.content_type or 'unknown'}")
        if not response.text.strip():
            issues.append(f"core route {route_label} returned an empty response body")
    return issues


def check_static_assets(site_url: str, timeout: float, fetcher: Fetcher) -> list[str]:
    issues: list[str] = []
    responses: dict[str, LiveResponse] = {}
    for asset, expected_content_type in STATIC_ASSETS.items():
        url = live_url(site_url, asset)
        response = fetcher(url, timeout)
        responses[asset] = response
        if not is_success(response.status):
            issues.append(f"{asset} returned HTTP {response.status}")
            continue
        if expected_content_type not in response.content_type:
            issues.append(
                f"{asset} should return {expected_content_type} content, got {response.content_type or 'unknown'}"
            )
        if not response.text:
            issues.append(f"{asset} returned an empty response body")

    sitemap = responses.get("sitemap.xml")
    if sitemap and is_success(sitemap.status):
        for route in CORE_LIVE_ROUTES:
            expected_url = live_url(site_url, route)
            if expected_url not in sitemap.text:
                issues.append(f"live sitemap.xml should include {expected_url}")

    llms = responses.get("llms.txt")
    if llms and is_success(llms.status):
        for entry in REQUIRED_LIVE_LLMS_ENTRIES:
            if entry not in llms.text:
                issues.append(f"live llms.txt should mention {entry}")

    return issues


def check_github_entrypoints(timeout: float, fetcher: Fetcher) -> list[str]:
    issues: list[str] = []
    for label, url in GITHUB_ENTRYPOINTS:
        response = fetcher(url, timeout)
        if not is_success(response.status):
            issues.append(f"GitHub {label} link returned HTTP {response.status}: {url}")
        elif not response.text.strip():
            issues.append(f"GitHub {label} link returned an empty response body: {url}")
    return issues


def fetch_url(url: str, timeout: float) -> LiveResponse:
    request = Request(
        url,
        headers={
            "Accept": "text/html,application/xhtml+xml,text/plain,application/xml,image/*,*/*",
            "User-Agent": "ai-infra-handbook-live-site-check/0.1",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read()
            text = body.decode("utf-8", errors="replace")
            return LiveResponse(
                status=response.status,
                content_type=response.headers.get("content-type", ""),
                text=text,
                final_url=response.geturl(),
            )
    except HTTPError as error:
        body = error.read()
        return LiveResponse(
            status=error.code,
            content_type=error.headers.get("content-type", ""),
            text=body.decode("utf-8", errors="replace"),
            final_url=error.geturl(),
        )
    except URLError as error:
        return LiveResponse(status=0, content_type="", text=str(error.reason), final_url=url)
    except TimeoutError:
        return LiveResponse(status=0, content_type="", text="request timed out", final_url=url)


def live_url(site_url: str, route: str) -> str:
    normalized_site_url = site_url.rstrip("/") + "/"
    if not route:
        return normalized_site_url
    return f"{normalized_site_url}{route.lstrip('/')}"


def is_success(status: int) -> bool:
    return 200 <= status < 400


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check the deployed public AI Infra Handbook site.")
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--skip-github", action="store_true", help="Skip GitHub release and issue entrypoint checks.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    issues = check_live_site(args.site_url, timeout=args.timeout, include_github=not args.skip_github)
    if issues:
        print("Live site check failed:")
        for issue in issues:
            print(f"- {issue}")
        return 2
    print(f"Live site check passed ({len(CORE_LIVE_ROUTES)} core routes checked).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
