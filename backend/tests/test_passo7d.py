"""Passo 7d della migrazione a entità: le richieste sulle abilità e la potenza dei miracoli
(docs/migrazione/DECISIONI.md D2, D13, D16, D27, D32, D41, D59; docs/migrazione/archivio/PASSO7D.md).

- i quattro tipi di decisione (`evoluzione`, `variante`, `specializzazione`, `miracolo`): chi può proporre, il
  contenuto con soli id, l'esecutore nella transazione della decisione con la richiesta da cui tutto nasce, i tre esiti;
- D2: l'evoluzione si propone alla chiusura di un ciclo, un ramo per ciclo; la specializzazione la definisce il Master;
- il vecchio «Definisci evoluzione» non esiste più;
- la potenza dei miracoli: `pct% × (a + b × Fede)`, la Fede dal flag, nessun requisito, nessun blocco, niente
  moltiplicatore del favore; il tipo di danno dal dominio del dio; il modello della Forgia convertito (D27);
- il seed di «Cura» nasce solo quando il suo dio è deciso."""
import random

import pytest
from conftest import ABILITA_PARTENZA
from sqlalchemy import select

from app import abilita as AB
from app import decisioni, mech as MECH, mech_templates, rules, status
from app import engine as E
from app import pg_abilita as PA
from app import richieste_abilita as RA
from app import tipi_danno as TD
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, ForgeEntry, Particolarita, PgAbilita, Ticket, User
from test_api import kelvin_id
from test_engine import ab, base_state, use
from test_forge import preview, save
from test_passo7a import cat, crea, dio, sid
from test_passo7a import sfera as sfera_id
from test_passo7b import concessa_nuova  # noqa: E402
from test_passo7b import BONUS, DARDO, INSEGUE, conosciute, dai, imposta, nodo, nuova, scheda

