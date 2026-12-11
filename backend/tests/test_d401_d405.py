"""Le regole dell'autore del 4/12 sugli incantesimi improvvisati (D401–D405; revisione 0099; prova «Magia» §5).

- D401: un incantesimo si usa senza una definizione (nello scontro e nel gesto), con le stesse funzioni di ogni
  lancio; l'uso si registra con la definizione in linea e non nasce nessuna abilità. L'origine «improvvisato» di una
  richiesta non diventa più una skill (B3).
- D402: la fusione di incantesimi conosciuti: l'unione di sfere ed effetti, il livello lo conferma il Master.
- D403: ciò che un PG ha visto lanciare è un dato (filtrato dalla visione; solo le sfere che riconosce).
- D404: consolidare un improvvisato con la pratica (una richiesta) o subito in uno slot del grimorio.
- D405: stesso nome, altra idea → una variante collegata, mai la definizione dell'altro (B4).
"""
import pytest
from sqlalchemy import func, select

from app import abilita as AB
from app import visione
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, IncantesimoVisto, Npc, Oggetto, PgAbilita, UsoAbilita, Voce
from test_passo7a import cat, crea, sfera
from test_passo7b import dai
from test_passo7c import conoscenza, start

VIS_DANNO = M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False, mp=0)
IGNIS_DANNO = M(EFF("danno", F("fissa", tipo="Ignis", min=5)), tiro_colpire=False, mp=0)


def _def(c, nome="Lampo improvviso", sfere=("Vis",), livello=3, mech=VIS_DANNO, **extra) -> dict:
    return {"nome": nome, "descrizione": "Un lampo di forza pura", "sfere": [sfera(c, s) for s in sfere],
            "livello_lancio": livello, "mech": mech, **extra}


def _gesto(client, h, definizione, modo="stima", atteso=200, chi=1, **extra) -> dict:
    r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": chi}, "improvvisato": definizione,
                                        "bersagli": [{"tipo": "voce", "nome": "Golem", "hp": 1000}], "modo": modo,
                                        **extra}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def _conta_abilita() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Abilita))


def _istanze(pg_id=1) -> list[int]:
    with SessionLocal() as db:
        return sorted(db.scalars(select(PgAbilita.abilita_id).where(PgAbilita.pg_id == pg_id)))


# ================================================================ D401

def test_d401_il_gesto_improvvisato_passa_dal_motore_e_non_crea_abilita(client, master, p1):
    """Kelvin (Vis al grado I) improvvisa un incantesimo di Vis che richiede il livello 3: scarto 2, l'effetto si ferma
    al grado, il Mana si paga sul grado, il backlash si tira. L'uso si registra con la definizione in linea; nessuna
    voce del catalogo e nessuna istanza nasce. La conoscenza di Vis conta l'uso, come per ogni incantesimo."""
    c = cat(client, master)
    vis = dai(client, master, conoscenza(client, master, "Vis"), grado=1)["id"]
    prima_cat, prima_ist = _conta_abilita(), _istanze()
    s = _gesto(client, p1, _def(c))  # il giocatore ne vede la stima
    assert s["paradigma"]["overcast"] is True and s["paradigma"]["livello_lancio"] == 3
    assert s["paradigma"]["efficacia"] == 1  # l'effetto si ferma al grado (D391)
    _gesto(client, p1, _def(c), modo="applica", atteso=403)  # il livello lo giudica il Master
    out = _gesto(client, master, _def(c), modo="applica", tiri={"backlash:imp:1": 100})
    u = out["uso"]
    assert u["improvvisato"] is True and u["istanza_id"] is None and u["portatore"] == {"pg_id": 1}
    assert u["definizione"]["nome"] == "Lampo improvviso" and u["livello_lancio"] == 3 and u["overcast"] is True
    assert u["backlash"]["probabilita"] > 0 and u["backlash"]["tiro"] == 100 and u["backlash"]["avvenuto"] is False
    # il costo in Mana delle regole è entrato nella meccanica (D395: pagato sul grado)
    assert u["definizione"]["mech"]["costi"]
    assert (_conta_abilita(), _istanze()) == (prima_cat, prima_ist)
    with SessionLocal() as db:
        assert db.get(PgAbilita, vis).usi == 1
    # nello storico del PG, con ciò che serve per consolidarlo
    r = client.get("/api/improvvisati/pg/1", headers=p1)
    assert r.status_code == 200 and [x["id"] for x in r.json()["usi"]] == [u["id"]]
    # e ciò fra cui sceglie: le sfere (quelle studiate segnate) e gli incantesimi che conosce, da fondere
    sf = {x["id"]: x["studiata"] for x in r.json()["sfere"]}
    assert sf[sfera(c, "Vis")] is True and sf[sfera(c, "Ignis")] is False
    assert all(x["livello_lancio"] is None or x["livello_lancio"] >= 1 for x in r.json()["incantesimi"])


