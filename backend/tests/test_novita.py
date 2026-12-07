"""Le novità per il giocatore (D497): la differenza fra ciò che ha già visto del suo PG e ciò che vede adesso."""
from app import novita as NV
from conftest import login
from test_journal import dai_oggetto
from test_ki import char_id

N = "/api/novita"


def leggi(client, h, kid, **q):
    r = client.get(N, params={"pg_id": kid, **q}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_la_prima_lettura_fa_solo_l_istantanea(client, p1):
    kid = char_id(client, p1, "Kelvin")
    r = leggi(client, p1, kid)
    assert r == {"novita": [], "non_lette": 0, "nuove": []}
    assert leggi(client, p1, kid)["novita"] == []  # niente è cambiato


def test_un_oggetto_dato_dal_master_e_una_novita(client, p1):
    kid = char_id(client, p1, "Kelvin")
    leggi(client, p1, kid)
    ist = dai_oggetto(client, kid, "Mappa della torre")
    r = leggi(client, p1, kid)
    assert [(n["sezione"], n["ref"], n["testo"]) for n in r["novita"]] == [("oggetti", str(ist), "Ricevuto: «Mappa della torre» ×1")]
    assert r["non_lette"] == 1 and r["nuove"] == [r["novita"][0]["id"]]
    # letta una volta, la seconda lettura non la riscrive e non la ripropone come nuova
    r2 = leggi(client, p1, kid)
    assert len(r2["novita"]) == 1 and r2["nuove"] == []


def test_il_livello_cambiato_dal_master(client, p1, master):
    kid = char_id(client, p1, "Kelvin")
    lv = client.get(f"/api/characters/{kid}", headers=p1).json()["level"]
    leggi(client, p1, kid)
    r = client.patch(f"/api/characters/{kid}", json={"level": lv + 1}, headers=master)
    assert r.status_code == 200, r.text
    testi = [n["testo"] for n in leggi(client, p1, kid)["novita"]]
    assert f"Livello: {lv} → {lv + 1}" in testi


def test_assorbi_dopo_un_gesto_del_giocatore(client, p1):
    kid = char_id(client, p1, "Kelvin")
    leggi(client, p1, kid)
    dai_oggetto(client, kid, "Borraccia nuova")
    r = leggi(client, p1, kid, assorbi="true")
    assert r["novita"] == [] and r["nuove"] == []
    assert leggi(client, p1, kid)["novita"] == []


def test_segna_lette(client, p1):
    kid = char_id(client, p1, "Kelvin")
    leggi(client, p1, kid)
    dai_oggetto(client, kid, "Primo")
    primo = leggi(client, p1, kid)["novita"][0]["id"]
    dai_oggetto(client, kid, "Secondo")
    assert leggi(client, p1, kid)["non_lette"] == 2
    # fino al primo: il secondo, arrivato dopo, resta nuovo
    r = client.post(f"{N}/lette", json={"pg_id": kid, "fino_a": primo}, headers=p1)
    assert r.status_code == 200 and r.json() == {"non_lette": 1}
    r = client.post(f"{N}/lette", json={"pg_id": kid}, headers=p1)
    assert r.json() == {"non_lette": 0}
    assert all(n["letta"] for n in leggi(client, p1, kid)["novita"])


def test_solo_i_propri_pg(client, p1, p2):
    kid = char_id(client, p1, "Kelvin")
    assert client.get(N, params={"pg_id": kid}, headers=p2).status_code == 404
    assert client.post(f"{N}/lette", json={"pg_id": kid}, headers=p2).status_code == 404
    assert client.get(N, params={"pg_id": kid}).status_code == 401


def test_le_novita_sono_del_giocatore(client, p1, master):
    """Il Master che guarda lo stesso PG ha la sua istantanea: le sue letture non consumano quelle del giocatore."""
    kid = char_id(client, p1, "Kelvin")
    leggi(client, p1, kid)
    leggi(client, master, kid)
    dai_oggetto(client, kid, "Sigillo")
    assert len(leggi(client, master, kid)["novita"]) == 1
    assert len(leggi(client, p1, kid)["novita"]) == 1


# ---------- la differenza, senza server ----------

def _ist(**sezioni):
    base = {s.chiave: {} for s in NV.SEZIONI}
    return {**base, **sezioni}


def test_differenza_compare_sparisce_cambia():
    prima = _ist(oggetti={"1": ["Corona", 72], "2": ["Borraccia", 1]}, livello={"=": ["", 1]},
                 reputazione={"organizzazione:9": ["Valeria", "500 (Amico)"]},
                 partecipazioni={"4": ["Le prove contro Riddic", "in_corso"]})
    dopo = _ist(oggetti={"1": ["Corona", 70], "3": ["Biglietto", 1]}, livello={"=": ["", 2]},
                reputazione={"organizzazione:9": ["Valeria", "620 (Venerato)"]},
                partecipazioni={"4": ["Le prove contro Riddic", "chiusa"]}, status={"8": ["Silenzio", None]})
    testi = [d["testo"] for d in NV.differenza(prima, dopo)]
    assert testi == [
        "Livello: 1 → 2",
        "Oggetto «Corona»: ×72 → ×70", "Ricevuto: «Biglietto» ×1", "Non hai più: «Borraccia»",
        "Nuovo status: «Silenzio»",
        "Reputazione con «Valeria»: 500 (Amico) → 620 (Venerato)",
        "Missione «Le prove contro Riddic»: in corso → chiusa",
    ]


def test_una_sezione_che_prima_non_c_era_non_dice_niente():
    prima = {"oggetti": {}}
    dopo = _ist(oggetti={"1": ["Corona", 1]}, abilita={"5": ["Colpo Furtivo", None]})
    assert [d["sezione"] for d in NV.differenza(prima, dopo)] == ["oggetti"]


def test_tenute_al_massimo(client, p1, monkeypatch):
    monkeypatch.setattr(NV, "TENUTE", 2)
    kid = char_id(client, p1, "Kelvin")
    leggi(client, p1, kid)
    for nome in ("A1", "A2", "A3"):
        dai_oggetto(client, kid, nome)
        leggi(client, p1, kid)
    assert [n["testo"] for n in leggi(client, p1, kid)["novita"]] == ["Ricevuto: «A3» ×1", "Ricevuto: «A2» ×1"]
    assert login  # il modulo usa il login del conftest tramite le fixture