R = "/api/richieste-abilita"
CURA = {"v": 1, "tipo": "miracolo", "tiro_colpire": False,
        "effetti": [{"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "potenza", "pct": 100}}]}


def chiedi(client, h, tipo, atteso=201, **corpo) -> dict:
    r = client.post(f"{R}/{tipo}", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def decidi(client, h, tid, esito, atteso=200, **corpo) -> dict:
    r = client.post(f"/api/tickets/{tid}/decisione", json={"esito": esito, **corpo}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def contesto(client, h, tid) -> dict:
    r = client.get(f"{R}/{tid}/contesto", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def spada(client, master, kid, grado=10) -> tuple[int, int]:
    """«Spada» nel catalogo e data a Kelvin: (id della definizione, id dell'istanza)."""
    aid = nuova(client, master, "skill", "Spada")
    return aid, dai(client, master, aid, pid=kid, grado=grado)["id"]


def aperte(tipo: str) -> list[Ticket]:
    with SessionLocal() as db:
        return list(db.scalars(select(Ticket).where(Ticket.decisione_tipo == tipo, Ticket.status.in_(decisioni.APERTE))))


def fede(client, master, kid, valore):
    c = scheda(client, master, kid)
    r = client.patch(f"/api/characters/{kid}", headers=master,
                     json={"stats": c["stats"] + [{"code": "FED", "name": "Fede", "kind": "avanzata", "iniziale": valore}]})
    assert r.status_code == 200, r.text


# ---------------------------------------------------------------- i quattro tipi sono attivi, il vecchio flusso no

def test_four_types_are_registered_and_the_old_flow_is_gone(client, master):
    assert set(RA.TIPI) <= set(decisioni.attivi())
    kid = kelvin_id(client, master)
    assert client.post(f"/api/characters/{kid}/evoluzione", json={"field": "skills", "name": "Spada"}, headers=master).status_code in (404, 405)
    assert client.post("/api/tickets/1/evoluzione", json={}, headers=master).status_code in (404, 405)


# ---------------------------------------------------------------- evoluzione (D2)

def test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch(client, master, p1, p2):
    kid = kelvin_id(client, master)
    aid, iid = spada(client, master, kid, grado=4)
    assert nodo({"abilita": conosciute(client, master, pid=kid)}, iid)["puo_evolvere"] is False
    # non al grado X: né il giocatore né il Master la propongono
    r = chiedi(client, p1, "evoluzione", 422, istanza_id=iid, nuova={"nome": "Spada: Iaido"})
    assert "chiusura di un ciclo" in r["detail"] and "grado 4" in r["detail"]
    imposta(client, master, iid, grado=10)
    assert nodo({"abilita": conosciute(client, master, pid=kid)}, iid)["puo_evolvere"] is True
    # un altro giocatore non propone per un PG non suo, e non sa nemmeno che esiste
    assert chiedi(client, p2, "evoluzione", 404, istanza_id=iid, nuova={"nome": "Spada: Iaido"})["detail"] == "Personaggio non trovato."
    # né ramo né skill nuova, oppure tutti e due: il contenuto non è valido
    assert client.post(f"{R}/evoluzione", json={"istanza_id": iid}, headers=p1).status_code == 422
    t = chiedi(client, p1, "evoluzione", istanza_id=iid, nuova={"nome": "Spada: Iaido", "descrizione": "Estrazione fulminea"},
               motivazione="L'ho sempre usata estraendo")
    assert (t["kind"], t["decisione_tipo"], t["autore_tipo"], t["char_id"]) == ("decisione", "evoluzione", "giocatore", kid)
    assert t["contenuto"] == {"istanza_id": iid, "abilita_id": None,
                              "nuova": {"nome": "Spada: Iaido", "descrizione": "Estrazione fulminea", "categoria_id": None,
                                        "mech": None, "x_ciclo": None}}
    assert "Spada: Iaido" in t["title"] and "L'ho sempre usata estraendo" in t["body"]
    # finché non è accettata non esiste nulla: né la definizione né il ramo
    with SessionLocal() as db:
        assert AB.per_nome(db, "skill", "Spada: Iaido") is None
    assert len(conosciute(client, master, pid=kid)) == 1
    # una sola proposta in attesa per quella skill
    assert "già una proposta" in chiedi(client, p1, "evoluzione", 422, istanza_id=iid, nuova={"nome": "Spada: Scherma"})["detail"]
    # il contesto dice tutto con i nomi; il giocatore non decide
    ctx = contesto(client, master, t["id"])
    assert ctx["avviso"] == "" and ["Personaggio", "Kelvin"] in ctx["righe"] and any("Spada: Iaido" in v for _k, v in ctx["righe"])
    assert client.post(f"/api/tickets/{t['id']}/decisione", json={"esito": "accettata"}, headers=p1).status_code == 403
    fatta = decidi(client, master, t["id"], "accettata")
    ris = fatta["esito"]["risultato"]
    assert fatta["status"] == "risolta" and ris["definizione_creata"] is True and ris["parent_id"] == iid and ris["pg_id"] == kid
    with SessionLocal() as db:
        ramo = db.get(Abilita, ris["abilita_id"])
        assert ramo.deriva_da_id == aid and ramo.voce.nome == "Spada: Iaido" and ramo.voce.creata_da == db.scalar(
            select(User.id).where(User.username == "giocatore1"))
        figlia = db.get(PgAbilita, ris["istanza_id"])
        assert (figlia.parent_id, figlia.pg_id, figlia.abilita_id, figlia.grado) == (iid, kid, ramo.voce_id, 1)
    # un ramo per ciclo: con il ramo aperto, quel ciclo non ne dà un altro
    assert nodo({"abilita": conosciute(client, master, pid=kid)}, iid)["puo_evolvere"] is False
    r = chiedi(client, p1, "evoluzione", 422, istanza_id=iid, nuova={"nome": "Spada: Scherma"})
    assert "torna ai fondamentali" in r["detail"]


def test_second_branch_needs_the_mother_cycle_again(client, master, p1):
    kid = kelvin_id(client, master)
    aid, iid = spada(client, master, kid)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=aid)
    # il ramo del catalogo si indica per id; uno che non deriva da questa skill è rifiutato
    altra = nuova(client, master, "skill", "Arco")
    assert "non è un ramo" in chiedi(client, p1, "evoluzione", 422, istanza_id=iid, abilita_id=altra)["detail"]
    t1 = chiedi(client, p1, "evoluzione", istanza_id=iid, abilita_id=scherma)
    assert decidi(client, master, t1["id"], "accettata")["esito"]["risultato"]["definizione_creata"] is False
    # il Master chiude il ciclo con la specializzazione: la madre resta al grado X con un ciclo chiuso e un ramo (D62)
    spec = aperte("specializzazione")
    assert len(spec) == 1
    decidi(client, master, spec[0].id, "accettata_modificata", contenuto={"istanza_id": iid, **concessa_nuova(iid, BONUS)})
    madre = nodo({"abilita": conosciute(client, master, pid=kid)}, iid)
    assert (madre["grado"], madre["cicli_chiusi"], madre["puo_evolvere"], madre["ciclo_chiuso"]) == (10, 1, False, True)
    assert "torna ai fondamentali" in chiedi(client, p1, "evoluzione", 422, istanza_id=iid, nuova={"nome": "Spada: Iaido"})["detail"]
    assert imposta(client, master, iid, pct=10).get("richiesta_id") is None and aperte("specializzazione") == []  # ciclo già chiuso
    # D62: per un altro ramo il giocatore torna ai fondamentali, da sé: nasce una nuova istanza, e quella chiude il suo ciclo
    r = client.post(f"/api/characters/{kid}/abilita/{iid}/riapprendi", headers=p1)
    assert r.status_code == 201, r.text
    madre_di_prima, iid = iid, r.json()["istanza_id"]
    nuova_ist = nodo({"abilita": r.json()["character"]["abilita"]}, iid)
    assert (nuova_ist["grado"], nuova_ist["parent_id"], nuova_ist["istanza_n"], nuova_ist["puo_evolvere"]) == (1, None, 2, False)
    imposta(client, master, iid, grado=10)
    # D100: arrivata a X la nuova istanza si fonde con il nodo: è un suo percorso, ed è lei ad avere un ramo da aprire
    madre = nodo({"abilita": conosciute(client, master, pid=kid)}, madre_di_prima)
    assert (madre["puo_evolvere"], madre["evolve_id"], madre["grado_nodo"]) == (True, iid, 20)
    t2 = chiedi(client, p1, "evoluzione", istanza_id=iid, nuova={"nome": "Spada: Iaido"})
    # il Master la accetta modificata: cambia il nome e scrive la meccanica (con i nomi: diventano riferimenti)
    mech = M(EFF("danno", F("arma", tipo="fisico")), EFF("status_applica", F("fissa", min=5), status="Veleno", turni=2), tipo="skill", mp=10)
    fatta = decidi(client, master, t2["id"], "accettata_modificata",
                   contenuto={"istanza_id": iid, "nuova": {"nome": "Spada: Battojutsu", "descrizione": "x", "mech": mech}})
    salvata = fatta["esito"]["contenuto"]["nuova"]["mech"]
    assert salvata["effetti"][1]["azione"]["applicazione"]["status_id"] == sid("Veleno")  # nel contenuto finale: l'id, non il nome
    # ogni istanza ha il suo ramo: quello nuovo nasce sotto l'istanza che ha chiuso il ciclo
    # i due rami stanno sotto il nodo, e ognuno ricorda il percorso da cui è nato (D100)
    rami = {a["nome"]: (a["parent_id"], a["nato_da_id"]) for a in conosciute(client, master, pid=kid) if a["parent_id"] is not None}
    assert rami == {"Spada: Battojutsu": (madre_di_prima, iid), "Spada: Scherma": (madre_di_prima, madre_di_prima)}


def test_evolution_is_only_for_skills_and_rejection_changes_nothing(client, master, p1):
    kid = kelvin_id(client, master)
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", mech=DARDO, sfere=[next(s["id"] for s in c["sfere"] if s["codice"] == "Vis")])
    did = dai(client, master, dardo, pid=kid, grado=10)["id"]
    assert "Solo le skill" in chiedi(client, p1, "evoluzione", 422, istanza_id=did, nuova={"nome": "Dardo: Doppio"})["detail"]
    _aid, iid = spada(client, master, kid)
    t = chiedi(client, p1, "evoluzione", istanza_id=iid, nuova={"nome": "Spada: Iaido"})
    assert client.post(f"/api/tickets/{t['id']}/decisione", json={"esito": "rifiutata", "motivazione": "Non ancora"}, headers=master).status_code == 200
    with SessionLocal() as db:
        assert AB.per_nome(db, "skill", "Spada: Iaido") is None
        assert db.get(Ticket, t["id"]).status == "respinta"
    assert len([a for a in conosciute(client, master, pid=kid) if a["parent_id"] == iid]) == 0
    # rifiutata, se ne può proporre un'altra per lo stesso ciclo
    chiedi(client, p1, "evoluzione", istanza_id=iid, nuova={"nome": "Spada: Scherma"})


# ---------------------------------------------------------------- variante (D1, D32)

def test_variant_spell_by_player_miracle_only_master_skill_none(client, master, p1):
    kid = kelvin_id(client, master)
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", mech=DARDO, sfere=[next(s["id"] for s in c["sfere"] if s["codice"] == "Vis")])
    did = dai(client, master, dardo, pid=kid, grado=3)["id"]
    # una variante che riscrive la base è rifiutata già alla proposta
    assert "non la riscrive" in chiedi(client, p1, "variante", 422, istanza_id=did, mech={**INSEGUE, "costi": []})["detail"]
    t = chiedi(client, p1, "variante", istanza_id=did, mech=INSEGUE, motivazione="Lo lancio sempre dietro gli angoli")
    # nel contenuto lo status è il suo id (voce:…), non il nome scritto dal giocatore
    assert t["contenuto"]["mech"]["effetti"][0]["azione"]["applicazione"]["status_id"] == sid("Veleno")
    assert t["autore_tipo"] == "giocatore" and "Applica Veleno" in t["body"]
    ctx = contesto(client, p1, t["id"])  # chi l'ha scritta la rilegge con i nomi
    # D356: lo status resta per id anche per l'editor; il nome è nel riepilogo
    assert ctx["mech_nomi"]["effetti"][0]["azione"]["applicazione"]["status_id"] == sid("Veleno") and "Saetta Arcana" in ctx["righe"][1][1]
    assert nodo({"abilita": conosciute(client, master, pid=kid)}, did)["varianti"] == []
    fatta = decidi(client, master, t["id"], "accettata")
    with SessionLocal() as db:
        part = db.get(Particolarita, fatta["esito"]["risultato"]["particolarita_id"])
        master_id = db.scalar(select(User.id).where(User.role == "master"))
        # nasce dalla richiesta, la concede chi ha deciso, registra il grado e il ciclo in corso
        assert (part.tipo, part.ticket_id, part.concessa_da, part.grado_nascita, part.ciclo) == ("variante", t["id"], master_id, 3, 1)
        assert part.abilita_id == fatta["esito"]["risultato"]["abilita_id"]  # D113: la variante concede un'abilità
    sue = conosciute(client, master, pid=kid)
    v = nodo({"abilita": sue}, did)["varianti"][0]
    assert "Applica Veleno" in v["mech_testo"] and "Applica Veleno" not in nodo({"abilita": sue}, did)["mech_testo"]
    assert any(a["abilita_id"] == part.abilita_id and a["tipo"] == "passiva" for a in sue)

    # miracolo: il giocatore non propone una variante, il Master sì
    luce = nuova(client, master, "miracolo", "Luce Sacra", dio_id=dio(c, "Solaria"), mech=CURA, potenza_a=50, potenza_b=0.1)
    lid = dai(client, master, luce, pid=kid)["id"]
    assert "solo il Master" in chiedi(client, p1, "variante", 422, istanza_id=lid, mech=INSEGUE)["detail"]
    tm = chiedi(client, master, "variante", istanza_id=lid, mech=INSEGUE, contesto_dio="Solaria premia chi difende")
    assert tm["autore_tipo"] == "master"
    decidi(client, master, tm["id"], "accettata")
    v = nodo({"abilita": conosciute(client, master, pid=kid)}, lid)["varianti"][0]
    assert v["contesto_dio"] == "Solaria premia chi difende" and v["ticket_id"] == tm["id"]

    # skill: nessuna variante, per nessuno
    _aid, sp = spada(client, master, kid)
    for h in (p1, master):
        assert "Una skill non ha varianti" in chiedi(client, h, "variante", 422, istanza_id=sp, mech=INSEGUE)["detail"]
    o = client.get(f"{R}/opzioni/{sp}", headers=p1).json()
    assert o["variante"]["puo"] is False and o["evoluzione"]["puo"] is True
    assert o["specializzazione"]["puo"] is True  # D448: al X il giocatore propone a parole la sua specializzazione


# ---------------------------------------------------------------- specializzazione (D2, D32)

def test_specialization_opens_itself_at_grade_x_and_the_master_defines_it(client, master, p1):
    kid = kelvin_id(client, master)
    _aid, iid = spada(client, master, kid, grado=9)
    assert aperte("specializzazione") == []
    # il giocatore non la propone, e prima del grado X non la apre nessuno
    assert "grado 9" in chiedi(client, master, "specializzazione", 422, istanza_id=iid)["detail"]
    r = imposta(client, master, iid, grado=10)
    tid = r["richiesta_id"]
    t = client.get(f"/api/tickets/{tid}", headers=p1)  # il proprietario del PG la vede e può scrivere nei messaggi
    assert t.status_code == 200 and t.json()["to_me"] is True
    t = t.json()
    assert (t["decisione_tipo"], t["autore_tipo"], t["contenuto"]) == ("specializzazione", "sistema", {"istanza_id": iid, "abilita_id": None, "nuova": None, "contesto_dio": None, "proposta": None})
    assert imposta(client, master, iid, pct=50).get("richiesta_id") is None  # una sola in attesa per ciclo
    assert len(aperte("specializzazione")) == 1
    assert "a parole" in chiedi(client, p1, "specializzazione", 422, istanza_id=iid)["detail"]
    # D448: il giocatore la propone a parole, dentro la richiesta nata da sola al X (nessuna richiesta nuova)
    t2 = chiedi(client, p1, "specializzazione", istanza_id=iid, proposta="Un affondo che ignora lo scudo")
    assert t2["id"] == tid and len(aperte("specializzazione")) == 1
    with SessionLocal() as db:
        assert db.get(Ticket, tid).contenuto["proposta"] == "Un affondo che ignora lo scudo"
    assert client.post(f"/api/tickets/{tid}/messages", json={"text": "La vorrei sulla precisione"}, headers=p1).status_code == 200
    # senza contenuto non si accetta così com'è: resta aperta e nulla cambia
    assert "con modifiche" in decidi(client, master, tid, "accettata", 422)["detail"]
    # una specializzazione concede un'abilità passiva o attiva del catalogo (D112)
    r = decidi(client, master, tid, "accettata_modificata", 422, contenuto={"istanza_id": iid, "abilita_id": _aid})
    assert "passiva o un'abilità attiva" in r["detail"]
    with SessionLocal() as db:
        assert db.get(Ticket, tid).status == "aperta" and db.get(PgAbilita, iid).grado == 10
    fatta = decidi(client, master, tid, "accettata_modificata", contenuto={"istanza_id": iid, **concessa_nuova(iid, BONUS)})
    assert fatta["esito"]["risultato"]["ciclo"] == 1
    a = nodo({"abilita": conosciute(client, master, pid=kid)}, iid)
    assert (a["grado"], a["pct"], a["cicli_chiusi"]) == (10, 50, 1)  # D62: resta al grado X, non torna al grado I
    assert a["specializzazioni"][0]["ticket_id"] == tid and a["specializzazioni"][0]["grado_nascita"] == 10
    # una decisione chiusa non si ripete
    assert decidi(client, master, tid, "accettata_modificata", 409, contenuto={"istanza_id": iid})["detail"]


def test_ability_given_at_grade_x_asks_for_its_specialization(client, master):
    kid = kelvin_id(client, master)
    aid = nuova(client, master, "skill", "Spada")
    r = dai(client, master, aid, pid=kid, grado=10)
    assert r["richiesta_id"] == aperte("specializzazione")[0].id
    with SessionLocal() as db:  # l'aggancio che il passo 7c chiama quando l'uso fa salire il grado: idempotente
        assert RA.alla_chiusura(db, db.get(PgAbilita, r["id"])) is None


# ---------------------------------------------------------------- miracolo (D16)

def bozza_miracolo(c, kid, **extra) -> dict:
    return {"nome": "Luce che Risana", "descrizione": "Chiude le ferite di un alleato", "dio_id": dio(c, "Solaria"),
            "potenza_a": 50, "potenza_b": 0.1, "mech": CURA, "pg_id": kid, **extra}


def test_miracle_request_exists_only_when_accepted_even_modified(client, master, p1, p2):
    kid = kelvin_id(client, master)
    c = cat(client, master)
    # Kelvin non è un chierico, non ha Fede né favore: nessun blocco (D16)
    assert "chieric" not in (scheda(client, master, kid)["classe"] or "").lower()
    assert chiedi(client, p2, "miracolo", 404, **bozza_miracolo(c, kid))["detail"] == "Personaggio non trovato."
    assert "quale dei tuoi personaggi" in chiedi(client, p1, "miracolo", 422, **bozza_miracolo(c, None))["detail"]
    # la meccanica usa la potenza: i due numeri sono obbligatori, senza valori predefiniti
    assert "indica i due numeri" in chiedi(client, p1, "miracolo", 422, **bozza_miracolo(c, kid, potenza_b=None))["detail"]
    t = chiedi(client, p1, "miracolo", **bozza_miracolo(c, kid), motivazione="Ho vegliato tre notti nel suo tempio")
    assert (t["decisione_tipo"], t["autore_tipo"], t["char_id"]) == ("miracolo", "giocatore", kid)
    assert t["contenuto"]["dio_id"] == dio(c, "Solaria") and t["contenuto"]["pg_id"] == kid
    assert "Ho vegliato tre notti" in t["body"] and "Solaria" in t["body"]
    with SessionLocal() as db:
        assert AB.per_nome(db, "miracolo", "Luce che Risana") is None
    assert [a for a in conosciute(client, master, pid=kid) if a["tipo"] == "miracolo"] == []
    ctx = contesto(client, master, t["id"])
    assert ["Potenza", "50 + 0,1 × Fede, × (1 + 1 × (grado − 1))"] in ctx["righe"] and ["Dio", "Solaria"] in ctx["righe"]
    # il Master lo accetta modificato: è il dio a confezionarlo. Cambia dio e potenza
    finale = {**t["contenuto"], "dio_id": dio(c, "Luxor"), "potenza_a": 30, "potenza_b": 0.2, "nome": "Luce Severa"}
    fatta = decidi(client, master, t["id"], "accettata_modificata", contenuto=finale, motivazione="Luxor, non Solaria")
    ris = fatta["esito"]["risultato"]
    assert fatta["esito"]["contenuto"]["dio_id"] == dio(c, "Luxor") and fatta["answer"] == "Luxor, non Solaria"
    with SessionLocal() as db:
        a = db.get(Abilita, ris["abilita_id"])
        assert (a.sottotipo, a.voce.nome, a.dio_id, a.potenza_a, a.potenza_b) == ("miracolo", "Luce Severa", dio(c, "Luxor"), 30, 0.2)
        r = db.get(PgAbilita, ris["istanza_id"])
        assert (r.pg_id, r.abilita_id, r.grado, r.pct) == (kid, a.voce_id, 1, 1)
        assert AB.per_nome(db, "miracolo", "Luce che Risana") is None  # la proposta com'era non è mai esistita
    # un miracolo con lo stesso nome non si può più proporre
    assert "c'è già un miracolo" in chiedi(client, p1, "miracolo", 422, **bozza_miracolo(c, kid, nome="Luce Severa"))["detail"]


def test_player_forge_wizard_sends_a_miracle_request(client, master, p1):
    kid = kelvin_id(client, master)
    draft = {"god": "solaria", "name": "Mano di Solaria", "nature": "guarigione", "effect": "Una luce calda chiude le ferite",
             "level": 1, "potenzaA": 50, "potenzaB": 0.1, "cost": None, "cd": None, "vows": [], "customVows": "Solo di giorno",
             "against": "cessa", "mech": CURA, "charId": str(kid)}
    pv = client.post("/api/tickets/incanti/preview", json={"kind": "miracles", "draft": draft}, headers=p1).json()
    assert pv["first_bad"] == -1 and pv["steps"][3] == "" and pv["computed"]["issues"] == []
    assert pv["computed"]["power"]["anteprima"] == [{"fede": 0, "valore": 50.0}, {"fede": 100, "valore": 60.0},
                                                    {"fede": 500, "valore": 100.0}, {"fede": 1000, "valore": 150.0}]
    r = client.post("/api/tickets/incanti", json={"kind": "miracles", "draft": draft, "note": "L'ho pregata all'alba"}, headers=p1)
    assert r.status_code == 201, r.text
    t = r.json()
    assert (t["kind"], t["decisione_tipo"]) == ("decisione", "miracolo")  # una richiesta di decisione, non una definizione
    c = cat(client, master)
    assert t["contenuto"]["dio_id"] == dio(c, "Solaria") and t["contenuto"]["pg_id"] == kid
    assert t["contenuto"]["forgia"]["voti"] == ["Solo di giorno"] and "god" not in t["contenuto"]
    assert not any(a["nome"] == "Mano di Solaria" for a in c["abilita"])
    with SessionLocal() as db:
        assert db.scalar(select(ForgeEntry).where(ForgeEntry.name == "Mano di Solaria")) is None
    fatta = decidi(client, master, t["id"], "accettata")
    ris = fatta["esito"]["risultato"]
    with SessionLocal() as db:
        voce = db.get(ForgeEntry, ris["voce_forgia_id"])  # ciò che il wizard ha raccolto resta nella libreria della Forgia
        assert voce.kind == "miracles" and voce.data["vows"] == ["Solo di giorno"] and voce.abilita_id == ris["abilita_id"]
        assert voce.assigned_to == kid
        # nessuna copia di ciò che è della definizione: né il nome del dio o del dominio, né la meccanica, né la potenza
        assert not {"god", "domain", "mech", "effect", "potenza_a", "potenza_b", "abilita_id", "dio_id"} & set(voce.data)
        assert voce.summary == "" and [set(a) for a in voce.data["assignments"]] == [{"char_id", "at", "session"}]
    mostrata = next(e for e in client.get("/api/forge/library?kind=miracles", headers=master).json() if e["id"] == ris["voce_forgia_id"])
    assert (mostrata["data"]["god"], mostrata["data"]["domain"], mostrata["data"]["potenza_a"]) == ("Solaria", "Sole", 50.0)
    assert mostrata["summary"].startswith("Solaria · Guarigione · Lv 1") and mostrata["data"]["assignments"][0]["name"] == "Kelvin"
    assert mostrata["abilita_id"] == ris["abilita_id"]
    mio = next(a for a in scheda(client, p1, kid)["abilita"] if a["nome"] == "Mano di Solaria")
    assert mio["potenza"] == {"a": 50.0, "b": 0.1, "c": 1.0, "fede": 0, "grado": 1, "valore": 50.0}


# ---------------------------------------------------------------- potenza dei miracoli (D16, D27; SCHEMA §9)

def test_power_formula():
    """Valori definiti qui, non quelli del seed (D16)."""
    assert rules.potenza_miracolo(50, 0.1, None) == 50      # Fede assente → a
    assert rules.potenza_miracolo(50, 0.1, 0) == 50         # Fede 0 → a
    assert rules.potenza_miracolo(50, 0.1, 1000) == 150     # nessun tetto
    assert rules.potenza_miracolo(0, 2, 30) == 60           # «speciale»: a basso, b alto — una conseguenza dei valori
    assert rules.char_fede([{"code": "DEV", "name": "Devozione", "flags": ["fede"], "iniziale": 70}]) == 70  # dal flag
    assert rules.char_fede([{"code": "FED", "name": "Fede", "flags": [], "iniziale": 70}]) == 0              # mai dal nome


def miracolo(a=50, b=0.1, fede=0, **effetti):
    m, errs = MECH.parse(effetti.get("mech") or CURA)
    assert not errs, errs
    return {"nome": "Cura", "grado": 1, "efficacia": 1, "mech": MECH.dump(m), "potenza": {"a": a, "b": b, "fede": fede}}


def test_engine_uses_power_and_nothing_else():
    s = base_state([miracolo(fede=1000)])
    s["combattenti"]["p2"]["hp"] = 100
    r = use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 250                      # 50 + 0,1 × 1000 = 150
    assert any("potenza 150 (50 + 0,1 × Fede 1.000)" in p for p in r["passi"]), r["passi"]
    # moltMag di chi invoca (2 su Eric) non entra: nessun moltiplicatore generico (D27)
    s = base_state([miracolo(fede=0)])
    s["combattenti"]["p2"]["hp"] = 100
    use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 150                      # senza Fede la potenza è a: nessun requisito, nessun blocco
    # più effetti: ognuno la sua percentuale; un valore fisso non dipende dalla Fede
    doppio = {"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "nemico"}, "azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 100, "tipo": "puro"}},
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "potenza", "pct": 50}},
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "scudo", "turni": 2}, "formula": {"base": "fissa", "min": 40}}]}
    s = base_state([miracolo(a=100, b=1, fede=100, mech=doppio)])
    s["combattenti"]["p2"]["hp"] = 100
    E.act(s, {"attore": "p1", "abilita": "Cura", "bersagli": ["n1", "p2"]}, random.Random(3))  # ogni effetto sceglie dal suo lato
    assert s["combattenti"]["n1"]["hp"] == 800                      # 100 + 1 × 100 = 200, al 100%
    p2 = s["combattenti"]["p2"]
    assert p2["hp"] == 200                                          # la cura al 50% della potenza: 100
    assert [x["valore"] for x in p2["status"] if "scudo" in (x.get("mod") or {})] == [40]   # il fisso resta 40
    # un miracolo che non ha i due numeri nel catalogo vale 0 e il registro lo dice: nessun valore inventato
    senza = miracolo()
    senza.pop("potenza")
    s = base_state([senza])
    s["combattenti"]["p2"]["hp"] = 100
    r = use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 100 and any("non ha la potenza definita" in e["t"] for e in r["eventi"])


