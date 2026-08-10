def test_recipe_str_returns_name():
    from backend.db.models import Recipe

    r = Recipe(name="Pancakes")
    assert str(r) == "Pancakes"
