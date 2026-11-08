"""Select checkout-only unit tests and keep temporary test outputs in TV3/.cache.

Run ``pytest TV3/tests/proposed_method -m unit`` without local datasets or
checkpoints. Integration tests declare their required artifacts in their modules;
selecting them with missing inputs must fail rather than skip or fabricate data.
"""

from pathlib import Path
import tempfile

import pytest


TV3 = Path(__file__).resolve().parents[1]
CACHE = TV3 / '.cache'


def pytest_configure(config):
    CACHE.mkdir(exist_ok=True)
    for marker, description in {
        'unit': 'self-contained fixtures and tracked checkout files; no local datasets or checkpoints',
        'integration': 'requires external artifacts declared by the test; missing inputs are failures',
        'development': 'requires real source or derived Development data',
        'pretrained': 'requires the verified official YOLOv8-s pretrained checkpoint',
        'trained_checkpoint': 'requires the dated Development training run and its original source archive',
        'smoke': 'executes a real optimizer step or a short Development training run',
    }.items():
        config.addinivalue_line('markers', f'{marker}: {description}')


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    for item in items:
        # Hook nhận toàn session; không phân loại test TV2/TV4 khi chạy chung.
        belongs_to_tv3 = Path(item.path).resolve().is_relative_to(TV3 / 'tests')
        if belongs_to_tv3 and item.get_closest_marker('integration') is None:
            item.add_marker(pytest.mark.unit)


@pytest.fixture
def tmp_path():
    """Use the allowed TV3 scratch area and remove every test fixture on teardown."""
    with tempfile.TemporaryDirectory(prefix='pytest_', dir=CACHE) as directory:
        yield Path(directory)