def test_counts_do_not_scale_and_the_old_multiplier_is_gone():
    """SCHEMA §9: «Azione extra» data da un miracolo resta 1 qualunque sia la Fede; la chiave `divino` non conta più."""
    extra = {"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "status_applica", "status": "Azione extra", "valore": 1, "turni": 2}},
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "fissa", "min": 100}}]}
    a = miracolo(fede=200, mech=extra)
    a["divino"] = {"mult": 3.0, "fede": 200, "favore": 0, "stato": "cessa", "dio": "Solaria"}  # com'era prima: ignorato
    s = base_state([a])
    s["combattenti"]["p2"]["hp"] = 100
    r = E.act(s, {"attore": "p1", "abilita": "Cura", "bersagli": ["p2"]}, random.Random(3))
    assert [x["valore"] for x in s["combattenti"]["p2"]["status"] if x["nome"] == "Azione extra"] == [1]
    assert s["combattenti"]["p2"]["hp"] == 200 and not any("nega il miracolo" in e["t"] for e in r["eventi"])


def test_master_can_raise_or_lower_the_power_with_a_status():
    """D27: il favore non si calcola; il Master, se vuole, aumenta o diminuisce la potenza con uno status. Dal passo 8
    non è più un flag: lo status ha una riga di `modificatore` sulla potenza (`aumenta`, il valore è quello
    dell'istanza), che viaggia con la sua definizione. I numeri sono gli stessi."""
    from app import status as ST
    assert "potenza_miracoli" not in ST.MODIFICATORI
    for valore, atteso in ((50, 325), (-50, 175)):
        s = base_state([miracolo(fede=1000)])
        tab = s["catalogo_status"]
        favore = ST.risolvi(tab, "Forma")  # uno status qualsiasi del catalogo di prova, con la riga del favore
        tab["def"][str(favore)]["modificatori"] = [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}]
        s["combattenti"]["p2"]["hp"] = 100
        s["combattenti"]["p1"]["status"].append({"nome": "Favore di Solaria", "status_id": favore, "mod": {}, "valore": valore,
                                                 "stack": 1, "turni": 3})
        use(s, "Cura", bersagli=("p2",))
        assert s["combattenti"]["p2"]["hp"] == atteso  # 150 × (1 ± 50%)


