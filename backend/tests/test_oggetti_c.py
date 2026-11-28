"""Oggetti, pacchetto C: la Forgia crea una definizione del catalogo degli oggetti (docs/migrazione/archivio/OGGETTI_C.md;
D6, D163, D168).

- basta il nome (D6): ogni altro campo vuoto resta «non definito»;
- categorie, slot (alternative di insiemi di slot), requisiti per id, numeri: come l'editor del catalogo (D163);
- i passi dicono dove c'è un problema; il nome è unico nel catalogo degli oggetti;
- alla fine il Master può dare copie a un PG (D168), con la quantità; le copie impilabili stanno in una pila;
- la voce della libreria indica l'oggetto per id e ne mostra il nome di adesso (D1)."""
import pytest

from app import forge
from test_oggetti_a import CAT, cat_id, istanze, sezione
from test_passo8 import pg_id

F = "/api/forge"


def preview(client, h, draft: dict) -> dict:
    r = client.post(f"{F}/preview", json={"kind": "items", "draft": draft}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def salva(client, h, draft: dict, atteso=201) -> dict:
    r = client.post(f"{F}/entries", json={"kind": "items", "draft": draft}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def definizione(client, h, oid: int) -> dict:
    return next(o for o in sezione(client, h)["oggetti"] if o["id"] == oid)


def stat_id(client, h, codice: str) -> int:
    return next(s["id"] for s in sezione(client, h)["statistiche"] if s["codice"] == codice)


def test_the_item_wizard_has_its_steps_and_meta(client, master):
    meta = client.get(f"{F}/meta", headers=master).json()
    assert meta["steps"]["items"] == forge.WIZARDS["items"]["steps"]
    assert "items" in [k["key"] for k in meta["kinds"]] and "items" not in meta["assignable"]
    o = meta["oggetti"]
    assert {s["key"] for s in o["slot"]} >= {"anello1", "anello2", "manoPrincipale", "manoSecondaria"}
    assert any(c["nome"] == "Armi" for c in o["categorie"]) and any(s["codice"] == "STR" for s in o["statistiche"])


def test_a_name_is_enough_and_empty_fields_stay_undefined(client, master):
    """D6: una voce nasce quando il Master la nomina; un campo vuoto vuol dire «non definito», mai zero."""
    pv = preview(client, master, {"name": "Sasso strano"})
    assert pv["first_bad"] == -1
    r = salva(client, master, {"name": "Sasso strano", "valore": "", "peso": "", "durabilita": "", "livello": ""})
    o = definizione(client, master, r["entry"]["oggetto_id"])
    assert o["nome"] == "Sasso strano" and o["categorie"] == [] and o["slot"] == [] and o["requisiti"] == []
    assert [o[k] for k in ("valore", "peso", "durabilita_max", "livello_richiesto")] == [None] * 4
    assert o["impilabile"] is False and o["copie"] == 0
    assert any("catalogo degli oggetti" in m for m in r["messages"])


def test_the_wizard_writes_every_field_of_the_definition(client, master):
    dati = sezione(client, master)
    a1, magiche = cat_id(dati, "Armi a due mani"), cat_id(dati, "Armi magiche")
    dex = stat_id(client, master, "DEX")
    draft = {"name": "Lancia del Gelo", "desc": "Fredda al tatto.", "categorie": [a1, magiche],
             "alias": "Lancia gelida, ", "slot": [["manoPrincipale", "manoSecondaria"], []],
             "livello": 20, "requisiti": [{"statistica_id": dex, "valore": "150,5"}, {"statistica_id": "", "valore": ""}],
             "valore": "12,5", "peso": 6, "durabilita": "200", "impilabile": False}
    o = definizione(client, master, salva(client, master, draft)["entry"]["oggetto_id"])
    assert o["descrizione"] == "Fredda al tatto." and sorted(o["categorie"]) == sorted([a1, magiche])
    assert o["alias"] == ["Lancia gelida"]
    # due mani non è un caso: un'alternativa di due slot (scelta 3010); la riga vuota non conta
    assert o["slot"] == [["manoPrincipale", "manoSecondaria"]]
    assert o["requisiti"] == [{"statistica_id": dex, "codice": "DEX", "valore": 150.5}]
    assert (o["livello_richiesto"], o["valore"], o["peso"], o["durabilita_max"]) == (20, 12.5, 6, 200)
    anello = definizione(client, master, salva(client, master, {"name": "Anello di prova", "slot": [["anello1"], ["anello2"], ["anello1"]]})["entry"]["oggetto_id"])
    assert anello["slot"] == [["anello1"], ["anello2"]]  # due alternative di uno slot; quella ripetuta è una sola


@pytest.mark.parametrize("draft,passo", [
    ({"name": ""}, 0),
    ({"name": "Corona"}, 0),  # già nel catalogo (le monete del seed, D161)
    ({"name": "Nuovo", "alias": "Scellino"}, 0),
    ({"name": "Nuovo", "categorie": [999999]}, 0),
    ({"name": "Nuovo", "slot": [["zaino"]]}, 1),
    ({"name": "Nuovo", "slot": [["testa", "testa"]]}, 1),
    ({"name": "Nuovo", "livello": 0}, 1),
    ({"name": "Nuovo", "requisiti": [{"statistica_id": 999999, "valore": 3}]}, 1),
    ({"name": "Nuovo", "valore": -1}, 2),
    ({"name": "Nuovo", "peso": "tanto"}, 2),
    ({"name": "Nuovo", "durabilita": 1.5}, 2),
    ({"name": "Nuovo", "assignTo": 999999}, 3),
    ({"name": "Nuovo", "assignTo": "KELVIN", "qty": 0}, 3),
    ({"name": "Nuovo", "assignTo": "KELVIN", "qty": 101}, 3),  # non si impila: al più 100 copie per volta (3023)
])
def test_each_step_says_what_is_wrong(client, master, draft, passo):
    if draft.get("assignTo") == "KELVIN":
        draft = {**draft, "assignTo": pg_id(client, master, "Kelvin")}
    pv = preview(client, master, draft)
    assert pv["first_bad"] == passo, pv["steps"]
    salva(client, master, draft, atteso=422)


def test_a_requirement_with_zero_or_a_repeated_statistic_is_refused(client, master):
    dex = stat_id(client, master, "DEX")
    assert preview(client, master, {"name": "X", "requisiti": [{"statistica_id": dex, "valore": 0}]})["first_bad"] == 1
    due = [{"statistica_id": dex, "valore": 1}, {"statistica_id": dex, "valore": 2}]
    assert preview(client, master, {"name": "X", "requisiti": due})["first_bad"] == 1


def test_an_archived_category_is_not_offered(client, master):
    c = cat_id(sezione(client, master), "Arredi")
    assert client.post(f"/api/catalogo/categorie-oggetti/{c}/archivia", headers=master).status_code == 200
    assert preview(client, master, {"name": "Sedia", "categorie": [c]})["first_bad"] == 0


def test_giving_at_the_end_puts_copies_in_the_pg_bag(client, master):
    """D168: alla fine il Master può dare copie dell'oggetto a un PG; un impilabile in una pila sola (3022), uno che non
    si impila una istanza per copia (3023)."""
    kid = pg_id(client, master, "Kelvin")
    r = salva(client, master, {"name": "Freccia di frassino", "impilabile": True, "assignTo": kid, "qty": 30})
    oid = r["entry"]["oggetto_id"]
    mie = [i for i in istanze(client, master, "pg", kid) if i["oggetto_id"] == oid]
    assert [i["quantita"] for i in mie] == [30] and r["entry"]["assigned_to"] == kid
    assert any("Kelvin riceve" in m for m in r["messages"])
    r = salva(client, master, {"name": "Daga d'osso", "durabilita": 40, "assignTo": kid, "qty": 2})
    mie = [i for i in istanze(client, master, "pg", kid) if i["oggetto_id"] == r["entry"]["oggetto_id"]]
    assert [(i["quantita"], i["durabilita"]) for i in mie] == [(1, 40), (1, 40)]
    # senza PG nessuna copia
    r = salva(client, master, {"name": "Solo catalogo", "qty": 5})
    assert definizione(client, master, r["entry"]["oggetto_id"])["copie"] == 0 and r["entry"]["assigned_to"] is None


def test_the_library_entry_points_to_the_item_by_id(client, master):
    """D1: la voce indica l'oggetto per id e mostra il nome di adesso; non tiene copia della definizione."""
    r = salva(client, master, {"name": "Elmo vecchio", "peso": 3})
    e, oid = r["entry"], r["entry"]["oggetto_id"]
    assert "oggetto" not in e["data"] and "3 kg" in e["summary"]
    assert client.patch(f"{CAT}/{oid}", json={"nome": "Elmo antico"}, headers=master).status_code == 200
    lib = client.get(f"{F}/library", params={"kind": "items"}, headers=master).json()
    assert [(x["name"], x["oggetto_id"]) for x in lib] == [("Elmo antico", oid)]
    # togliere la voce dalla libreria non tocca il catalogo
    assert client.delete(f"{F}/entries/{e['id']}", headers=master).status_code == 204
    assert definizione(client, master, oid)["nome"] == "Elmo antico"


def test_a_player_cannot_use_the_item_wizard(client, p1):
    assert client.post(f"{F}/entries", json={"kind": "items", "draft": {"name": "Mio"}}, headers=p1).status_code == 403
