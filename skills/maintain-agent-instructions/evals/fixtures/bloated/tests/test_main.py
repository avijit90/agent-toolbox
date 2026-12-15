from app.main import get_order


def test_get_order():
    assert get_order("o1").id == "o1"
