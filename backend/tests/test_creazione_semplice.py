"""La creazione semplice delle voci del catalogo (D426, D427; scelte tecniche 5400–5419).

- D426: una sola via, `POST /api/catalogo/voci` {tipo, nome, …}, per ogni tipo di voce; i nomi al posto degli id solo
  alla soglia (422 chiaro se non indicano nulla o indicano più voci); la risposta è la voce creata.
- D427: scritto, oppure dalla regola (app/derivabili.py): l'incantesimo nuovo senza costo o ricarica li prende dalle
  regole della magia; la specie mostra i numeri della scala; la rarità e la derivata nuove hanno chiave e ordine.
- Le voci che esistono già si leggono come prima; una voce creata così si usa subito in gioco.
"""
from sqlalchemy import select

from app import abilita as AB
from app import catalogo_json, derivabili, rules
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, Rarita
from test_passo7b import dai

V = "/api/catalogo/voci"
COLPO = M(EFF("danno", F("fissa", tipo="Vis", min=7)), tiro_colpire=False, mp=0)  # senza costo scritto


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _crea(client, h, atteso=201, **corpo) -> dict:
    return _ok(client.post(V, json=corpo, headers=h), atteso)


# ================================================================ il meccanismo

def test_derivabili_scritto_oppure_dalla_regola():
    chiamate = []

    def regola():
        chiamate.append(1)
        return 9
    out = derivabili.completa({"a": 3, "b": None, "c": " ", "d": "x"}, {"a": regola, "b": regola, "c": regola})
    assert out["valori"] == {"a": 3, "b": 9, "c": 9, "d": "x"} and out["dalla_regola"] == ["b", "c"]
    assert len(chiamate) == 2  # la regola si calcola solo per ciò che non è scritto


def test_la_via_unica_e_del_master_e_dice_i_suoi_tipi(client, master, p1):
    assert client.post(V, json={"tipo": "status", "nome": "Nebbia"}, headers=p1).status_code == 403
    tipi = {t["tipo"]: t for t in _ok(client.get(f"{V}/tipi", headers=master))["tipi"]}
    assert {"incantesimo", "oggetto", "creatura", "classe", "razza", "talento", "titolo", "status", "rarita",
            "derivata", "statistica", "sfera", "dio"} <= set(tipi)
    assert tipi["creatura"]["obbligatori"] == ["nome"] and "sfere" in tipi["incantesimo"]["per_nome"]
    assert tipi["status"]["obbligatori"] == ["nome"] and tipi["dio"]["obbligatori"] == ["nome", "dominio"]
    assert {"oggetto_id", "statistica_id"} <= set(tipi["classe"]["per_nome"])
    assert "uso" in tipi["oggetto"]["facoltativi"] and "abilita_id" in tipi["oggetto"]["per_nome"]
    r = client.post(V, json={"tipo": "drago", "nome": "X"}, headers=master)
    assert r.status_code == 422 and "incantesimo" in r.json()["detail"]


def test_ogni_tipo_nasce_dal_solo_nome(client, master):
    """D426: il nome basta (D6); la risposta è la voce creata, non la sezione del catalogo."""
    for tipo in ("skill", "passiva", "attiva", "oggetto", "creatura", "classe", "razza", "talento", "titolo", "status",
                 "dio", "dominio", "etichetta"):
        # D466: anche lo status (neutro) nasce dal solo nome; il dio chiede il suo dominio (D158, D475)
        extra = {"dio": {"dominio": "Dominio di prova"}}.get(tipo, {})
        out = _crea(client, master, tipo=tipo, nome=f"Prova {tipo}", **extra)
        assert out["tipo"] == tipo and out["voce"]["id"] == out["id"] and out["voce"]["nome"] == f"Prova {tipo}", tipo
    out = _crea(client, master, tipo="statistica", nome="Tempra", codice="TMP")
    assert out["voce"]["codice"] == "TMP"
    assert _crea(client, master, tipo="sfera", codice="Umbra")["voce"]["codice"] == "Umbra"


# ================================================================ i nomi alla soglia