def test_power_base_only_in_miracles_and_needs_both_numbers(client, master):
    c = cat(client, master)
    inc = {**CURA, "tipo": "incantesimo"}
    r = crea(client, master, 422, tipo="incantesimo", nome="Cura Arcana", mech=inc, sfere=[c["sfere"][0]["id"]])
    assert "è dei miracoli, e degli effetti che una passiva aggiunge a un miracolo in uso (D199)" in r["detail"]
    assert "non prende moltiplicatori" in crea(client, master, 422, tipo="miracolo", nome="X", dio_id=dio(c, "Solaria"), potenza_a=1, potenza_b=1, mech={
        **CURA, "effetti": [{**CURA["effetti"][0], "formula": {"base": "potenza", "molt": "moltMag"}}]})["detail"]
    r = crea(client, master, 422, tipo="miracolo", nome="Cura Leggera", dio_id=dio(c, "Solaria"), mech=CURA)
    assert "indica i due numeri" in r["detail"]
    ok = crea(client, master, tipo="miracolo", nome="Cura Leggera", dio_id=dio(c, "Solaria"), mech=CURA, potenza_a=50, potenza_b=0.1)
    d = next(a for a in ok["abilita"] if a["id"] == ok["id"])
    assert d["usa_potenza"] is True and "100% della potenza" in d["mech_testo"]
    # D199: l'abilità passiva che una specializzazione concede può usare la potenza del miracolo in uso
    kid = kelvin_id(client, master)
    iid = dai(client, master, ok["id"], pid=kid, grado=10)["id"]
    r = client.post(f"/api/abilita/istanze/{iid}/specializzazioni", headers=master, json=concessa_nuova(
        iid, {"effetti": [{**CURA["effetti"][0], "trigger": {"evento": "quando_colpisce"}}]}))
    assert r.status_code == 201, r.text


