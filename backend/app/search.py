"""Plural-tolerant search: the forms of a query worth looking for.

Search matches substrings, so "tomato" already finds "tomatoes". The other way round needs help:
"tomatoes" must find "tomato", "berries" "strawberry", "berry" "blueberries", "leaves" "bay leaf".
Each word of the query is expanded into the forms English plurals take, and a recipe matches if
its title or an ingredient contains any combination. The rules are deliberately simple (no
dictionary): an extra form can only widen a search, never hide something the plain query finds.
"""

from itertools import islice, product

MAX_FORMS = 32  # a long query multiplies forms; beyond this, the rest are dropped


def word_forms(word: str) -> list[str]:
    """`word` first, then the forms it may take in singular or plural."""
    forms = [word]
    if len(word) <= 3:
        return forms  # "egg", "oil", "gas": too short to guess safely
    if word.endswith("ies"):  # berries -> berry, cookies -> cookie
        forms += [word[:-3] + "y", word[:-1]]
    elif word.endswith("ves"):  # leaves -> leaf, knives -> knife, cloves stays clove
        forms += [word[:-3] + "f", word[:-3] + "fe", word[:-1]]
    elif word.endswith(("oes", "ches", "shes", "xes", "zes", "sses")):  # tomatoes, peaches, radishes
        forms += [word[:-2], word[:-1]]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):  # onions -> onion
        forms.append(word[:-1])
    elif word.endswith("y") and word[-2] not in "aeiou":  # berry -> berri(es)
        forms.append(word[:-1] + "i")
    elif word.endswith("fe"):  # knife -> kniv(es)
        forms.append(word[:-2] + "v")
    elif word.endswith("f"):  # leaf -> leav(es)
        forms.append(word[:-1] + "v")
    return list(dict.fromkeys(forms))


def search_forms(needle: str) -> list[str]:
    """Every way to spell a normalized query with its words' forms, the query itself first."""
    words = needle.split()
    combos = islice(product(*(word_forms(w) for w in words)), MAX_FORMS)
    return list(dict.fromkeys(" ".join(c) for c in combos))
