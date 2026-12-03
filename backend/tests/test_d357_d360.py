"""D357: la Forgia chiede solo il nome; D360: l'elenco unico «Da completare» del Master (scelte tecniche 4700–4709).
Regola: docs/migrazione/REGOLE/fonti_e_concessioni.md («La Forgia» e «Da completare»).

- I wizard Classe, Razza e Titolo salvano con il solo nome.
- L'abilità iniziale di una classe è una concessione vera, per id; l'equipaggiamento sono concessioni di oggetti; il
  tipo «base» la rende sceglibile alla creazione. Talenti razziali e lingue di una razza, l'abilità di un titolo:
  concessioni, per id. Ciò che non ha un pezzo va nella descrizione.
- «Da completare» raccoglie gli abbozzi di ogni tipo, le maledizioni con «Bonus:/Malus:» senza pezzi e gli esemplari
  con «Passiva:» senza passive; solo il Master lo legge."""
from app import concessioni as CONC
from app import famigli
from app import status as ST
from app.db import SessionLocal
from app.models import Character

from conftest import login

KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _salva(client, h, kind, draft, atteso=201):
    return _ok(client.post("/api/forge/entries", json={"kind": kind, "draft": draft}, headers=h), atteso)


def _anteprima(client, h, kind, draft):
    return _ok(client.post("/api/forge/preview", json={"kind": kind, "draft": draft}, headers=h))


def _abilita(client, h, nome, tipo="passiva", **kw) -> int:
    return _ok(client.post("/api/abilita", json={"tipo": tipo, "nome": nome, **kw}, headers=h), 201)["id"]


def _definizione(client, h, sezione, chiave, vid):
    return next(x for x in _ok(client.get(f"/api/{sezione}", headers=h))[chiave] if x["id"] == vid)


def _righe(client, h):
    return _ok(client.get("/api/catalogo/da-completare", headers=h))["righe"]


# ================================================================ D357

def test_d357_la_forgia_chiede_solo_il_nome(client, master):
    for kind in ("classes", "races", "titles"):
        pv = _anteprima(client, master, kind, {"name": f"Solo nome {kind}"})
        assert pv["first_bad"] == -1, (kind, pv["steps"])
        assert _anteprima(client, master, kind, {"name": ""})["first_bad"] == 0
    k = _salva(client, master, "classes", {"name": "Monaco errante"})["entry"]
    r = _salva(client, master, "races", {"name": "Gente del guado"})["entry"]
    t = _salva(client, master, "titles", {"name": "Passante"})["entry"]
    assert _definizione(client, master, "classi", "classi", k["classe_id"])["nome"] == "Monaco errante"
    assert _definizione(client, master, "razze", "razze", r["razza_id"])["nome"] == "Gente del guado"
    tt = _definizione(client, master, "titoli", "titoli", t["titolo_id"])
    assert tt["nome"] == "Passante" and tt["rarita"] is None
    # ciò che è scritto deve però essere sensato
    assert _anteprima(client, master, "classes", {"name": "X", "minLevel": 0})["first_bad"] == 1
    assert _anteprima(client, master, "titles", {"name": "Y", "bonus": [{"code": "STR", "val": "tanto"}]})["first_bad"] == 1


def test_d357_l_abilita_iniziale_di_una_classe_e_una_concessione(client, master):
    ab = _abilita(client, master, "Giuramento del guado", tipo="attiva")
    og = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Bastone del guado", "abbozzo": True}, headers=master), 201)["id"]
    e = _salva(client, master, "classes", {
        "name": "Custode del guado", "ctype": "base", "focus": "Protegge chi attraversa", "keyStats": ["VIT"],
        "abId": ab, "equip": [{"oggetto_id": og, "qty": 2}], "tal": {"5": "Occhio lungo"}})["entry"]
    k = _definizione(client, master, "classi", "classi", e["classe_id"])
    per_id = {c["oggetto_id"]: c for c in k["concessioni"]}
    assert set(per_id) == {ab, og}
    assert per_id[og]["parametri"] == {"quantita": 2} and per_id[og]["vincolata"] is False
    assert k["scelta_creazione"] is True
    # ciò che non ha un pezzo resta nella descrizione; l'abilità non c'è come testo
    assert "Protegge chi attraversa" in k["descrizione"] and "Statistiche chiave: VIT" in k["descrizione"]
    assert "Occhio lungo" in k["descrizione"] and "Giuramento" not in k["descrizione"]
    # un id che non è un'abilità né un oggetto del catalogo: rifiutato, nulla nasce
    r = client.post("/api/forge/entries", json={"kind": "classes", "draft": {"name": "Classe fantasma", "abId": 999999}},
                    headers=master)
    assert r.status_code == 422
    assert all(x["nome"] != "Classe fantasma" for x in _ok(client.get("/api/classi", headers=master))["classi"])