def test_miracle_damage_without_a_type_takes_the_god_domain(client, master):
    """D41 con D200: un danno di un miracolo che non indica un tipo prende il dominio del dio, scritto quando si salva;
    un tipo scelto fra quelli ammessi resta (i casi di D200 sono in test_pacchetto_c.py)."""
    c = cat(client, master)
    castigo = {"v": 1, "tipo": "miracolo", "effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 100}},
        {"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 10, "tipo": "Ignis"}},
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "potenza", "pct": 50, "tipo": "magico"}}]}
    aid = crea(client, master, tipo="miracolo", nome="Castigo", dio_id=dio(c, "Luxor"), mech=castigo, potenza_a=80, potenza_b=0.5)["id"]
    with SessionLocal() as db:
        a = db.get(Abilita, aid)
        luce = AB.definizione(db, aid)["dominio_id"]
        assert [e["formula"]["tipo"] for e in a.mech["effetti"]] == [TD.rif_voce(luce), "voce:" + str(sfera_id(c, "Ignis")), "magico"]
    d = next(x for x in cat(client, master)["abilita"] if x["id"] == aid)
    assert d["mech_nomi"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(luce) and d["tipi_danno"] == ["Luce"]  # D368: per id


def test_sheet_shows_the_power_with_the_bearer_faith(client, master, p1):
    kid = kelvin_id(client, master)
    c = cat(client, master)
    aid = crea(client, master, tipo="miracolo", nome="Cura Leggera", dio_id=dio(c, "Solaria"), mech=CURA, potenza_a=50, potenza_b=0.1)["id"]
    iid = dai(client, master, aid, pid=kid)["id"]
    base = {"a": 50.0, "b": 0.1, "c": 1.0, "grado": 1}  # al grado I il fattore del grado è 1 (D67)
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"] == {**base, "fede": 0, "valore": 50.0}
    fede(client, master, kid, 120)
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"] == {**base, "fede": 120, "valore": 62.0}
    with SessionLocal() as db:
        assert PA.potenza_di(db, db.get(PgAbilita, iid)) == {**base, "fede": 120, "valore": 62.0}
    # il Master cambia i numeri dall'editor: vale subito per chi lo conosce, senza migrazioni (D16)
    client.patch(f"/api/abilita/{aid}", json={"potenza_b": 0.5}, headers=master)
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"]["valore"] == 110.0


def test_forge_miracle_has_no_requirements_and_saves_a_and_b(client, master):
    kid = kelvin_id(client, master)
    bozza = {"god": "solaria", "name": "Prodigio", "nature": "castigo", "effect": "Un effetto di prova", "level": 3,
             "cost": 0, "cd": None, "vows": [], "customVows": "Un voto", "against": "cessa", "mech": CURA,
             "charId": str(kid), "assign": True}
    pv = preview(client, master, "miracles", bozza)
    assert "indica a e b" in pv["steps"][3]                              # la meccanica usa la potenza: servono i due numeri
    pv = preview(client, master, "miracles", {**bozza, "potenzaA": 50, "potenzaB": "0,1"})
    assert pv["first_bad"] == -1 and pv["steps"] == ["", "", "", "", "", ""]
    c = pv["computed"]
    assert c["issues"] == [] and "fede" not in c["sugg"] and "favor" not in c and c["power"]["valore"] == 50.0
    r = save(client, master, "miracles", {**bozza, "potenzaA": 50, "potenzaB": "0,1"})
    assert r.status_code == 201, r.text
    e = r.json()["entry"]
    assert e["data"]["potenza_a"] == 50 and e["data"]["potenza_b"] == 0.1 and e["data"]["forced"] is False and e["assigned_to"] == kid
    with SessionLocal() as db:
        a = db.get(Abilita, e["abilita_id"])
        assert (a.potenza_a, a.potenza_b) == (50, 0.1) and not a.mech.get("costi")  # costo 0 = nessun costo
    assert client.get(f"/api/forge/entries/{e['id']}/assign-preview", params={"char_id": 2}, headers=master).json()["issues"] == []


# ---------------------------------------------------------------- il modello della Forgia convertito (D27)

def test_template_conversion_keeps_the_effect():
    """V → a = V, b = V / 100, 100%; ogni altro valore Vi → Vi / V. Con la Fede riproduce `× (1 + Fede / 100)`."""
    fiamma = M(EFF("danno", F("fissa", min=200)),
               EFF("status_applica", F("fissa", min=40, tipo="Ignis"), status="Bruciatura", turni=3),
               EFF("cura", F("intervallo", min=80, max=120), lato="alleato"),
               EFF("status_applica", F("fissa", min=1), status="Azione extra", lato="alleato", turni=1),
               EFF("danno", F("pct_hp", pct=10, tipo="puro")))
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        extra = status.risolvi(tab, "Azione extra")
        status.modifica(db, extra, nome="Slancio")  # rinominato: il conteggio si riconosce dal flag, non dal nome
        db.flush()
        tab = status.per_scontro(db)
        db.rollback()

    def flag_di(rif):
        return status.definizione(tab, status.risolvi(tab, rif)).get("flags") or []
    assert "azioni_extra" in flag_di("Slancio") and "azioni_extra" in flag_di(f"voce:{extra}")
    rinominata = M(EFF("status_applica", F("fissa", min=2), status="Slancio", lato="alleato", turni=1),
                   EFF("danno", F("fissa", min=100)))
    assert mech_templates.per_miracolo(rinominata, flag_di)["mech"]["effetti"][0]["formula"]["base"] == "fissa"
    with SessionLocal() as db:
        tab = status.per_scontro(db)
    c = mech_templates.per_miracolo(fiamma, flag_di)
    assert (c["potenza_a"], c["potenza_b"]) == (200, 2.0)
    f = [e["formula"] for e in c["mech"]["effetti"]]
    assert [(x["base"], x.get("pct")) for x in f[:3]] == [("potenza", 100.0), ("potenza", 20.0), ("potenza", 50.0)]
    assert f[3] == {"base": "fissa", "tipo": "magico", "min": 1}       # un conteggio resta fisso
    assert f[4]["base"] == "pct_hp"                                     # non era un valore proprio: resta com'è
    assert c["mech"]["tipo"] == "miracolo" and "costi" not in c["mech"] and MECH.parse(c["mech"])[0] is not None
    for fede_ in (0, 100, 250):
        pot = rules.potenza_miracolo(c["potenza_a"], c["potenza_b"], fede_)
        for vecchio, nuovo in zip((200, 40, 100), f[:3]):
            assert pot * nuovo["pct"] / 100 == pytest.approx(vecchio * (1 + fede_ / 100))
    # ogni modello della galleria porta la sua versione per un miracolo, valida
    tutti = mech_templates.templates(flag_di)
    assert all("miracolo" in t for t in tutti)
    for t in tutti:
        if t["miracolo"]:
            assert MECH.parse(t["miracolo"]["mech"])[1] == [] and MECH.usa_potenza(t["miracolo"]["mech"])
    cura = next(t for t in tutti if t["nome"] == "Cura")["miracolo"]
    assert (cura["potenza_a"], cura["potenza_b"]) == (22.5, 0.225)


# ---------------------------------------------------------------- il seed di «Cura» (D16): il suo dio è Luxor (D61)

def test_cura_seed_is_created_the_moment_its_god_is_chosen(client, master):
    cura = next(s for s in AB.SEED_MIRACOLI if s["nome"] == "Cura")
    assert cura["dio"] == "luxor" and (cura["potenza_a"], cura["potenza_b"], cura["potenza_c"]) == (50.0, 0.1, 1.0)  # D61, D67
    # il dio è deciso: il miracolo c'è già, uno solo, e rieseguire il seed non aggiunge nulla
    assert [(a["nome"], a["dio"]) for a in cat(client, master)["abilita"] if a["tipo"] == "miracolo"
            and a["nome"] not in ABILITA_PARTENZA] == [("Cura", "Luxor")]  # D407: «Cura Minore» è del Chierico
    with SessionLocal() as db:
        assert AB.assicura_miracoli(db) == []
        altro = {**cura, "nome": "Cura dell'Alba"}
        with pytest.raises(AB.AbilitaNonValida):
            AB.assicura_miracoli(db, [{**altro, "dio": "nessuno"}])
        assert AB.assicura_miracoli(db, [{**altro, "dio": None}]) == []  # senza dio non nasce: non si inventa chi lo concede
        nati = AB.assicura_miracoli(db, [{**altro, "dio": "solaria"}])  # basta la chiave del dio
        assert [(a.voce.nome, a.potenza_a, a.potenza_b, a.potenza_c) for a in nati] == [("Cura dell'Alba", 50.0, 0.1, 1.0)]
        assert AB.assicura_miracoli(db, [{**altro, "dio": "solaria"}]) == []  # idempotente
        db.commit()
    d = next(a for a in cat(client, master)["abilita"] if a["nome"] == "Cura")
    assert d["dio"] == "Luxor" and d["usa_potenza"] and d["tipi_danno"] == ["Luce"]
    assert AB.potenza(d, 1000)["valore"] == 150 and AB.potenza(d, 1000, grado=10)["valore"] == 1500  # D67


# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")
