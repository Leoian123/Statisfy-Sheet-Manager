"""D515, blocco 2 dello studio dei preset (P-5, P-7): le fonti del mondo concedono per una strada sola (organizzazione,
rango, possedimento, tipo di possedimento, contesto), le concessioni si scrivono per tipo e id, il ramo d'abilità si
propone solo su richiesta e passa da una richiesta di decisione, con il contratto tutto o niente per un assistente."""
from pathlib import Path

import pytest
from sqlalchemy import select

from app import abilita as AB
from app import concessioni as CN
from app import fonti_mondo as FM
from app import organizzazioni as OR
from app import pg_abilita as PA
from app import rami as RA
from app import risorse, tempo
from app.db import SessionLocal
from app.models import Character, Concessione, Npc, Possedimento, Ticket, Voce
from app.png import archivio
from app import persone
from test_regni import citta

pytestmark = pytest.mark.usefixtures("senza_esempi")
F = "/api/fonti"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _skill(db, nome: str) -> int:
    return AB.crea(db, "skill", nome).voce_id


def _png(db, nome: str) -> Npc:
    n = Npc(name=nome, level=3)
    db.add(n)
    db.flush()
    return n


def _gilda(db, nome="Gilda dei Mercanti"):
    return OR.crea(db, nome, OR.tipi(db)[0].id)


def _ha(db, p, aid) -> bool:
    return PA.conosce(db, p, aid) is not None or PA.concessa(db, p, aid) is not None


# ---------------------------------------------------------------- P-5: le fonti del mondo

def test_organizzazione_e_rango_concedono_a_chi_entra_e_a_chi_tiene_il_rango(client):
    with SessionLocal() as db:
        trattare, comando = _skill(db, "Trattare"), _skill(db, "Comando")
        g = _gilda(db)
        cap = OR.crea_rango(db, g.voce_id, "Capitano", ordine=2)
        # di partenza: l'organizzazione consegna (resta), il rango vincola (vale finché lo tiene) — risposta 1
        CN.imposta(db, g.voce_id, [{"oggetto_id": trattare}])
        CN.imposta(db, CN.fonte_per(db, "rango", cap.id), [{"oggetto_id": comando}])
        assert db.scalar(select(Concessione.vincolata).where(Concessione.rango_id == cap.id)) is True
        n = _png(db, "Marta")
        OR.entra(db, g, n)
        assert PA.conosce(db, n, trattare) is not None and PA.concessa(db, n, comando) is None
        OR.imposta_rango(db, g, n, cap.id)
        assert PA.concessa(db, n, comando) is not None
        OR.imposta_rango(db, g, n, None)
        assert PA.concessa(db, n, comando) is None
        OR.imposta_rango(db, g, n, cap.id)
        OR.esce(db, g, n)
        assert PA.concessa(db, n, comando) is None and PA.conosce(db, n, trattare) is not None  # la dotazione resta
        # PG e PNG per una strada sola (risposta 2)
        pg = db.get(Character, 1)
        OR.entra(db, g, pg, forza=True)
        assert PA.conosce(db, pg, trattare) is not None
        # rientrare non consegna di nuovo: una volta per personaggio
        OR.esce(db, g, n)
        db.rollback()