def test_un_nome_al_posto_dell_id_e_mai_salvato(client, master):
    out = _crea(client, master, tipo="classe", nome="Arcanista",
                concessioni=[{"oggetto_id": "Dardo arcano"}, {"oggetto_id": "grimorio basilare"}])
    with SessionLocal() as db:
        from app import catalogo
        dardo = catalogo.trova(db, "abilita", "Dardo arcano", "incantesimo").id
        grimorio = catalogo.trova(db, "oggetto", "Grimorio Basilare").id
    assert sorted(c["oggetto_id"] for c in out["voce"]["concessioni"]) == sorted([dardo, grimorio])
    # un id resta un id
    out = _crea(client, master, tipo="talento", nome="Vista lunga", concessioni=[{"oggetto_id": dardo}])
    assert [c["oggetto_id"] for c in out["voce"]["concessioni"]] == [dardo]


def test_un_nome_che_non_indica_una_sola_voce_e_un_422_chiaro(client, master):
    r = client.post(V, json={"tipo": "classe", "nome": "X", "concessioni": [{"oggetto_id": "Dardo arcanissimo"}]},
                    headers=master)
    assert r.status_code == 422 and "non è nel catalogo" in r.json()["detail"] and "Dardo arcano" in r.json()["detail"]
    a = _crea(client, master, tipo="skill", nome="Eco")["id"]
    b = _crea(client, master, tipo="status", nome="Eco", polarita="buono")["id"]
    r = client.post(V, json={"tipo": "titolo", "nome": "Y", "concessioni": [{"oggetto_id": "Eco"}]}, headers=master)
    detail = r.json()["detail"]
    assert r.status_code == 422 and f"id {a}" in detail and f"id {b}" in detail and "Indica l'id" in detail
    # con il tipo che il campo indica non c'è ambiguità: lo status di un'aggiunta è uno status
    assert _crea(client, master, tipo="classe", nome="Z", parent_id="Mago")["voce"]["madre"]


# ================================================================ D427: l'incantesimo

def test_incantesimo_minimo_costo_e_ricarica_dalla_regola_e_si_lancia(client, master):
    out = _crea(client, master, tipo="incantesimo", nome="Scintilla", sfere=["Vis"], livello_lancio=1, mech=COLPO)
    v = out["voce"]
    assert v["costo_dalla_regola"] and v["ricarica_dalla_regola"]
    assert v["regola"] == {"costo": rules.spell_cost(1), "ricarica": rules.spell_cd(1)}
    assert v["mech"]["costi"][0]["valore"] == rules.spell_cost(1) and v["mech"]["cooldown"]["valore"] == rules.spell_cd(1)
    # cambiata la regola, cambia anche lui (D418)
    _ok(client.put("/api/regole/magia_costo_coefficiente", json={"valore": 7}, headers=master))
    letto = next(a for a in _ok(client.get("/api/abilita", headers=master))["abilita"] if a["id"] == out["id"])
    assert letto["mech"]["costi"][0]["valore"] == letto["regola"]["costo"] != v["regola"]["costo"]
    # si usa subito: Kelvin la conosce e la lancia, paga ciò che la scheda dice
    iid = dai(client, master, out["id"])["id"]
    scheda = _ok(client.get("/api/characters/1", headers=master))
    pagato, prima = next(x for x in scheda["abilita"] if x["abilita_id"] == out["id"])["costo_pagato"], scheda["resources"]["mp"]
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": f"ist:{iid}", "modo": "applica",
                                        "bersagli": [{"tipo": "voce", "nome": "Golem", "hp": 1000}]}, headers=master))
    assert _ok(client.get("/api/characters/1", headers=master))["resources"]["mp"] == prima - pagato


def test_incantesimo_un_valore_scritto_resta_del_master(client, master):
    gratis = M(EFF("danno", F("fissa", tipo="Vis", min=7)), tiro_colpire=False, mp=0,
               costi=[{"risorsa": "MP", "valore": 0}], cooldown={"valore": 0, "unita": "turni"})
    v = _crea(client, master, tipo="incantesimo", nome="Soffio", sfere=["Vis"], livello_lancio=3, mech=gratis)["voce"]
    assert not v["costo_dalla_regola"] and not v["ricarica_dalla_regola"]
    assert v["mech"]["costi"][0]["valore"] == 0 and v["mech"]["cooldown"]["valore"] == 0
    # senza meccanica non c'è nulla da completare, ma la lettura dice i valori della regola; senza livello, nemmeno
    v = _crea(client, master, tipo="incantesimo", nome="Idea", sfere=["Vis"], livello_lancio=2)["voce"]
    assert v["mech"] is None and v["regola"] == {"costo": rules.spell_cost(2), "ricarica": rules.spell_cd(2)}
    v = _crea(client, master, tipo="incantesimo", nome="Idea senza livello", sfere=["Vis"])["voce"]
    assert v["mech"] is None and v["regola"] is None and not v["costo_dalla_regola"]