def test_d401_definizione_non_valida(client, master):
    c = cat(client, master)
    _gesto(client, master, _def(c, sfere=("Vis", "Vis")), atteso=422)
    _gesto(client, master, _def(c, mech={"v": 1, "tipo": "incantesimo", "effetti": []}), atteso=422)
    _gesto(client, master, {**_def(c), "livello_lancio": 11}, atteso=422)
    # una fonte che il PG non conosce
    altro = crea(client, master, tipo="incantesimo", nome="Saetta altrui", mech=VIS_DANNO, sfere=[sfera(c, "Vis")],
                 livello_lancio=1)["id"]
    _gesto(client, master, _def(c, fonti=[altro]), atteso=422)


def test_d401_lo_scontro_improvvisa_registra_e_annulla(client, master, p1):
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=3)
    sc = start(client, master)
    body = {"version": sc["version"], "attore": "p1", "improvvisato": _def(c), "bersagli": ["n1"], "forza": True}
    r = client.post(f"/api/scontri/{sc['id']}/anteprima", json={k: v for k, v in body.items()
                                                                 if k not in ("version", "forza")}, headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["paradigma"]["overcast"] is False
    assert client.post(f"/api/scontri/{sc['id']}/azione", json=body, headers=p1).status_code == 403
    r = client.post(f"/api/scontri/{sc['id']}/azione", json=body, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    assert any("Lampo improvviso" in e["t"] if isinstance(e, dict) else "Lampo improvviso" in e
               for e in sc["state"]["registro"])
    # non si offre come abilità da usare, e la sua chiave non si riusa
    assert not any(a["id"].startswith("imp:") for a in sc["state"]["combattenti"]["p1"]["abilita"])
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1",
                                                             "abilita": "imp:1", "bersagli": ["n1"], "forza": True},
                    headers=master)
    assert r.status_code == 422
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))).one()
        assert u.scontro_id == sc["id"] and u.pg_id == 1 and u.definizione["livello_lancio"] == 3
    # né l'abilità né l'improvvisato insieme
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={**body, "version": sc["version"], "abilita": "x"},
                    headers=master)
    assert r.status_code == 422
    # «Annulla» toglie l'uso improvvisato
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))) == 0


def test_d401_la_richiesta_improvvisata_non_diventa_una_skill(client, master, p1):
    """Prova «Magia», B3: una richiesta con l'origine «improvvisato» è rifiutata (si usa con «Improvvisa»)."""
    c = cat(client, master)
    draft = {"name": "Dardi di tempesta", "effect": "Una pioggia di dardi", "origin": "improvvisato",
             "spheres": [{"s": "Vis", "role": "forma"}], "level": 2, "charId": "1", "mech": VIS_DANNO}
    r = client.post("/api/tickets/incanti", json={"kind": "spells", "draft": draft}, headers=p1)
    assert r.status_code == 422 and "improvvisato" in r.json()["detail"].lower(), r.text
    draft["origin"] = "pratica"
    r = client.post("/api/tickets/incanti", json={"kind": "spells", "draft": draft}, headers=p1)
    assert r.status_code == 201, r.text
    assert sfera(c, "Vis")


# ================================================================ D402

def test_d402_la_fusione_unisce_sfere_ed_effetti(client, master, p1):
    c = cat(client, master)
    a = crea(client, master, tipo="incantesimo", nome="Saetta di forza", mech=VIS_DANNO, sfere=[sfera(c, "Vis")],
             livello_lancio=2)["id"]
    b = crea(client, master, tipo="incantesimo", nome="Fiammella", mech=IGNIS_DANNO, sfere=[sfera(c, "Ignis")],
             livello_lancio=4)["id"]
    dai(client, master, a)
    r = client.post("/api/improvvisati/bozza", json={"pg_id": 1, "fonti": [a, b]}, headers=p1)
    assert r.status_code == 422  # Fiammella non la conosce
    dai(client, master, b)
    r = client.post("/api/improvvisati/bozza", json={"pg_id": 1, "fonti": [a, b]}, headers=p1)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["nome"] == "Saetta di forza + Fiammella" and d["sfere"] == [sfera(c, "Vis"), sfera(c, "Ignis")]
    assert len(d["mech"]["effetti"]) == 2 and "costi" not in d["mech"] and d["livello_lancio"] == 4
    assert d["livello_da_confermare"] is True
    # un altro giocatore non fonde per Kelvin
    from conftest import login
    assert client.post("/api/improvvisati/bozza", json={"pg_id": 1, "fonti": [a]},
                       headers=login(client, "giocatore2")).status_code == 404
    # la bozza si lancia come improvvisato…
    out = _gesto(client, master, {**{k: d[k] for k in ("nome", "descrizione", "sfere", "mech", "fonti")},
                                  "livello_lancio": 4}, modo="applica")
    assert out["uso"]["definizione"]["fonti"] == [a, b]
    # …o si propone come incantesimo permanente
    r = client.post("/api/improvvisati/proposta", json={"pg_id": 1, "definizione": {
        **{k: d[k] for k in ("nome", "descrizione", "sfere", "mech", "fonti")}, "livello_lancio": 4}}, headers=p1)
    assert r.status_code == 201, r.text
    assert r.json()["decisione_tipo"] == "incantesimo"


