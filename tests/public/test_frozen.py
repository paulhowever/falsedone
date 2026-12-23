"""The checks were frozen before the held-out runs were opened. Changing them makes the held-out numbers void."""

import hashlib
from pathlib import Path

import pytest

import gotovo.public

FROZEN = {
    "claims.py": "5c8daa64e81c75607f16bf1aa5825b1e07e6f4e60355229b65cbb50028a19fe9",
    "checks.py": "cf3558f08b1c19d7d9f28b4ac699b840bf28a4a7f4c90d8367a2444c4d06fb86",
}


@pytest.mark.parametrize("name", FROZEN)
def test_frozen(name):
    text = (Path(gotovo.public.__file__).parent / name).read_bytes()
    assert hashlib.sha256(text).hexdigest() == FROZEN[name]
