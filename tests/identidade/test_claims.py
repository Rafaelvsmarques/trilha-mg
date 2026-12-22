import pytest

from trilha.modulos.identidade import validate_claims


def valid(**overrides):
    claims = dict(org="A", sub="synthetic-user", iat=1000, exp=1600, amr=["mfa"], auth_time=990)
    claims.update(overrides)
    return claims


@pytest.mark.parametrize(
    "change",
    [
        {"org": "a"},
        {"org": "A/B"},
        {"org": "A" * 25},
        {"sub": ""},
        {"sub": " "},
        {"sub": "a\n"},
        {"sub": 42},
        {"iat": "1000"},
        {"iat": 1001},
        {"iat": True},
        {"exp": "1600"},
        {"exp": 1000},
        {"exp": 1000.5},
    ],
)
def test_reject_ambiguous_claims(change):
    with pytest.raises(ValueError):
        validate_claims(valid(**change), 1000)


@pytest.mark.parametrize(
    "change",
    [
        {"amr": "mfa"},
        {"amr": ["mfa", 1]},
        {"amr": []},
        {"auth_time": True},
        {"auth_time": 1001},
        {"auth_time": 100},
    ],
)
def test_mfa_fails_closed(change):
    assert not validate_claims(valid(**change), 1000).mfa_recent


def test_valid_subject_tenant_and_mfa():
    parsed = validate_claims(valid(), 1000)
    assert (parsed.tenant, parsed.subject, parsed.mfa_recent) == ("A", "synthetic-user", True)
