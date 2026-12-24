import json

import pytest

from priorauth.data import SYNTHETIC_ROOT, NonSyntheticDataError, load_case


def test_demo_case_loads():
    case = load_case(SYNTHETIC_ROOT / "cases" / "demo-0001.json")
    assert case.synthetic is True
    assert len(case.notes) == 2


def test_case_outside_synthetic_folder_is_rejected(tmp_path):
    path = tmp_path / "case.json"
    path.write_text(json.dumps({"case_id": "x", "synthetic": True, "service": "s", "notes": []}))
    with pytest.raises(NonSyntheticDataError, match="outside"):
        load_case(path)


def test_case_without_synthetic_flag_is_rejected(tmp_path):
    path = tmp_path / "case.json"
    path.write_text(json.dumps({"case_id": "x", "service": "s", "notes": []}))
    with pytest.raises(NonSyntheticDataError, match="synthetic: true"):
        load_case(path, root=tmp_path)
