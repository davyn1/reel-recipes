from app.search import MAX_FORMS, search_forms, word_forms


def test_word_forms_cover_common_plurals():
    assert word_forms("tomatoes")[:2] == ["tomatoes", "tomato"]
    assert "berry" in word_forms("berries") and "cookie" in word_forms("cookies")
    assert "leaf" in word_forms("leaves") and "knife" in word_forms("knives") and "clove" in word_forms("cloves")
    assert "peach" in word_forms("peaches") and "radish" in word_forms("radishes")
    assert word_forms("onions") == ["onions", "onion"]
    assert word_forms("berry") == ["berry", "berri"]
    assert word_forms("leaf") == ["leaf", "leav"]


def test_words_that_only_look_plural_stay_whole():
    for word in ["hummus", "molasses", "egg", "oil", "couscous", "anise"]:
        assert word_forms(word)[0] == word
    assert word_forms("hummus") == ["hummus"]
    assert word_forms("oil") == ["oil"]
    assert word_forms("molasses")[0] == "molasses"


def test_every_word_of_a_query_gets_its_forms_with_the_query_first():
    forms = search_forms("cherry tomatoes")
    assert forms[0] == "cherry tomatoes"
    assert "cherry tomato" in forms and "cherri tomato" in forms


def test_long_queries_are_capped():
    assert len(search_forms("berries " * 10)) == MAX_FORMS