def test_le_abilita_che_esistono_si_leggono_come_prima(client, master):
    """Le voci del seme non passano dalla nascita: la loro meccanica letta è quella di D418, i flag quelli di prima, e
    il catalogo esportato non cambia leggendolo."""
    with SessionLocal() as db:
        prima = catalogo_json.esporta(db)
        flags = {a.voce_id: (a.costo_dalla_regola, a.ricarica_dalla_regola, a.mech) for a in db.scalars(select(Abilita))}
    defs = _ok(client.get("/api/abilita", headers=master))["abilita"]
    with SessionLocal() as db:
        for d in defs:
            a = db.get(Abilita, d["id"])
            assert (a.costo_dalla_regola, a.ricarica_dalla_regola, a.mech) == flags[d["id"]]
            if a.sottotipo == "incantesimo":
                assert d["mech"] == AB.mech_letta(db, a)
        assert catalogo_json.uguali(prima, catalogo_json.esporta(db))
    dardo = next(d for d in defs if d["nome"] == "Dardo arcano")
    assert dardo["costo_dalla_regola"] and dardo["regola"]["costo"] == dardo["mech"]["costi"][0]["valore"]


def test_la_via_classica_non_cambia_con_costo_e_ricarica_scritti(client, master):
    sf = [next(s["id"] for s in _ok(client.get("/api/abilita", headers=master))["sfere"] if s["codice"] == "Vis")]
    m = M(EFF("danno", F("fissa", tipo="Vis", min=5)), tiro_colpire=False, mp=33, cooldown={"valore": 4, "unita": "turni"})
    out = _ok(client.post("/api/abilita", json={"tipo": "incantesimo", "nome": "Lampo", "sfere": sf, "livello_lancio": 2,
                                                "mech": m}, headers=master), 201)
    v = next(a for a in out["abilita"] if a["id"] == out["id"])
    assert (v["costo_dalla_regola"], v["ricarica_dalla_regola"]) == (False, False)
    assert v["mech"]["costi"] == [{"risorsa": v["mech"]["costi"][0]["risorsa"], "valore": 33, "per": "lancio", "status": ""}]


# ================================================================ D427: la specie, la rarità, la derivata

