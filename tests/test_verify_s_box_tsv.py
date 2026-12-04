"""Offline verify script for logged S-box TSV files."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from src.mixed_targets import identity_mixed_table
from src.primary_targets import identity_cube_table
from src.utils import save_s_box_tsv

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify_s_box_tsv.py"


def _load_verify_module():
    spec = importlib.util.spec_from_file_location("verify_s_box_tsv", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_factors_from_path_reads_axbxc_token():
    verify = _load_verify_module()
    assert verify.factors_from_path(Path("logs/first-5x5x5.tsv")) == (5, 5, 5)
    assert verify.factors_from_path(Path("odd-name.tsv")) is None


def test_verify_identity_cube_named_tsv_fails_strength_by_default(tmp_path: Path, capsys):
    verify = _load_verify_module()
    path = tmp_path / "first-5x5x5.tsv"
    save_s_box_tsv(path, identity_cube_table(5))
    assert verify.main([str(path)]) == 1
    err = capsys.readouterr().err
    assert "FAIL" in err
    assert "product-group strength" in err


def test_verify_identity_cube_passes_scoreability_only(tmp_path: Path):
    verify = _load_verify_module()
    path = tmp_path / "first-5x5x5.tsv"
    save_s_box_tsv(path, identity_cube_table(5))
    assert verify.main([str(path), "--scoreability-only"]) == 0


def test_verify_wrong_size_cube_fails(tmp_path: Path):
    verify = _load_verify_module()
    path = tmp_path / "first-5x5x5.tsv"
    # Flat size 4, not 125 -- mirrors undersized logged artifacts.
    save_s_box_tsv(path, [["00", "01"], ["02", "03"]])
    assert verify.main([str(path)]) == 1


def test_verify_mixed_identity_fails_strength_by_default(tmp_path: Path):
    verify = _load_verify_module()
    path = tmp_path / "candidate.tsv"
    save_s_box_tsv(path, identity_mixed_table((5, 5, 7)))
    assert verify.main([str(path), "--factors", "5x5x7"]) == 1


def test_verify_mixed_identity_passes_scoreability_only(tmp_path: Path):
    verify = _load_verify_module()
    path = tmp_path / "candidate.tsv"
    save_s_box_tsv(path, identity_mixed_table((5, 5, 7)))
    assert verify.main([str(path), "--factors", "5x5x7", "--scoreability-only"]) == 0


def test_verify_missing_file_fails(tmp_path: Path):
    verify = _load_verify_module()
    missing = tmp_path / "first-5x5x5.tsv"
    assert verify.main([str(missing)]) == 1


def test_verify_unparsable_factors_fails(tmp_path: Path):
    verify = _load_verify_module()
    path = tmp_path / "no-factors.tsv"
    save_s_box_tsv(path, identity_cube_table(5))
    assert verify.main([str(path)]) == 1
