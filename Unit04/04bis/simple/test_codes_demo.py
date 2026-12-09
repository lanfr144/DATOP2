import pytest

from codes_demo import SITUATIONS

EXPECTED = {1: 200, 2: 201, 3: 422, 4: 401, 5: 409, 6: 403, 7: 405, 8: 502, 9: 429, 10: 504}


@pytest.mark.parametrize("n,text,play", SITUATIONS, ids=[str(s[0]) for s in SITUATIONS])
def test_situation(n, text, play):
    assert play() == EXPECTED[n]


def test_405_has_allow_header():
    from codes_demo import client
    r = client.delete("/health")
    assert r.status_code == 405 and "GET" in r.headers["allow"]