def test_creatura_minima_mostra_la_scala_e_combatte_con_quei_numeri(client, master):
    out = _crea(client, master, tipo="creatura", nome="Lupo grigio", livello_base=3, rarita="Raro")
    s = out["voce"]["scala"]
    k = rules.creature(3, "raro", "Normale")
    assert (s["livello"], s["rarita"], s["taglia"], s["vita"], s["danno"]) == (3, "raro", "Normale", k["hp"], k["dmg"])
    assert s["dalla_regola"] == ["taglia"] and s["arma"] == rules.arma_della_scala(k["dmg"])
    sc = _ok(client.post("/api/scontri", json={"pg_ids": [1], "creature": [{"creatura_id": out["id"], "count": 1}],
                                              "tiri": {"ini:p1": 20}}, headers=master))
    lupo = next(c for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici")
    assert lupo["hp_max"] == s["vita"] and lupo["nome"] == "Lupo grigio"
    # una specie del solo nome: i numeri dello scontro di oggi (livello 0, prima rarità, taglia normale)
    s0 = _crea(client, master, tipo="creatura", nome="Ombra")["voce"]["scala"]
    assert s0["dalla_regola"] == ["livello", "rarita", "taglia"] and (s0["livello"], s0["rarita"]) == (0, "comune")


def test_le_specie_che_esistono_si_leggono_come_prima(client, master):
    defs = _ok(client.get("/api/catalogo/creature", headers=master))["creature"]
    assert defs and all(set(d) >= {"id", "nome", "livello_base", "rarita", "rarita_nome", "taglia", "scala"} for d in defs)
    with SessionLocal() as db:
        from app import creature
        for d in defs:
            c = creature.specie(db, d["id"])
            assert (d["livello_base"], d["rarita"], d["taglia"]) == (c.livello_base, c.rarita, c.taglia)


def test_rarita_minima_chiave_e_ordine_dalla_regola(client, master):
    out = _crea(client, master, tipo="rarita", nome="Primordiale Antica", arma_base_min=600, molt_creatura=1000)
    v = out["voce"]
    assert out["id"] == v["chiave"] == "primordiale_antica" and v["ordine"] == 9
    # D466: ciò che non si scrive viene dalla rarità precedente (il valore degli oggetti); scritto il minimo del
    # danno base, il massimo resta aperto
    # D478: anche la crescita delle sue specie, dalla precedente (la Divina)
    assert v["dalla_regola"] == ["chiave", "ordine", "valore_oggetto", "crescita"] and v["crescita"] == 2.75
    assert v["arma_base_max"] is None
    r = client.post(V, json={"tipo": "rarita", "nome": "primordiale antica", "arma_base_min": 1, "molt_creatura": 1},
                    headers=master)
    assert r.status_code == 422 and "Esiste già" in r.json()["detail"]
    # D466: senza numeri copia quelli della rarità precedente (qui la Primordiale Antica appena nata)
    copia = _crea(client, master, tipo="rarita", nome="Senza numeri")["voce"]
    assert (copia["ordine"], copia["arma_base_min"], copia["molt_creatura"], copia["copiata_da"]) \
        == (10, 600, 1000, "primordiale_antica")
    assert copia["dalla_regola"] == ["chiave", "ordine", "arma_base_min", "arma_base_max", "molt_creatura",
                                     "valore_oggetto", "crescita"]
    with SessionLocal() as db:
        assert db.scalar(select(Rarita).where(Rarita.chiave == "primordiale_antica")).molt_creatura == 1000
    # si usa subito: una specie di quella rarità
    s = _crea(client, master, tipo="creatura", nome="Titano", livello_base=1, rarita="primordiale_antica")["voce"]["scala"]
    assert s["rarita"] == "primordiale_antica"


def test_derivata_minima_chiave_dal_nome(client, master):
    out = _crea(client, master, tipo="derivata", nome="Tempra d'acciaio", formato="int",
                formula={"somma": [5, {"stat": "STR", "molt": 1}]})
    assert out["id"] == "tempra_d_acciaio" and out["voce"]["dalla_regola"] == ["chiave"]
    r = client.post(V, json={"tipo": "derivata", "nome": "Rotta", "formato": "int", "formula": {"boh": 1}},
                    headers=master)
    assert r.status_code == 422


# ================================================================ D426: l'oggetto in un gesto

def test_oggetto_con_cio_che_fa_in_una_sola_richiesta(client, master):
    out = _crea(client, master, tipo="oggetto", nome="Bacchetta di prova", slot=[["manoPrincipale"]],
                uso={"abilita_id": "Dardo arcano"}, statistiche=[{"statistica_id": "Intelligenza", "valore": 2}])
    v = out["voce"]
    assert v["uso"] and v["uso"]["abilita_id"] and v["statistiche"][0]["valore"] == 2
    # se ciò che fa non va, non nasce nemmeno la definizione
    r = client.post(V, json={"tipo": "oggetto", "nome": "Rotto", "uso": {"abilita_id": "Nessuna abilità così"}},
                    headers=master)
    assert r.status_code == 422
    r = client.post(V, json={"tipo": "oggetto", "nome": "Rotto", "statistiche": [{"statistica_id": "Forza", "valore": 0}]},
                    headers=master)
    assert r.status_code == 422
    with SessionLocal() as db:
        from app import catalogo
        assert catalogo.trova(db, "oggetto", "Rotto") is None


def test_classe_con_il_kit_per_nome_lo_concede_al_pg(client, master):
    cid = _crea(client, master, tipo="classe", nome="Arcanista",
                concessioni=[{"oggetto_id": "Dardo arcano"}])["id"]
    _ok(client.post(f"/api/classi/pg/1", json={"classe_id": cid}, headers=master), 201)
    nomi = {a["nome"] for a in _ok(client.get("/api/characters/1", headers=master))["abilita"]}
    assert "Dardo arcano" in nomi
    with SessionLocal() as db:
        assert db.get(Character, 1) is not None