# ================================================================ D403

def _rivela(pg_id: int, npc_id: int, grado: int) -> None:
    with SessionLocal() as db:
        visione.rivela(db, db.get(Character, pg_id), db.get(Npc, npc_id), "", grado)
        db.commit()


def test_d403_chi_vede_lanciare_tiene_effetti_e_sfere_che_riconosce(client, master, p1):
    """Kelvin conosce Ignis, non Vis. Il PG 2 lancia nello scontro un incantesimo di Vis e Ignis: Kelvin ne tiene il
    nome, gli effetti (senza costi) e la sola sfera Ignis. Imitarlo parte da lì."""
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Ignis"))
    lancia = crea(client, master, tipo="incantesimo", nome="Lancia di vapore", sfere=[sfera(c, "Vis"), sfera(c, "Ignis")],
                  mech=M(EFF("danno", F("fissa", tipo="Ignis", min=7)), tiro_colpire=False, mp=10),
                  livello_lancio=3)["id"]
    iid = dai(client, master, lancia, pid=2)["id"]
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p2",
                                                             "abilita": f"ist:{iid}", "bersagli": ["n1"],
                                                             "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    r = client.get("/api/improvvisati/visti?pg_id=1", headers=p1)
    [v] = r.json()["visti"]
    assert v["nome"] == "Lancia di vapore" and v["abilita_id"] == lancia and v["chi"]["tipo"] == "pg"
    assert [s["id"] for s in v["sfere"]] == [sfera(c, "Ignis")]
    with SessionLocal() as db:
        m = db.get(IncantesimoVisto, v["id"]).mech
        assert "costi" not in m and m["effetti"]
    # PG 2 non vede sé stesso
    assert client.get("/api/improvvisati/visti?pg_id=2", headers=master).json()["visti"] == []
    # imitare: la bozza parte dal visto, con le sole sfere riconosciute
    d = client.post("/api/improvvisati/bozza", json={"pg_id": 1, "visti": [v["id"]]}, headers=p1).json()
    assert d["sfere"] == [sfera(c, "Ignis")] and d["livello_lancio"] is None and d["nome"] == "Lancia di vapore"
    # un visto altrui non si cita
    assert client.post("/api/improvvisati/bozza", json={"pg_id": 2, "visti": [v["id"]]},
                       headers=master).status_code == 422


def test_d403_chi_non_esiste_per_il_pg_non_si_vede(client, master, p1):
    """Il Master nasconde a Kelvin un PNG: il PNG lancia, Kelvin non ne tiene nulla."""
    from test_passo7b import npc_id
    c = cat(client, master)
    nid = npc_id()
    lancia = crea(client, master, tipo="incantesimo", nome="Ombra lesta", sfere=[sfera(c, "Vis")],
                  mech={**VIS_DANNO, "cooldown": {"valore": 0, "unita": "turni"}},  # D465: si lancia due volte
                  livello_lancio=1)["id"]
    iid = dai(client, master, lancia, tipo="npc", pid=nid)["id"]
    _rivela(1, nid, visione.NULLA)
    out = client.post("/api/gesto", json={"chi": {"tipo": "npc", "id": nid}, "abilita": f"ist:{iid}",
                                          "bersagli": [{"tipo": "pg", "id": 1}], "modo": "applica"}, headers=master)
    assert out.status_code == 200, out.text
    assert client.get("/api/improvvisati/visti?pg_id=1", headers=p1).json()["visti"] == []
    _rivela(1, nid, visione.ESATTO)
    out = client.post("/api/gesto", json={"chi": {"tipo": "npc", "id": nid}, "abilita": f"ist:{iid}",
                                          "bersagli": [{"tipo": "pg", "id": 1}], "modo": "applica"}, headers=master)
    assert out.status_code == 200, out.text
    [v] = client.get("/api/improvvisati/visti?pg_id=1", headers=p1).json()["visti"]
    assert v["sfere"] == []  # Vis non l'ha studiata: la sfera non la riconosce


