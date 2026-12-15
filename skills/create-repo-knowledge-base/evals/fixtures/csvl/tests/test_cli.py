from csvl.transform import clean_rows


def test_blank_rows_are_dropped():
    assert list(clean_rows(["a;b\n", ";\n", "c;d\n"])) == [["a", "b"], ["c", "d"]]
