from ingestor.api_client import _menu_items

def test_single_menu_item_object_is_normalised():
    item = {"value": "123", "text": "One engine option"}
    assert _menu_items({"menuItem": item}) == [item]

def test_menu_item_list_is_preserved():
    items = [{"value": "1"}, {"value": "2"}]
    assert _menu_items({"menuItem": items}) == items
