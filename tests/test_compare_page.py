import pandas as pd

from eu_impact.build.compare_page import render, table_data


def test_table_data_leaves_out_reviews_and_empty_metrics():
    projects = pd.DataFrame({"project_id": ["1", "2"], "acronym": ["A", "B"], "ec_contribution": [1e6, None]})
    metrics = pd.DataFrame({"project_id": ["1", "2"], "n_outputs": [2, 1], "citations_excl_self": [None, None]})
    outputs = pd.DataFrame(
        {
            "project_id": ["1", "1", "2"],
            "is_review": [False, True, False],
            "citations_in_window": [5, 100, 50],
            "citations_excl_self": [None, None, None],
        }
    )
    publications = pd.DataFrame({"project_id": ["1", "1", "2"]})
    data = table_data(projects, metrics, outputs, publications)
    assert [key for key, _ in data["metrics"]] == ["publications", "per_million", "n_outputs", "ec_contribution"]
    assert [row["values"] for row in data["rows"]] == [[2, 5, 2, 1e6], [1, None, 1, None]]


def test_render_cannot_close_the_script():
    assert "</script>" not in render({"name": "</script>"}, "__DATA__")
