"""The projection example binds GFE law digests to the producer's arrays."""

import importlib.util
from pathlib import Path

from aii_evidence.conventions import GFE
from aii_evidence.graph import digest

ROOT = Path(__file__).resolve().parents[1]


def _load_example():
    path = ROOT / "examples" / "compare_projection.py"
    spec = importlib.util.spec_from_file_location("compare_projection_example", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _side(policy_weights, policy_prior):
    return {
        "recognition": [1],
        "joint": [2],
        "prediction": [3],
        "channel": [4],
        "candidate": [5],
        "policy_weights": policy_weights,
        "policy_prior": policy_prior,
    }


def test_gfe_law_digests_use_the_producer_arrays():
    module = _load_example()
    producer = {
        "objectives": {"GFE": {"term_id": GFE, "pinned_label": "labelled"}},
        "posterior": {
            "preference": [0.5],
            "coarse": _side([6], [7]),
            "fine": _side([8], [9]),
        },
        "uniform": {
            "preference": [0.5],
            "coarse": _side([10], [11]),
            "fine": _side([12], [13]),
        },
    }

    profile = module.profile("GFE", producer, "posterior", {"id": "projection/GFE@1"})

    assert profile["fields"]["policy_weights"] == [digest([6]), digest([8])]
    assert profile["fields"]["policy_prior"] == [digest([7]), digest([9])]
