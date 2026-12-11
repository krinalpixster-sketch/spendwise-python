"""
App Version & Over-The-Air GitHub Release Update Checker for SpendWise (Python).
"""

import json
import re
import ssl
import urllib.request
from typing import Optional, Tuple

APP_VERSION = "3.3.3"
GITHUB_REPO = "krinalpixster-sketch/spendwise-python"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def parse_version(tag: str) -> Tuple[int, ...]:
    """Extracts numeric version tuple from tags like 'v3.3.2-py' or '3.4.0'."""
    nums = re.findall(r"\d+", str(tag))
    return tuple(int(n) for n in nums[:3]) if nums else (0,)


def _fetch_json(url: str, timeout_sec: int = 6) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "SpendWise-Python", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        # Android python-for-android builds sometimes lack system CA bundle paths for urllib
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, timeout=timeout_sec, context=ctx) as resp:
            return json.loads(resp.read().decode("utf-8"))


def check_for_update(timeout_sec: int = 6) -> Optional[dict]:
    """
    Checks GitHub Releases for a newer SpendWise Python APK.
    Returns dict with version, tag, apk_url, notes if newer; else None.
    """
    try:
        data = _fetch_json(LATEST_RELEASE_API, timeout_sec=timeout_sec)
        tag = data.get("tag_name", "")
        remote_ver = parse_version(tag)
        local_ver = parse_version(APP_VERSION)
        if remote_ver <= local_ver:
            return None

        apk_url = ""
        for asset in data.get("assets", []):
            url = asset.get("browser_download_url", "")
            if url.lower().endswith(".apk"):
                apk_url = url
                break

        if not apk_url:
            return None

        clean_ver = ".".join(str(x) for x in remote_ver)
        return {
            "version": clean_ver,
            "tag": tag,
            "apk_url": apk_url,
            "notes": (data.get("body") or "New improvements and bug fixes.").strip(),
        }
    except Exception:
        return None
