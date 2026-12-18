import pandas as pd
import pytest

from eu_impact.build.preview_merge import combine, overview
from eu_impact.distributed import TABLES


def _folder(path, project_id):
    path.mkdir()
    for name in TABLES:
        frame = pd.DataFrame({"project_id": [project_id]})
        if name == "projects":
            frame = frame.assign(objective="o", results_summary=None, retrieved_at="t")
        frame.to_parquet(path / f"{name}.parquet", index=False)
    return path


def test_combine_stacks_folders_into_one_row_per_project(tmp_path):
    tables = combine([_folder(tmp_path / "b", "2"), _folder(tmp_path / "a", "1")])
    assert list(overview(tables)["project_id"]) == ["1", "2"]


def test_combine_refuses_a_repeated_project(tmp_path):
    with pytest.raises(ValueError, match="repeats"):
        combine([_folder(tmp_path / "a", "1"), _folder(tmp_path / "b", "1")])
