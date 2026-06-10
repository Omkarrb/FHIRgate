"""HTTP-transport validator path (no live service needed — httpx.post is stubbed)."""

import httpx

from app.validation.validator import validate_bundle


class _FakeResponse:
    status_code = 200

    @staticmethod
    def json() -> dict:
        return {
            "resourceType": "OperationOutcome",
            "issue": [
                {"severity": "error", "code": "required", "diagnostics": "type required",
                 "expression": ["Bundle.entry[1].resource"]},
                {"severity": "warning", "code": "informational", "diagnostics": "narrative",
                 "expression": ["Bundle.entry[0].resource"]},
            ],
        }


def test_validate_bundle_uses_http_when_url_set(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["json"] = kwargs.get("json")
        return _FakeResponse()

    monkeypatch.setattr(httpx, "post", fake_post)

    result = validate_bundle(
        {"resourceType": "Bundle", "type": "collection"},
        igs=["de.gematik.isik-basismodul#4.0.3"],
        validator_url="http://validator:8080/validate",
    )

    assert captured["url"] == "http://validator:8080/validate"
    assert captured["json"]["igs"] == ["de.gematik.isik-basismodul#4.0.3"]
    assert result.ok is True
    assert len(result.issues) == 2
    assert result.issues[0].severity == "error"
    assert result.issues[0].location == "Bundle.entry[1].resource"