def test_d357_talenti_razziali_lingue_e_abilita_di_un_titolo_sono_concessioni(client, master):
    talento = _abilita(client, master, "Pelle di fango")
    lingua = _abilita(client, master, "Lingua del guado", tipo="skill")
    e = _salva(client, master, "races", {"name": "Popolo del fango", "desc": "Vivono nelle paludi.", "origin": "Paludi",
                                         "traitIds": [talento], "langIds": [lingua], "life": 90,
                                         "mods": [{"code": "VIT", "val": 3}], "rel": [{"race": "Umani", "rel": "Alleati"}]})["entry"]
    r = _definizione(client, master, "razze", "razze", e["razza_id"])
    assert {c["oggetto_id"] for c in r["concessioni"]} == {talento, lingua}
    assert [(s["codice"], s["valore"]) for s in r["statistiche"]] == [("VIT", 3)]
    assert "Durata della vita: 90 anni" in r["descrizione"] and "Umani (Alleati)" in r["descrizione"]
    pas = _abilita(client, master, "Sguardo del passante")
    e = _salva(client, master, "titles", {"name": "Guardiano del guado", "rarity": "Raro", "abId": pas,
                                          "trigger": "Difendere il guado da solo"})["entry"]
    t = _definizione(client, master, "titoli", "titoli", e["titolo_id"])
    assert [c["oggetto_id"] for c in t["concessioni"]] == [pas]
    assert "Azione scatenante: Difendere il guado da solo" in t["descrizione"]
    # la Forgia propone le abilità e gli oggetti del catalogo, e dice quali sono lingue
    meta = _ok(client.get("/api/forge/meta", headers=master))
    assert any(a["id"] == pas for a in meta["concedibili"]["abilita"]) and "oggetti" in meta["concedibili"]


def test_d357_una_bozza_di_prima_con_il_testo_si_salva_ancora(client, master):
    """Le bozze salvate nel browser prima di D357 (abilità ed equipaggiamento scritti): il testo va in descrizione."""
    e = _salva(client, master, "classes", {"name": "Paladino del guado", "abMode": "new",
                                           "ab": {"name": "Giuramento", "res": "SP", "cost": 20, "cd": 3, "effect": "+30% difesa"},
                                           "equip": [{"name": "Spada lunga", "note": "Req 15 STR"}]})["entry"]
    k = _definizione(client, master, "classi", "classi", e["classe_id"])
    assert k["concessioni"] == []
    assert "Abilità iniziale (testo): Giuramento" in k["descrizione"] and "Spada lunga (Req 15 STR)" in k["descrizione"]


# ================================================================ D360

def test_d360_da_completare_raccoglie_gli_abbozzi_di_ogni_tipo(client, master):
    _ok(client.post("/api/catalogo/oggetti", json={"nome": "Lanterna storta", "abbozzo": True}, headers=master), 201)
    _ok(client.post("/api/catalogo/creature", json={"nome": "Rana del guado"}, headers=master), 201)
    with SessionLocal() as db:
        from app import classi
        classi.trova_o_crea(db, "Pescatore di nebbia")
        db.commit()
    righe = _righe(client, master)
    trovate = {(r["tipo"], r["nome"]) for r in righe}
    assert ("oggetto", "Lanterna storta") in trovate and ("classe", "Pescatore di nebbia") in trovate
    riga = next(r for r in righe if r["nome"] == "Lanterna storta")
    assert riga["tipo_nome"] == "Oggetto" and riga["motivo"].startswith("Abbozzo") and isinstance(riga["id"], int)
    # una voce definita non c'è; una curata lascia l'elenco
    assert ("creatura", "Rana del guado") not in trovate


def test_d360_maledizioni_ed_esemplari_che_aspettano_i_pezzi(client, master):
    with SessionLocal() as db:
        radice = ST.id_di(db, "Maledizione")
    m = _ok(client.post("/api/status", json={"nome": "Maledizione del guado", "parent_id": radice,
                                             "descrizione": "Acqua nelle ossa.\nBonus: nuota meglio\nMalus: −5 DEX"},
                        headers=master), 201)["id"]
    sp = _ok(client.post("/api/catalogo/creature", json={"nome": "Lontra del guado"}, headers=master), 201)["id"]
    with SessionLocal() as db:
        e = famigli.lega(db, db.get(Character, KELVIN), sp, descrizione="Fedele.\nPassiva: ruba i pesci",
                         oltre_il_limite=True)
        db.commit()
        eid = e.id
    righe = {(r["tipo"], r["id"]): r for r in _righe(client, master)}
    assert righe[("status", m)]["tipo_nome"] == "Maledizione" and "Malus: −5 DEX" in righe[("status", m)]["motivo"]
    assert righe[("esemplare", eid)]["pg_id"] == KELVIN and "ruba i pesci" in righe[("esemplare", eid)]["motivo"]
    # messi i pezzi (una concessione alla maledizione, una passiva all'esemplare), lasciano l'elenco
    pas = _abilita(client, master, "Ruba pesci")
    with SessionLocal() as db:
        CONC.imposta(db, m, [{"oggetto_id": pas}])
        from app.models import CreaturaIstanza
        famigli.dai_abilita(db, db.get(CreaturaIstanza, eid), pas)
        db.commit()
    righe = {(r["tipo"], r["id"]) for r in _righe(client, master)}
    assert ("status", m) not in righe and ("esemplare", eid) not in righe


def test_d360_solo_il_master(client):
    h = login(client, "giocatore1")
    assert client.get("/api/catalogo/da-completare", headers=h).status_code == 403
