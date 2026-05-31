from __future__ import annotations

from pathlib import Path

from scripts.public_site_check import (
    CORE_ROUTES,
    check_public_site,
    public_url,
    route_html_path,
)

SITE_URL = "https://example.com/project/"


def write_public_site(dist: Path, *, omit_llms_entry: bool = False, wrong_canonical_route: str | None = None) -> None:
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "og-image.png").write_bytes(b"png")
    sitemap = "\n".join(f"<loc>{public_url(SITE_URL, route)}</loc>" for route in CORE_ROUTES)
    (dist / "sitemap.xml").write_text(f"<urlset>{sitemap}</urlset>")
    llms_entries = [
        "15-minute Quickstart",
        "One Request Journey",
        "AI Gateway",
        "LLM Observability",
        "OpenAI-compatible Backend Lab",
        "OpenAI-compatible Smoke Evidence",
        "OpenAI-compatible Backend Adapter",
    ]
    if omit_llms_entry:
        llms_entries.remove("One Request Journey")
    (dist / "llms.txt").write_text("\n".join(llms_entries))

    for route in CORE_ROUTES:
        target = route_html_path(dist, route)
        target.parent.mkdir(parents=True, exist_ok=True)
        expected_url = public_url(SITE_URL, route)
        canonical_url = "https://example.com/project/wrong" if route == wrong_canonical_route else expected_url
        target.write_text(
            "\n".join(
                [
                    f'<link rel="canonical" href="{canonical_url}">',
                    f'<meta property="og:url" content="{expected_url}">',
                    f'<meta property="og:image" content="{SITE_URL}og-image.png">',
                ]
            )
        )


def test_check_public_site_accepts_complete_dist(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    write_public_site(dist)

    assert check_public_site(dist, SITE_URL) == []


def test_check_public_site_reports_missing_llms_entry(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    write_public_site(dist, omit_llms_entry=True)

    assert "llms.txt should mention One Request Journey" in check_public_site(dist, SITE_URL)


def test_check_public_site_reports_wrong_canonical(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    route = "landing/ai-gateway"
    write_public_site(dist, wrong_canonical_route=route)

    issues = check_public_site(dist, SITE_URL)

    assert any("landing/ai-gateway.html should include canonical URL" in issue for issue in issues)
