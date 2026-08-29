"""CORS regex must allow Modal web origins."""

from __future__ import annotations

import re

from app.config import settings


def test_cors_origin_regex_matches_modal():
    rx = re.compile(settings.cors_origin_regex)
    assert rx.search("https://workspace--adversarial-twin-academy-web-app.modal.run")
    assert rx.search("https://foo-bar.modal.run")
    assert not rx.search("http://evil.example")