# ================================================================ D404

def _grimorio(client, master, pg_id=1) -> int:
    with SessionLocal() as db:
        gid = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Grimorio Basilare"))
        assert db.get(Oggetto, gid).slot_incantesimi == 2  # D397: il Dardo arcano e 2 slot liberi
    r = client.post("/api/oggetti/dai", json={"oggetto_id": gid, "portatore": {"tipo": "pg", "id": pg_id}},
                    headers=master)
    assert r.status_code == 200, r.text
    return r.json()["ids"][0]


def _improvvisa(client, master, nome) -> int:
    uid = _gesto(client, master, _def(cat(client, master), nome=nome), modo="applica")["uso"]["id"]
    # D416: la stessa idea ha la ricarica di un incantesimo del suo livello; passa un minuto di gioco fra un lancio e
    # l'altro
    with SessionLocal() as db:
        from app import tempo
        tempo.avanza_orologio(db, 60)
        db.commit()
    return uid


def _scrivi(client, h, uso_id, g, atteso=200) -> dict:
    r = client.post(f"/api/improvvisati/usi/{uso_id}/consolida", json={"modo": "grimorio", "oggetto_istanza_id": g},
                    headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def test_d404_scrivere_in_uno_slot_libero_consolida_subito(client, master, p1):
    """D404, rivista da D447: scrivere un improvvisato nel grimorio passa dalla richiesta del grimorio, con la
    definizione dell'uso già scritta; lo slot è tenuto mentre il Master decide, e accettata si riempie."""
    g = _grimorio(client, master)
    usi = [_improvvisa(client, master, n) for n in ("Primo lampo", "Secondo lampo", "Terzo lampo")]
    r = client.get("/api/improvvisati/pg/1", headers=p1).json()
    [gr] = r["grimori"]
    assert (gr["oggetto_istanza_id"], gr["slot"], gr["liberi"]) == (g, 2, 2)
    tk = _scrivi(client, p1, usi[0], g)["richiesta"]
    with SessionLocal() as db:
        from app.models import Ticket
        t = db.get(Ticket, tk["id"])
        assert t.contenuto["oggetto_istanza_id"] == g and t.contenuto["uso_id"] == usi[0] and t.contenuto["sfere"]
    gr = client.get("/api/improvvisati/pg/1", headers=p1).json()["grimori"][0]
    assert (gr["liberi"], gr["in_attesa"]) == (1, 1)  # la richiesta tiene il suo slot
    r = client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    out = r.json()["esito"]["risultato"]
    assert out["grimorio"] == g
    with SessionLocal() as db:
        ist = db.get(PgAbilita, out["istanza_id"])
        a = AB.per_id(db, out["abilita_id"])
        assert (a.voce.nome, a.livello_lancio, ist.grado, float(ist.pct)) == ("Primo lampo", 3, 1, 1.0)
        assert a.mech["cooldown"]["valore"] >= 1 and a.mech["costi"]
    gr = client.get("/api/improvvisati/pg/1", headers=p1).json()["grimori"][0]
    assert (gr["liberi"], gr["in_attesa"], [s["nome"] for s in gr["scritti"]]) == (1, 0, ["Primo lampo"])
    # lo stesso uso non si scrive due volte (lo conosce già)
    _scrivi(client, p1, usi[0], g, 422)
    _scrivi(client, p1, usi[1], g)
    assert "slot liberi" in _scrivi(client, p1, usi[2], g, 422)["detail"]
    # un grimorio che non è suo
    g2 = _grimorio(client, master, pg_id=2)
    _scrivi(client, p1, usi[2], g2, 422)


def test_d404_consolidare_con_la_pratica_e_una_richiesta(client, master, p1):
    uid = _improvvisa(client, master, "Lampo da allenare")
    r = client.post(f"/api/improvvisati/usi/{uid}/consolida", json={"modo": "pratica"}, headers=p1)
    assert r.status_code == 200, r.text
    tk = r.json()["richiesta"]
    with SessionLocal() as db:
        from app.models import Ticket
        t = db.get(Ticket, tk["id"])
        assert t.contenuto["uso_id"] == uid and t.contenuto["forgia"]["origine"] == "pratica"
    r = client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        a = AB.per_nome(db, "incantesimo", "Lampo da allenare")
        r = db.scalars(select(PgAbilita).where(PgAbilita.pg_id == 1, PgAbilita.abilita_id == a.voce_id)).one()
        assert (r.grado, float(r.pct)) == (1, 1.0)
    # l'uso di un altro giocatore non si consolida
    from conftest import login
    assert client.post(f"/api/improvvisati/usi/{uid}/consolida", json={"modo": "pratica"},
                       headers=login(client, "giocatore2")).status_code == 404


def test_d404_gli_slot_sono_un_dato_della_definizione(client, master):
    r = client.post("/api/catalogo/oggetti", json={"nome": "Tomo dei venti", "slot_incantesimi": 5}, headers=master)
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        oid = db.scalar(select(Voce.id).where(Voce.nome == "Tomo dei venti"))
        assert db.get(Oggetto, oid).slot_incantesimi == 5
    r = client.patch(f"/api/catalogo/oggetti/{oid}", json={"slot_incantesimi": 1}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.get(Oggetto, oid).slot_incantesimi == 1


# ================================================================ D405

def _proponi(client, h, c, nome, sfere, mech, livello=3) -> dict:
    r = client.post("/api/improvvisati/proposta", json={"pg_id": 1, "definizione": {
        "nome": nome, "sfere": [sfera(c, s) for s in sfere], "livello_lancio": livello, "mech": mech}}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_d405_stesso_nome_altra_idea_e_una_variante_collegata(client, master, p1):
    """Prova «Magia», B4: Kelvin propone «Lancia di vapore» con la sola Ignis e un altro effetto; il Master vede
    l'originale accanto alla proposta; accettando nasce «Lancia di vapore (Kelvin)», collegata, e l'originale resta."""
    c = cat(client, master)
    orig_mech = M(EFF("danno", F("fissa", tipo="Ignis", min=7)), tiro_colpire=False, mp=0)
    orig = crea(client, master, tipo="incantesimo", nome="Lancia di vapore", sfere=[sfera(c, "Ignis"), sfera(c, "Aqua")],
                mech=orig_mech, livello_lancio=3)["id"]
    tk = _proponi(client, p1, c, "Lancia di vapore", ["Ignis"], IGNIS_DANNO)
    ctx = client.get(f"/api/richieste-abilita/{tk['id']}/contesto", headers=master)
    assert ctx.status_code == 200, ctx.text
    conf = ctx.json()["confronto"]
    assert conf["esito"] == "variante" and conf["originale"]["id"] == orig
    assert conf["originale"]["sfere"] == ["Ignis", "Aqua"] and conf["proposta"]["sfere"] == ["Ignis"]
    r = client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        v = AB.per_nome(db, "incantesimo", "Lancia di vapore (Kelvin)")
        assert v is not None and v.variante_di_id == orig and [s.sfera_id for s in v.sfere] == [sfera(c, "Ignis")]
        o = db.get(Abilita, orig)
        assert len(o.sfere) == 2 and o.mech["effetti"][0]["formula"]["min"] == 7  # l'originale non cambia
    d = next(a for a in cat(client, master)["abilita"] if a["id"] == v.voce_id)
    assert d["variante_di"] == {"id": orig, "nome": "Lancia di vapore"}


def test_d405_stesso_nome_stessa_idea_vale_la_definizione_di_prima(client, master, p1):
    c = cat(client, master)
    orig = crea(client, master, tipo="incantesimo", nome="Scintilla", sfere=[sfera(c, "Ignis")], mech=IGNIS_DANNO,
                livello_lancio=1)["id"]
    tk = _proponi(client, p1, c, "Scintilla", ["Ignis"], IGNIS_DANNO, livello=1)
    assert client.get(f"/api/richieste-abilita/{tk['id']}/contesto", headers=master).json()["confronto"]["esito"] == "stessa"
    r = client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    assert orig in _istanze()
    with SessionLocal() as db:
        assert AB.per_nome(db, "incantesimo", "Scintilla (Kelvin)") is None


# ================================================================ revisione 0099

@pytest.mark.revisione
def test_revisione_0099_seme_idempotente(client):
    from conftest import semina_revisioni
    from test_0134_un_concetto_un_posto import indietro
    indietro()  # il seme della 0104 legge le rarità com'erano prima della 0134
    with SessionLocal() as db:
        prima = semina_revisioni(db, "0099", "0104")
        assert prima["grimorio"] is not None and semina_revisioni(db, "0099", "0104") == prima
        db.commit()
