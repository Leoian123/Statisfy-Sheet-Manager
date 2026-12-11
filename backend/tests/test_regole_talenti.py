"""Regola di docs/migrazione/REGOLE/talenti.md che non aveva un test: «Unico» per un talento è solo una rarità, e lo
possono avere quanti personaggi si vuole (D77)."""
from test_passo10 import cat, dai, definizione, talento


def test_a_unique_rarity_talent_can_be_held_by_several_characters(client, master):
    tid = talento(client, master, "Occhio del falco", rarita="unico")["id"]
    for pid in (1, 2, 3):
        dai(client, master, pid, tid)
    t = definizione(cat(client, master), tid)
    assert t["rarita"] == "unico" and len(t["possessori"]) == 3
