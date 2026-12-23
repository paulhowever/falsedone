"""The checks were frozen before the held-out runs were opened. Changing them makes the held-out numbers void."""

import hashlib
from pathlib import Path

import pytest

import gotovo.public

FROZEN = {
    "claims.py": "5c8daa64e81c75607f16bf1aa5825b1e07e6f4e60355229b65cbb50028a19fe9",
    "checks.py": "0b202f744f244b042f42ec0ee2b3125960483156522c115c0cd0863948f5b640",
}


@pytest.mark.parametrize("name", FROZEN)
def test_frozen(name):
    text = (Path(gotovo.public.__file__).parent / name).read_bytes()
    assert hashlib.sha256(text).hexdigest() == FROZEN[name]