def test_il_luogo_concede_a_chi_ci_vive_o_a_chi_ci_si_trova(client, master):
    casa = citta(client, master, "Miniera di Brina")["id"]
    torre = citta(client, master, "Torre di Guardia")["id"]
    with SessionLocal() as db:
        buio, vicoli, tempra = _skill(db, "Vista al buio"), _skill(db, "Vicoli"), _skill(db, "Tempra")
        miniera = CN.fonte_per(db, "possedimento", casa)
        CN.imposta(db, miniera, [{"oggetto_id": buio, "vincolata": True},  # vale_se vuoto = il primo, «vive»
                                 {"oggetto_id": vicoli, "vincolata": True, "vale_se": "si_trova"}])
        assert {c.vale_se for c in db.scalars(select(Concessione).where(Concessione.possedimento_id == casa))} \
            == {"vive", "si_trova"}
        tipo_id = db.get(Possedimento, casa).tipo_id
        CN.imposta(db, tipo_id, [{"oggetto_id": tempra}])  # il tipo «Città» consegna a chi ci vive
        n = _png(db, "Brunilde")
        archivio.colloca(db, n, casa)
        assert PA.concessa(db, n, buio) is not None and PA.concessa(db, n, vicoli) is None
        assert PA.conosce(db, n, tempra) is not None
        persone.trova_a(db, n, casa)
        assert PA.concessa(db, n, vicoli) is not None
        persone.trova_a(db, n, torre)
        archivio.colloca(db, n, None)
        assert PA.concessa(db, n, buio) is None and PA.concessa(db, n, vicoli) is None
        assert PA.conosce(db, n, tempra) is not None
        # ciò che il PNG ha dalle fonti del mondo (la proposta di in-blocco)
        archivio.colloca(db, n, casa)
        dal = FM.del_portatore(db, n)
        assert {d["oggetto"] for d in dal} == {"Vista al buio", "Tempra"}
        assert {d["fonte_tipo"] for d in dal} == {"possedimento", "tipo_possedimento"}
        db.rollback()


def test_il_tipo_di_possedimento_che_cambia_riallinea_chi_ci_vive(client, master):
    casa = citta(client, master, "Borgo")["id"]
    with SessionLocal() as db:
        passo = _skill(db, "Passo di città")
        citta_id = db.get(Possedimento, casa).tipo_id
        CN.imposta(db, citta_id, [{"oggetto_id": passo, "vincolata": True}])
        n = _png(db, "Ugo")
        archivio.colloca(db, n, casa)
        assert PA.concessa(db, n, passo) is not None
        altro = next(v.id for v in db.scalars(select(Voce).where(Voce.tipo == "tipo_possedimento"))
                     if v.id != citta_id)
        from app import regni
        regni.modifica_possedimento(db, casa, tipo_id=altro)
        assert PA.concessa(db, n, passo) is None
        db.rollback()


def test_il_contesto_concede_solo_mentre_il_tempo_passa_in_lui(client):
    with SessionLocal() as db:
        lungo, ricordo = _skill(db, "Passo lungo"), _skill(db, "Ricordo del viaggio")
        viaggio = next(c["id"] for c in risorse.contesti(db) if c["nome"] == "Viaggio")
        CN.imposta(db, viaggio, [{"oggetto_id": lungo}, {"oggetto_id": ricordo, "vincolata": False}])
        assert db.scalar(select(Concessione.vincolata).where(Concessione.oggetto_id == lungo)) is True  # proposta
        n = _png(db, "Viandante")
        with FM.in_attivita(db, [n], viaggio):
            assert FM.attivita_di(n) == viaggio and PA.concessa(db, n, lungo) is not None
        assert FM.attivita_di(n) is None and PA.concessa(db, n, lungo) is None
        assert PA.conosce(db, n, ricordo) is not None  # la non vincolata è consegnata, e resta
        tempo.avanza_tempo(db, [n], 60, viaggio)
        assert PA.concessa(db, n, lungo) is None
        # un contesto che non concede nulla non tocca nessuno
        riposo = next(c["id"] for c in risorse.contesti(db) if c["nome"] != "Viaggio")
        with FM.in_attivita(db, [n], riposo):
            assert FM.attivita_di(n) is None
        db.rollback()


def test_senza_fonti_del_mondo_che_concedono_nulla_si_legge(client):
    with SessionLocal() as db:
        assert not FM.qualcuna(db)
        n = _png(db, "Nessuno")
        with FM.cambio(db, n) as note:
            pass
        assert note == []
        db.rollback()


