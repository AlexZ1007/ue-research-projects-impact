from eu_impact.pull.openalex import _batches


def test_batches_skip_dois_that_break_the_filter():
    dois = ["10.1/a", "10.5194/acp-2020-647,2020", "10.1/b|c", "10.1/d"]
    assert _batches(dois, 50) == [["10.1/a", "10.1/d"]]
