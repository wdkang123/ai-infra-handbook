from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.live_site_check import (
    CORE_LIVE_ROUTES,
    REQUIRED_LIVE_LLMS_ENTRIES,
    LiveResponse,
    check_live_site,
    live_url,
)

ROOT = Path(__file__).resolve().parents[2]
SITE_URL = "https://example.com/ai-infra-handbook/"


class FakeFetcher:
    def __init__(self, responses: dict[str, LiveResponse]) -> None:
        self.responses = responses

    def __call__(self, url: str, timeout: float) -> LiveResponse:
        del timeout
        return self.responses.get(
            url,
            LiveResponse(status=404, content_type="text/plain", text="not found", final_url=url),
        )


def make_live_responses() -> dict[str, LiveResponse]:
    responses: dict[str, LiveResponse] = {}
    for route in CORE_LIVE_ROUTES:
        url = live_url(SITE_URL, route)
        responses[url] = LiveResponse(
            status=200,
            content_type="text/html; charset=utf-8",
            text=f"<html><title>{route or 'home'}</title></html>",
            final_url=url,
        )

    responses[live_url(SITE_URL, "sitemap.xml")] = LiveResponse(
        status=200,
        content_type="application/xml",
        text="\n".join(live_url(SITE_URL, route) for route in CORE_LIVE_ROUTES),
        final_url=live_url(SITE_URL, "sitemap.xml"),
    )
    responses[live_url(SITE_URL, "llms.txt")] = LiveResponse(
        status=200,
        content_type="text/plain",
        text="\n".join(REQUIRED_LIVE_LLMS_ENTRIES),
        final_url=live_url(SITE_URL, "llms.txt"),
    )
    responses[live_url(SITE_URL, "og-image.png")] = LiveResponse(
        status=200,
        content_type="image/png",
        text="png",
        final_url=live_url(SITE_URL, "og-image.png"),
    )
    responses["https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.1.0-learning-site"] = LiveResponse(
        status=200,
        content_type="text/html",
        text="release",
        final_url="https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.1.0-learning-site",
    )
    responses[
        "https://github.com/wdkang123/ai-infra-handbook/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22"
    ] = LiveResponse(
        status=200,
        content_type="text/html",
        text="issues",
        final_url="https://github.com/wdkang123/ai-infra-handbook/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22",
    )
    return responses


def test_check_live_site_accepts_core_routes_assets_and_github_links() -> None:
    issues = check_live_site(SITE_URL, fetcher=FakeFetcher(make_live_responses()))

    assert issues == []


def test_check_live_site_reports_unreachable_core_route() -> None:
    responses = make_live_responses()
    failing_route = "quickstart/15-minute-demo"
    responses[live_url(SITE_URL, failing_route)] = LiveResponse(
        status=404,
        content_type="text/html",
        text="not found",
        final_url=live_url(SITE_URL, failing_route),
    )

    issues = check_live_site(SITE_URL, fetcher=FakeFetcher(responses))

    assert f"core route {failing_route} returned HTTP 404" in issues


def test_check_live_site_reports_missing_llms_entry() -> None:
    responses = make_live_responses()
    responses[live_url(SITE_URL, "llms.txt")] = LiveResponse(
        status=200,
        content_type="text/plain",
        text="15-minute Quickstart",
        final_url=live_url(SITE_URL, "llms.txt"),
    )

    issues = check_live_site(SITE_URL, fetcher=FakeFetcher(responses))

    assert "live llms.txt should mention One Request Journey" in issues


def test_live_site_check_can_run_as_script_from_repo_root() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/live_site_check.py", "--help"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "Check the deployed public AI Infra Handbook site" in result.stdout