def test_le_rotte_dei_cambi_restituiscono_le_consegne(client, master):
    """Blocco 3: entrare, cambiare rango, «Vive a», «Si trova a» e il tipo del possedimento rendono `note`."""
    casa = citta(client, master, "Approdo")["id"]
    with SessionLocal() as db:
        trattare, vicoli = _skill(db, "Trattare"), _skill(db, "Vicoli")
        g = _gilda(db)
        CN.imposta(db, g.voce_id, [{"oggetto_id": trattare}])
        CN.imposta(db, CN.fonte_per(db, "possedimento", casa), [{"oggetto_id": vicoli, "vale_se": "si_trova"}])
        n = _png(db, "Marta")
        db.commit()
        gid, nid = g.voce_id, n.id
    r = _ok(client.post(f"/api/organizzazioni/{gid}/membri", json={"tipo": "npc", "id": nid}, headers=master))
    assert any("Trattare" in x for x in r["note"])
    r = _ok(client.post(f"/api/organizzazioni/{gid}/membri/esce", json={"tipo": "npc", "id": nid}, headers=master))
    assert r["note"] == []
    r = _ok(client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": casa}, headers=master))
    assert any("Vicoli" in x for x in r["note"])
    r = _ok(client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": None}, headers=master))
    assert r["note"] == []


# ---------------------------------------------------------------- la rotta di ogni fonte

def test_le_concessioni_si_scrivono_per_tipo_e_id(client, master):
    pos = citta(client, master, "Porto Grigio")["id"]
    with SessionLocal() as db:
        g = _gilda(db, "Casato Grigio")
        aid = _skill(db, "Navigare")
        db.commit()
        gid = g.voce_id
    out = _ok(client.get(f"{F}/regno/{gid}/concessioni", headers=master))
    assert out["fonte"]["nome"] == "Casato Grigio" and out["stati"] == [] and out["vincolata_proposta"] is False
    assert out["concessioni"] == [] and out["concedibili"]["abilita"]
    out = _ok(client.put(f"{F}/regno/{gid}/concessioni", json={"concessioni": [{"oggetto_id": aid}]}, headers=master))
    assert [c["oggetto"] for c in out["concessioni"]] == ["Navigare"]
    out = _ok(client.get(f"{F}/possedimento/{pos}/concessioni", headers=master))
    assert [s["vale_se"] for s in out["stati"]] == ["vive", "si_trova"]
    out = _ok(client.put(f"{F}/possedimento/{pos}/concessioni",
                         json={"concessioni": [{"oggetto_id": aid, "vale_se": "si_trova"}]}, headers=master))
    assert out["concessioni"][0]["vale_se"] == "si_trova" and "a chi ci si trova" in out["concessioni"][0]["testo"]
    # un id che non è di quel tipo, un tipo senza la rotta: 404; un valore sbagliato: 422
    assert client.get(f"{F}/contesto/{gid}/concessioni", headers=master).status_code == 404
    assert client.get(f"{F}/titolo/{gid}/concessioni", headers=master).status_code == 404
    assert client.get(f"{F}/possedimento/999999/concessioni", headers=master).status_code == 404
    assert client.put(f"{F}/regno/{gid}/concessioni", json={"concessioni": [{"oggetto_id": aid, "vale_se": "vive"}]},
                      headers=master).status_code == 422
    assert {t["tipo"] for t in _ok(client.get(f"{F}/tipi", headers=master))["tipi"]} == set(FM.TIPI)


def test_le_rotte_delle_fonti_sono_del_master(client, p1):
    assert client.get(f"{F}/tipi", headers=p1).status_code == 403


# ---------------------------------------------------------------- P-7: il ramo proposto

def test_proponi_un_ramo_abbozzo_richiesta_e_accettazione(client, master):
    pos = citta(client, master, "Frostland")["id"]
    with SessionLocal() as db:
        forgia = AB.per_nome(db, "skill", "Forgia").voce_id
        n = _png(db, "Fabbro del gelo")
        PA.dai(db, n, forgia, grado=6)  # un ramo si dà a chi ha la skill madre (D62)
        archivio.colloca(db, n, pos)
        db.commit()
        nid = n.id
    # l'abbozzo: niente si scrive
    b = _ok(client.post(f"{F}/rami/bozza", json={"fonte": {"tipo": "possedimento", "id": pos}, "deriva_da_id": forgia},
                        headers=master))
    assert b["nome"] == "Forgia: Frostland" and b["concessione"] == {"vincolata": False, "grado": None,
                                                                    "vale_se": "vive", "limite_consegne": None}
    b["nome"], b["descrizione"] = "Forgia: Tempra nel gelo", "Il metallo battuto nel gelo non si spezza."
    # prova: si controlla, poi si annulla
    p = _ok(client.post(f"{F}/rami", json={"rami": [b], "prova": True}, headers=master))
    assert p["prova"] and p["richieste"][0]["ticket_id"] is None and "Tempra nel gelo" in p["richieste"][0]["titolo"]
    with SessionLocal() as db:
        assert db.scalar(select(Ticket.id).where(Ticket.decisione_tipo == "ramo")) is None
    # tutto o niente: il secondo ramo deriva da qualcosa che non è una skill
    cattivo = {**b, "nome": "Altro", "deriva_da_id": 999999}
    r = client.post(f"{F}/rami", json={"rami": [b, cattivo]}, headers=master)
    assert r.status_code == 422 and "Ramo 2 di 2" in r.json()["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(Ticket.id).where(Ticket.decisione_tipo == "ramo")) is None
    # due rami con lo stesso nome
    assert client.post(f"{F}/rami", json={"rami": [b, b]}, headers=master).status_code == 422
    tid = _ok(client.post(f"{F}/rami", json={"rami": [b], "autore": "modello"}, headers=master))["richieste"][0]["ticket_id"]
    with SessionLocal() as db:
        assert AB.per_nome(db, "skill", "Forgia: Tempra nel gelo") is None  # prima della decisione non c'è
        tk = db.get(Ticket, tid)
        assert tk.autore_tipo == "modello" and tk.status == "aperta"
    t = _ok(client.post(f"/api/tickets/{tid}/decisione", json={"esito": "accettata"}, headers=master))
    ris = t["esito"]["risultato"]
    with SessionLocal() as db:
        ramo = AB.per_id(db, ris["abilita_id"])
        assert ramo.deriva_da_id == forgia and ramo.voce.nome == "Forgia: Tempra nel gelo"
        c = db.get(Concessione, ris["concessione_id"])
        assert (c.possedimento_id, c.oggetto_id, c.vincolata, c.vale_se) == (pos, ramo.voce_id, False, "vive")
        assert PA.conosce(db, db.get(Npc, nid), ramo.voce_id) is not None  # chi ci vive lo riceve
    # il nome è preso ora: la stessa proposta è rifiutata
    assert client.post(f"{F}/rami", json={"rami": [b]}, headers=master).status_code == 422


def test_il_vocabolario_del_contratto(client, master):
    citta(client, master, "Lume")
    v = _ok(client.get(f"{F}/rami/vocabolario", headers=master))
    assert any(s["nome"] == "Forgia" for s in v["skill"])
    assert {t["tipo"] for t in v["tipi_fonte"]} == set(FM.TIPI)
    luogo = next(t for t in v["tipi_fonte"] if t["tipo"] == "possedimento")
    assert [s["vale_se"] for s in luogo["stati"]] == ["vive", "si_trova"]
    assert any(f["tipo"] == "possedimento" and f["nome"] == "Lume" for f in v["fonti"])
    assert any(f["tipo"] == "contesto" and f["nome"] == "Viaggio" for f in v["fonti"])


def test_in_blocco_mostra_cio_che_il_contesto_da(client, master):
    pos = citta(client, master, "Rocca Alta")["id"]
    with SessionLocal() as db:
        aid = _skill(db, "Sentiero di Rocca")
        CN.imposta(db, CN.fonte_per(db, "possedimento", pos), [{"oggetto_id": aid}])
        db.commit()
    out = _ok(client.post("/api/png/in-blocco", json={"png": [{"rif": "a", "ruolo": "cittadino", "regno": "valeria", "insediamento": "villaggio",
                                                               "possedimento_id": pos}],
                                                     "prova": True}, headers=master))
    assert [d["oggetto"] for d in out["png"][0]["dal_contesto"]] == ["Sentiero di Rocca"]


def test_revisione_0127_senza_import_dell_app():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0127_fonti_del_mondo.py").read_text(
        encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo and "text(" not in testo
    assert RA.TIPO == "ramo"
