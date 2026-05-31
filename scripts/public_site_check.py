#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIST = ROOT / "docs" / ".vitepress" / "dist"
DEFAULT_SITE_URL = "https://wdkang123.github.io/ai-infra-handbook/"

REQUIRED_STATIC_FILES = [
    "sitemap.xml",
    "llms.txt",
    "og-image.png",
]

CORE_ROUTES = [
    "",
    "quickstart/15-minute-demo",
    "00-overview/16-one-request-journey",
    "landing/ai-infra-intro",
    "landing/ai-gateway",
    "landing/llm-observability",
    "landing/llm-evaluation",
    "landing/production-migration",
    "07-hands-on-labs/07-openai-compatible-backend-lab",
    "13-output-gallery/08-openai-compatible-smoke-evidence",
    "12-production-migration/09-openai-compatible-backend-adapter",
]

REQUIRED_LLMS_ENTRIES = [
    "15-minute Quickstart",
    "One Request Journey",
    "AI Gateway",
    "LLM Observability",
    "OpenAI-compatible Backend Lab",
    "OpenAI-compatible Smoke Evidence",
    "OpenAI-compatible Backend Adapter",
]


def check_public_site(dist: Path = DEFAULT_DIST, site_url: str = DEFAULT_SITE_URL) -> list[str]:
    issues: list[str] = []
    normalized_site_url = site_url.rstrip("/") + "/"
    if not dist.exists():
        return [f"docs build output is missing: {dist}"]

    issues.extend(check_required_static_files(dist))
    issues.extend(check_sitemap(dist, normalized_site_url))
    issues.extend(check_llms_txt(dist))
    issues.extend(check_core_page_metadata(dist, normalized_site_url))
    return issues


def check_required_static_files(dist: Path) -> list[str]:
    issues: list[str] = []
    for relative_path in REQUIRED_STATIC_FILES:
        target = dist / relative_path
        if not target.exists():
            issues.append(f"{relative_path} is missing from docs build output")
        elif target.stat().st_size == 0:
            issues.append(f"{relative_path} is empty in docs build output")
    return issues


def check_sitemap(dist: Path, site_url: str) -> list[str]:
    sitemap_path = dist / "sitemap.xml"
    if not sitemap_path.exists():
        return []
    sitemap = sitemap_path.read_text()
    issues: list[str] = []
    for route in CORE_ROUTES:
        expected_url = public_url(site_url, route)
        if expected_url not in sitemap:
            issues.append(f"sitemap.xml should include {expected_url}")
    return issues


def check_llms_txt(dist: Path) -> list[str]:
    llms_path = dist / "llms.txt"
    if not llms_path.exists():
        return []
    llms_text = llms_path.read_text()
    return [f"llms.txt should mention {entry}" for entry in REQUIRED_LLMS_ENTRIES if entry not in llms_text]


def check_core_page_metadata(dist: Path, site_url: str) -> list[str]:
    issues: list[str] = []
    for route in CORE_ROUTES:
        html_path = route_html_path(dist, route)
        if not html_path.exists():
            issues.append(f"core page is missing from docs build output: {route or 'index'}")
            continue

        html = html_path.read_text()
        expected_url = public_url(site_url, route)
        canonical = f'<link rel="canonical" href="{expected_url}">'
        og_url = f'<meta property="og:url" content="{expected_url}">'
        og_image = f'<meta property="og:image" content="{site_url}og-image.png">'
        if canonical not in html:
            issues.append(f"{html_path.relative_to(dist)} should include canonical URL {expected_url}")
        if og_url not in html:
            issues.append(f"{html_path.relative_to(dist)} should include og:url {expected_url}")
        if og_image not in html:
            issues.append(f"{html_path.relative_to(dist)} should include og:image {site_url}og-image.png")
    return issues


def route_html_path(dist: Path, route: str) -> Path:
    if not route:
        return dist / "index.html"
    return dist / f"{route}.html"


def public_url(site_url: str, route: str) -> str:
    if not route:
        return site_url
    return f"{site_url}{route}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check public docs build assets and metadata.")
    parser.add_argument("--dist", type=Path, default=DEFAULT_DIST)
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    issues = check_public_site(args.dist, args.site_url)
    if issues:
        print("Public site check failed:")
        for issue in issues:
            print(f"- {issue}")
        return 2
    print(f"Public site check passed ({len(CORE_ROUTES)} core routes checked).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
