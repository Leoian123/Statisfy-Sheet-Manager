"""Le risposte D84 e D86 applicate al codice (docs/migrazione/archivio/D84_D86.md):
- D84: usando un nodo valgono le sue passive e quelle di tutti i suoi antenati, lungo l'intera catena, con ogni
  istanza che il personaggio ha di quelle discipline; non quelle dei rami fratelli né dei discendenti; l'uso si
  registra solo sul nodo scelto; combinare due nodi a X resta un'altra cosa (il test di D84, con i suoi numeri);
- D86: la ricarica è dell'abilità, non dell'istanza: tutte le istanze la condividono, con ogni contatore legato
  all'uso; gli usi disponibili per ricarica sono un parametro dell'abilità, 1 finché una passiva (anche concessa da
  un talento) o uno status non lo dichiara, con le regole di D17 (i due test di D86);
- la revisione 0025 avanti e indietro, su un database vuoto, rieseguita."""
import copy
import re
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import calcolo, config, rules
from app import engine as E
from app import mech as MECH
from app import modificatori as MOD
from app import ricariche as RIC
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, Modificatore, Npc, Particolarita, PgAbilita, Ricarica, Status
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import MANICHINO, riapprendi, stima, storico, usa
from test_d80_d82 import dai_talento, talento
from test_engine import base_state, use
from test_passo7a import cat, sfera
from test_passo7b import conosciute, dai, imposta, nuova, particolare, scheda
from test_passo7c import azione, conoscenza, start
from test_passo8 import applica, nuovo_status, specializza, stat_id, togli, voc

API = "/api/abilita"
pytestmark = pytest.mark.usefixtures("senza_esempi")
DUE_TURNI = {"valore": 2, "unita": "turni"}


def rider(quanto, etichetta="Vis", tipo="Vis") -> dict:
    """La passiva di un nodo: «ogni abilità con quell'etichetta fa anche N danni»."""
    return {"rider": [{"etichetta": etichetta, "effetto": EFF("danno", F("fissa", tipo=tipo, min=quanto))}]}


def dardo_arcano(client, master, cooldown=None, nome="Saetta Arcana") -> int:
    """L'incantesimo di Vis dei test: 10 danni fissi, senza costo. Ritorna l'id della definizione."""
    extra = {"cooldown": cooldown} if cooldown else {}
    return nuova(client, master, "incantesimo", nome, sfere=[sfera(cat(client, master), "Vis")],
                 mech=M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False, mp=0, **extra))


def usi_mod(abilita_id, valore=1, tipo="somma") -> dict:
    return {"bersaglio_tipo": "usi_ricarica", "abilita_id": abilita_id, "tipo": tipo, "valore": valore}


def passiva(client, h, nome, mods, atteso=201) -> dict:
    """Una passiva del catalogo con quei modificatori: la sua definizione (o l'errore, se è attesa rifiutata)."""
    r = client.post(API, json={"tipo": "passiva", "nome": nome, "modificatori": mods}, headers=h)
    assert r.status_code == atteso, r.text
    return next(a for a in r.json()["abilita"] if a["id"] == r.json()["id"]) if atteso == 201 else r.json()


def lista(client, h, pg=1) -> dict[int, dict]:
    """Le abilità usabili dal pannello, per id dell'istanza."""
    r = client.get(f"/api/characters/{pg}/abilita", headers=h)
    assert r.status_code == 200, r.text
    return {a["istanza_id"]: a for a in r.json()["abilita"]}


def fine_turno(client, h, pg=1) -> dict:
    r = client.post(f"/api/characters/{pg}/combat/end-turn", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def ricariche_di(pg=1) -> list[tuple]:
    with SessionLocal() as db:
        return [(r.abilita_id, r.secondi, r.lunga, r.usi)
                for r in db.scalars(select(Ricarica).where(Ricarica.pg_id == pg).order_by(Ricarica.abilita_id))]


# ================================================================ D84: le passive degli antenati

def test_d84_casting_with_the_specialization_applies_the_passive_of_vis_and_uses_grade_two(client, master):
    """Il test di D84: «Vis» a X con una passiva, «Vis: Fisica quantica» al grado II senza passive. Lanciando con la
    specializzazione vale la passiva di Vis e il grado usato è II."""
    vis = conoscenza(client, master, "Vis")
    radice = dai(client, master, vis, grado=10)["id"]
    ramo = dai(client, master, nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis), grado=2)["id"]
    particolare(client, master, radice, "specializzazioni", rider(5))
    dardo = dai(client, master, dardo_arcano(client, master))["id"]
    p = stima(client, master, dardo, [ramo])
    assert p["danno"] == [15, 15]                                         # 10 + la passiva di Vis
    # D428 (corregge D396): il ramo non padroneggiato prende in prestito il grado della sfera padroneggiata (X)
    assert [(a["nodi"], a["grado"]) for a in p["paradigma"]["alberi"]] == [([ramo], 10)]
    with SessionLocal() as db:
        par = USO.paradigma(db, db.get(Character, 1), db.get(PgAbilita, dardo), [ramo])
        assert par["sfere"] == {str(sfera(cat(client, master), "Vis")): 10} and vis in par["attivi"]
    # l'uso si registra solo sul nodo scelto: l'antenato non riceve storico
    usa(client, master, dardo, [ramo])
    ab = {a["id"]: a for a in conosciute(client, master)}
    assert (ab[dardo]["usi"], ab[ramo]["usi"], ab[radice]["usi"]) == (1, 1, 0)
    assert storico(client, master, radice) == [] and [u["istanza_id"] for u in storico(client, master, ramo)] == [dardo]


def test_d84_the_whole_chain_of_ancestors_applies_but_not_siblings_nor_descendants(client, master):
    vis = conoscenza(client, master, "Vis")
    fq_def = nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis)
    radice = dai(client, master, vis, grado=10)["id"]
    fq = dai(client, master, fq_def, grado=10)["id"]
    onde = dai(client, master, nuova(client, master, "skill", "Vis Fisica quantica: Onde", deriva_da_id=fq_def), grado=10)["id"]
    termo = dai(client, master, nuova(client, master, "skill", "Vis: Termodinamica", deriva_da_id=vis), grado=10)["id"]
    for iid, quanto in ((radice, 5), (fq, 7), (onde, 11), (termo, 100)):
        particolare(client, master, iid, "specializzazioni", rider(quanto))
    dardo = dai(client, master, dardo_arcano(client, master))["id"]
    assert stima(client, master, dardo, [onde])["danno"] == [33, 33]      # 10 + Onde 11 + Fisica quantica 7 + Vis 5
    assert stima(client, master, dardo, [fq])["danno"] == [22, 22]        # il discendente (Onde) e il fratello tacciono
    assert stima(client, master, dardo)["danno"] == [15, 15]              # con la radice: solo la sua
    assert stima(client, master, dardo, [termo])["danno"] == [115, 115]   # il fratello: lui e Vis, non l'altro ramo
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, dardo)
        d = lambda iid: db.get(PgAbilita, iid).abilita_id  # noqa: E731
        # D112: in uso sono l'abilità, il nodo scelto e i suoi antenati; non i fratelli né i discendenti
        assert set(USO.paradigma(db, pg, r, [fq])["attivi"]) == {d(dardo), d(fq), vis}
        assert set(USO.paradigma(db, pg, r)["attivi"]) == {d(dardo), vis}
        assert set(USO.paradigma(db, pg, r, [onde])["attivi"]) == {d(dardo), d(onde), d(fq), vis}
    # combinare due nodi a X resta un'altra cosa: aggiunge la somma dei gradi (e valgono le passive di entrambi);
    # D428 (corregge D396): i rami fratelli non si sommano fra loro; ognuno a X somma la madre a X (X + X = XX)
    p = stima(client, master, dardo, [fq, termo])
    assert p["danno"] == [122, 122] and p["paradigma"]["alberi"][0]["grado"] == 20
    # l'uso si registra solo sul nodo scelto: nessun antenato riceve storico
    usa(client, master, dardo, [onde])
    ab = {a["id"]: a for a in conosciute(client, master)}
    assert [ab[i]["usi"] for i in (onde, fq, radice, termo)] == [1, 0, 0, 0]
    assert storico(client, master, fq) == [] and storico(client, master, radice) == []


def test_d84_every_mastered_instance_of_an_ancestor_discipline_counts(client, master):
    vis = conoscenza(client, master, "Vis")
    prima = dai(client, master, vis, grado=10)["id"]
    particolare(client, master, prima, "specializzazioni", rider(5))
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=10)
    particolare(client, master, seconda, "specializzazioni", rider(3))
    ramo = dai(client, master, nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis), grado=2)["id"]
    dardo = dai(client, master, dardo_arcano(client, master))["id"]
    assert stima(client, master, dardo, [ramo])["danno"] == [18, 18]      # 10 + le passive di tutte e due le istanze di Vis
    assert stima(client, master, dardo, [prima])["danno"] == [18, 18]     # e così scegliendo una delle due


def test_d84_holds_for_a_skill_too_and_silences_the_sibling_branch(client, master):
    """Una skill eseguita con sé stessa: valgono le passive della disciplina da cui deriva, non quelle del ramo
    fratello, che prima non taceva perché non era fra i nodi validi."""
    colpo = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False, etichette=["Lama"])
    spada = nuova(client, master, "skill", "Spada", mech=colpo)
    s = dai(client, master, spada, grado=10)["id"]
    iaido = dai(client, master, nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada, mech=colpo), grado=3)["id"]
    kendo = dai(client, master, nuova(client, master, "skill", "Spada: Kendo", deriva_da_id=spada, mech=colpo), grado=10)["id"]
    particolare(client, master, s, "specializzazioni", rider(5, "Lama", "fisico"))
    particolare(client, master, kendo, "specializzazioni", rider(100, "Lama", "fisico"))
    assert stima(client, master, iaido)["danno"] == [15, 15]              # Iaido: la passiva di Spada, non quella di Kendo
    assert stima(client, master, kendo)["danno"] == [115, 115]            # Kendo: la sua e quella di Spada
    assert stima(client, master, s)["danno"] == [15, 15]                  # Spada: i rami sono discendenti, tacciono
    assert stima(client, master, s, [iaido])["danno"] == [15, 15]         # Spada eseguita con Iaido: come Iaido
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        d = lambda iid: db.get(PgAbilita, iid).abilita_id  # noqa: E731
        # D112: in uso sono l'abilità e i suoi antenati; il ramo fratello non c'è, e la sua passiva tace
        assert set(USO.paradigma(db, pg, db.get(PgAbilita, iaido))["attivi"]) == {d(iaido), spada}
        assert USO.paradigma(db, pg, db.get(PgAbilita, s))["attivi"] == [spada]
        assert not hasattr(USO, "_esclusi")


def test_d84_a_number_of_the_sheet_is_not_a_specialization(client, master):
    """Un numero della scheda (una statistica) non è di un'azione: lo porta un'abilità passiva **senza condizione
    d'uso**, che vale qualunque nodo si scelga (D112); fra più passive i conflitti seguono D17."""
    vis = conoscenza(client, master, "Vis")
    dai(client, master, vis, grado=10)
    termo = dai(client, master, nuova(client, master, "skill", "Vis: Termodinamica", deriva_da_id=vis), grado=10)["id"]
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, master)["totals"]["STR"]
    for nome, righe in (("Forza del Vis", [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "imposta", "valore": 50}]),
                        ("Forza del calore", [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "imposta", "valore": 10},
                                              {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5}])):
        dai(client, master, nuova(client, master, "passiva", nome, modificatori=righe))
    c = scheda(client, master)
    riga = next(s for s in c["stats"] if s["code"] == "STR")["modificatori"]
    assert prima != 15 and c["totals"]["STR"] == 15                       # D17: fra due passive vince l'ultima, poi la somma
    assert [x["effetto"] for x in riga["applicati"] if x["origine"] == "abilita"] == ["= 10", "+5"]
    assert [x["effetto"] for x in riga["scartati"]] == ["= 50"]
    # e nessuna delle due tace quando si lancia con un nodo o con l'altro: non hanno una condizione d'uso
    dardo = dai(client, master, dardo_arcano(client, master))["id"]
    assert stima(client, master, dardo, [termo])["danno"] == stima(client, master, dardo)["danno"] == [10, 10]
    assert scheda(client, master)["totals"]["STR"] == 15


# ================================================================ D86: la ricarica è dell'abilità

def test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17():
    assert calcolo.usi_per_ricarica_base() == 1 and calcolo.usi_per_ricarica()["usi"] == 1 == calcolo.usi_per_ricarica([])["usi"]

    def m(tipo, valore, effetto="permanente", ordine=0, abilita_id=7):
        return {"tipo": tipo, "valore": valore, "effetto": effetto, "ordine": ["", ordine], "bersaglio_tipo": "usi_ricarica",
                "abilita_id": abilita_id, "origine": {"tipo": "abilita", "nome": "x"}}
    assert calcolo.usi_per_ricarica([m("somma", 1)])["usi"] == 2
    assert calcolo.usi_per_ricarica([m("somma", 1), m("somma", 2)])["usi"] == 4
    assert calcolo.usi_per_ricarica([m("imposta", 3), m("somma", 1)])["usi"] == 4       # imposta, poi le somme
    assert calcolo.usi_per_ricarica([m("imposta", 3), m("imposta", 5, "in_corso")])["usi"] == 5  # l'effetto in corso prevale
    assert calcolo.usi_per_ricarica([m("somma", 1), m("aumenta", 100)])["usi"] == 4     # (1 + 1) × 2
    assert calcolo.usi_per_ricarica([m("aumenta", 50)])["usi"] == 1                     # 1,5: per difetto
    assert calcolo.usi_per_ricarica([m("somma", -5)])["usi"] == 1                       # mai meno di uno
    # ognuno indica la sua abilità: quello di un'altra non conta
    assert calcolo.per_usi_ricarica([m("somma", 1), m("somma", 1, abilita_id=8)], 7) == [m("somma", 1)]
    assert calcolo.per_usi_ricarica([m("somma", 1)], None) == []
    # il conto (D96, che precisa D86): la ricarica parte al primo uso fatto con tutti gli usi disponibili; gli altri
    # si contano mentre scorre (tests/test_d96_d98.py)
    assert calcolo.conta_uso(0, 1, False) == (1, True) and calcolo.conta_uso(None, None, False) == (1, True)
    assert calcolo.conta_uso(0, 2, False) == (1, True) and calcolo.conta_uso(1, 2, True) == (2, False)
    assert calcolo.usi_disponibili(1, 1, True) == 0                                     # gli usi sono scesi nel frattempo
    # uno status che li cambia è un effetto in corso: lo scontro lo ricalcola dal vivo
    assert calcolo.vivo({**m("somma", 1), "origine": {"tipo": "status"}}) and not calcolo.vivo(m("somma", 1))


def test_d86_two_instances_of_dardo_arcano_share_one_cooldown(client, master):
    """Il primo test di D86: due istanze di Saetta Arcana. Dopo un lancio nessuna delle due si usa fino alla fine
    della ricarica."""
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    assert [(a["ricarica"], a["usi_per_ricarica"], a["usi_fatti"]) for a in (lista(client, master)[i] for i in (d1, d2))] == [(0, 1, 0)] * 2
    c = usa(client, master, d1)["character"]
    assert ricariche_di() == [(dardo, 12.0, False, 1)]                    # una riga sola, dell'abilità
    assert [x for x in c["combat"]["cooldowns"] if x.get("abilita_id") == dardo] == \
        [{"abilita_id": dardo, "name": "Saetta Arcana", "turns": 2, "secondi": 12, "lunga": False, "usi": 1}]
    assert [lista(client, master)[i]["ricarica"] for i in (d1, d2)] == [2, 2]
    for iid in (d1, d2):                                                  # né quella usata né l'altra
        assert "è in ricarica" in usa(client, master, iid, atteso=422)["detail"]
    fine_turno(client, master)
    assert "è in ricarica" in usa(client, master, d2, atteso=422)["detail"]
    fine_turno(client, master)                                            # la ricarica è finita: l'abilità è pronta
    assert ricariche_di() == [] and [lista(client, master)[i]["ricarica"] for i in (d1, d2)] == [0, 0]
    usa(client, master, d2)                                               # usare l'altra la mette di nuovo in ricarica
    assert ricariche_di() == [(dardo, 12.0, False, 1)]
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    # riapprendere non aumenta mai quante volte si può usare: una terza istanza trova la stessa ricarica
    d3 = riapprendi(client, master, d1)["id"]
    assert "è in ricarica" in usa(client, master, d3, atteso=422)["detail"]


def test_d86_a_passive_that_brings_the_uses_to_two_gives_two_casts_then_the_cooldown(client, master):
    """Il secondo test di D86: con una passiva che porta gli usi a 2, due lanci, poi ricarica. Da D96 la ricarica
    parte dal primo dei due: il secondo si fa mentre scorre."""
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    p = passiva(client, master, "Doppio dardo", [usi_mod(dardo)])
    assert [x["testo"] for x in p["modificatori"]] == ["Usi per ricarica di «Saetta Arcana» +1"]
    dai(client, master, p["id"])
    assert [(lista(client, master)[i]["usi_per_ricarica"], lista(client, master)[i]["usi_fatti"]) for i in (d1, d2)] == [(2, 0)] * 2
    r = usa(client, master, d1)
    assert any("uso 1 di 2, la ricarica parte" in x for x in r["eventi"])
    assert ricariche_di() == [(dardo, 12.0, False, 1)]                    # D96: la ricarica parte dal primo uso
    assert [x["turns"] for x in r["character"]["combat"]["cooldowns"] if x.get("abilita_id") == dardo] == [2]
    assert [(lista(client, master)[i]["ricarica"], lista(client, master)[i]["usi_fatti"]) for i in (d1, d2)] == [(2, 1)] * 2
    usa(client, master, d2)                                               # il secondo, con l'altra istanza, mentre scorre
    assert ricariche_di() == [(dardo, 12.0, False, 2)]
    for iid in (d1, d2):
        assert "è in ricarica" in usa(client, master, iid, atteso=422)["detail"]
    fine_turno(client, master)
    fine_turno(client, master)
    assert ricariche_di() == []                                           # finita la ricarica gli usi sono di nuovo due
    usa(client, master, d1)
    usa(client, master, d1)
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    # un uso solo: finita la ricarica tornano tutti e due (D96), e «Nuovo scontro» svuota ciò che è a turni
    fine_turno(client, master)
    fine_turno(client, master)
    usa(client, master, d1)
    fine_turno(client, master)
    assert ricariche_di() == [(dardo, 6.0, False, 1)]
    assert client.post("/api/characters/1/combat/reset", headers=master).status_code == 200
    assert ricariche_di() == []
    # senza la passiva il valore torna 1, senza casi speciali
    assert client.delete(f"{API}/istanze/{next(a['id'] for a in conosciute(client, master) if a['abilita_id'] == p['id'])}",
                         headers=master).status_code == 200
    assert lista(client, master)[d1]["usi_per_ricarica"] == 1
    usa(client, master, d1)
    assert "è in ricarica" in usa(client, master, d2, atteso=422)["detail"]


def test_d86_the_passive_can_come_from_a_talent_and_a_status_follows_d17(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    p = passiva(client, master, "Mano lesta", [usi_mod(dardo)])["id"]
    tid = talento(client, master, "Lanciatore rapido", concessioni=[{"oggetto_id": p, "vincolata": True}])["id"]
    dai_talento(client, master, 1, tid)
    assert lista(client, master)[d1]["usi_per_ricarica"] == 2             # la passiva concessa dal talento (D82)
    # uno status che lo dichiara: un `imposta` attivo sostituisce la base, e la somma della passiva si aggiunge (D17)
    st = nuovo_status(client, master, "Furia arcana", [usi_mod(dardo, 3, "imposta")])
    assert [x["testo"] for x in next(s for s in st["status"] if s["id"] == st["id"])["modificatori"]] == \
        ["Usi per ricarica di «Saetta Arcana» = 3"]
    istanza = applica(client, master, 1, st["id"])
    assert lista(client, master)[d1]["usi_per_ricarica"] == 4
    for _ in range(4):
        usa(client, master, d1)
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    togli(client, master, istanza)
    assert lista(client, master)[d1]["usi_per_ricarica"] == 2
    # un'altra abilità non è toccata: il modificatore indica la sua, per id
    altro = dai(client, master, dardo_arcano(client, master, DUE_TURNI, "Dardo di Ghiaccio"))["id"]
    assert lista(client, master)[altro]["usi_per_ricarica"] == 1


def test_d86_what_declares_the_uses_names_an_ability_and_gives_at_least_one(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    vocabolario = voc(client, master)
    assert {"v": "usi_ricarica", "nome": "Usi per ricarica di un'abilità"} in vocabolario["bersagli"]
    assert {"id": dardo, "nome": "Saetta Arcana", "tipo": "incantesimo", "archiviata": False, "antenati": []} in vocabolario["abilita"]
    # D113 §13.1 (scelta 2567, all'unione): anche una passiva ha usi per ricarica, e il vocabolario la elenca
    assert any(a["tipo"] == "passiva" for a in vocabolario["abilita"])
    # anche una specializzazione li può portare, se il Master la definisce così (D98, tests/test_d96_d98.py)
    iid = dai(client, master, dardo, grado=10)["id"]
    specializza(client, master, iid, [usi_mod(dardo)], mech=rider(1))
    # l'abilità è obbligatoria, è del catalogo (anche una passiva), e gli usi sono almeno uno
    senza = {"bersaglio_tipo": "usi_ricarica", "tipo": "somma", "valore": 1}
    assert passiva(client, master, "Senza abilità", [senza], atteso=422)
    buona = passiva(client, master, "Doppio dardo", [usi_mod(dardo)])["id"]
    assert passiva(client, master, "Di una passiva", [usi_mod(buona)])["id"]  # D113 §13.1: una passiva ha usi per ricarica
    assert "almeno 1" in passiva(client, master, "Zero usi", [usi_mod(dardo, 0, "imposta")], atteso=422)["detail"]
    assert "del catalogo" in passiva(client, master, "Fantasma", [usi_mod(10 ** 6)], atteso=422)["detail"]
    # il database dice lo stesso: senza abilità la riga è rifiutata, da chiunque venga
    with SessionLocal() as db:
        st = db.scalar(select(Status.voce_id).order_by(Status.voce_id))

        def rifiutata(**campi) -> bool:
            db.add(Modificatore(**{"tipo": "somma", "valore": 1, "bersaglio_tipo": "usi_ricarica", **campi}))
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                return True
            db.rollback()
            return False
        assert not rifiutata(voce_id=st, abilita_id=dardo)
        assert rifiutata(voce_id=st) and rifiutata(voce_id=st, abilita_id=dardo, derivata="evasione")
        assert not rifiutata(voce_id=buona, abilita_id=dardo, tipo="aumenta") and rifiutata(voce_id=buona)


def test_d86_in_the_engine_every_use_counter_belongs_to_the_ability():
    """Ricarica, usi, cariche e contatori hanno per chiave la definizione: due istanze della stessa abilità li
    condividono. Ciò che non viene dal catalogo tiene la sua chiave."""
    mech = MECH.dump(MECH.parse({"v": 1, "tipo": "skill", "tiro_colpire": False, "cooldown": DUE_TURNI,
                                 "usi": {"n": 3, "per": "scontro"},
                                 "costi": [{"risorsa": "cariche", "valore": 5, "per": "lancio"}],
                                 "effetti": [EFF("danno", F("fissa", tipo="fisico", min=1))]})[0])
    a = {"id": "ist:1", "istanza_id": 1, "abilita_id": 40, "nome": "Colpo (1ª istanza)", "grado": 1, "efficacia": 1, "mech": mech}
    b = {**a, "id": "ist:2", "istanza_id": 2, "nome": "Colpo (2ª istanza)"}
    assert E.chiave_uso(a) == E.chiave_uso(b) == TD.rif_voce(40) == USO.chiave_uso(40) and USO.abilita_di_chiave("voce:40") == 40
    assert E.chiave_uso({"nome": "Attacco"}) == "Attacco"
    assert USO.abilita_di_chiave("ist:1") is None and USO.abilita_di_chiave("Attacco") is None
    s = base_state([a, b])
    use(s, "ist:1")
    p1 = s["combattenti"]["p1"]
    assert (p1["cooldown"], p1["usi"], p1["cariche"], p1["contatori"]) == ({"voce:40": 2}, {"voce:40": 1}, {"voce:40": 4}, {"voce:40": 1})
    with pytest.raises(E.EngineError, match="è in ricarica"):
        E.act(s, {"attore": "p1", "abilita": "ist:2", "bersagli": ["n1"], "forza": True})
    pub = {x["id"]: x["uso"] for x in E.public(s)["combattenti"]["p1"]["abilita"]}
    assert pub == {"ist:1": "voce:40", "ist:2": "voce:40", "Attacco": "Attacco"}
    # con due usi per ricarica (una passiva: arriva con l'abilità; uno status: si legge dallo stato)
    due = {"usi_ricarica": {"mods": [{"tipo": "somma", "valore": 1, "effetto": "permanente", "bersaglio_tipo": "usi_ricarica",
                                      "abilita_id": 40, "ordine": ["", 0], "origine": {"tipo": "abilita", "nome": "Doppio"}}]}}
    s = base_state([{**a, **due}, {**b, **due}])
    p1 = s["combattenti"]["p1"]
    assert E.usi_per_ricarica(s, p1, E.ability(p1, "ist:1")) == 2 and E.usi_per_ricarica(s, p1, {"nome": "Attacco"}) == 1
    E.act(s, {"attore": "p1", "abilita": "ist:1", "bersagli": ["n1"], "forza": True})
    assert p1["usi_ricarica"] == {"voce:40": 1} and p1["cooldown"] == {"voce:40": 2}   # D96: parte dal primo uso
    E.act(s, {"attore": "p1", "abilita": "ist:2", "bersagli": ["n1"], "forza": True})
    assert p1["usi_ricarica"] == {"voce:40": 2} and p1["cooldown"] == {"voce:40": 2} and p1["usi"] == {"voce:40": 2}
    with pytest.raises(E.EngineError, match="è in ricarica"):
        E.act(s, {"attore": "p1", "abilita": "ist:1", "bersagli": ["n1"], "forza": True})


def test_d86_in_a_fight_the_instances_share_the_cooldown_and_a_long_one_keeps_its_uses(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    lento = M(EFF("danno", F("fissa", tipo="fisico", min=1)), tipo="skill", mp=0, tiro_colpire=False,
              cooldown={"valore": 2, "unita": "mesi"})
    raro = nuova(client, master, "skill", "Colpo Raro", mech=lento)
    r1 = dai(client, master, raro)["id"]
    dai(client, master, passiva(client, master, "Due colpi rari", [usi_mod(raro)])["id"])
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{d1}")
    assert sc["state"]["combattenti"]["p1"]["cooldown"] == {f"voce:{dardo}": 2}
    assert "è in ricarica" in azione(client, master, sc, f"ist:{d2}", atteso=422)["detail"]
    assert {a["id"]: a["uso"] for a in sc["state"]["combattenti"]["p1"]["abilita"] if a["istanza_id"] in (d1, d2)} == \
        {f"ist:{d1}": f"voce:{dardo}", f"ist:{d2}": f"voce:{dardo}"}
    # la ricarica lunga con due usi: parte dal primo (D96), ed è subito sul personaggio con il conto (D226)
    sc = azione(client, master, sc, f"ist:{r1}")
    p1 = sc["state"]["combattenti"]["p1"]
    assert p1["usi_ricarica"] == {f"voce:{dardo}": 1, f"voce:{raro}": 1} and p1["ricarica_lunga"] == {f"voce:{raro}": 60 * 86400}
    # D226: la ricarica è una sola, anche quella a turni è subito sulla scheda (2 turni = 12 secondi, risposta 7)
    assert ricariche_di() == [(dardo, 12.0, False, 1), (raro, 60 * 86400.0, True, 1)]
    assert client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master).status_code == 200
    # un nuovo scontro le ritrova tutte, anche quella a turni (D230); il secondo uso si conta, e torna al personaggio
    sc2 = start(client, master, pg_ids=(1,))
    assert sc2["state"]["combattenti"]["p1"]["usi_ricarica"] == {f"voce:{dardo}": 1, f"voce:{raro}": 1}
    sc2 = azione(client, master, sc2, f"ist:{r1}")
    p1 = sc2["state"]["combattenti"]["p1"]
    assert p1["ricarica_lunga"] == {f"voce:{raro}": 60 * 86400} and p1["usi_ricarica"][f"voce:{raro}"] == 2
    assert ricariche_di()[-1] == (raro, 60 * 86400.0, True, 2)
    assert "manca ancora 2 mesi" in azione(client, master, sc2, f"ist:{r1}", atteso=422)["detail"]
    assert "manca ancora 2 mesi" in usa(client, master, r1, atteso=422)["detail"]     # anche dalla scheda


def test_d86_the_cooldown_stays_with_the_character_when_the_ability_goes_and_comes_back(client, master):
    """La ricarica è del personaggio e dell'abilità: togliere un'istanza non la tocca; persa l'abilità non si mostra,
    ma il tempo la consuma e chi la riprende la ritrova."""
    dardo = dardo_arcano(client, master, {"valore": 1, "unita": "giorni"})
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    usa(client, master, d1)
    assert client.delete(f"{API}/istanze/{d1}", headers=master).status_code == 200
    assert ricariche_di() == [(dardo, 86400.0, True, 1)] and lista(client, master)[d2]["ricarica_secondi"] == 86400
    assert client.delete(f"{API}/istanze/{d2}", headers=master).status_code == 200
    assert ricariche_di() == [(dardo, 86400.0, True, 1)]
    assert [x for x in scheda(client, master)["combat"]["cooldowns"] if x.get("abilita_id") == dardo] == []
    fine_turno(client, master)
    d3 = dai(client, master, dardo)["id"]
    assert lista(client, master)[d3]["ricarica_secondi"] == 86400 - rules.turno_secondi()
    assert "manca ancora" in usa(client, master, d3, atteso=422)["detail"]


def test_d86_the_cooldown_service_is_keyed_by_bearer_and_ability_with_real_foreign_keys(client, master):
    spada = nuova(client, master, "skill", "Spada")
    dai(client, master, spada)                                                           # il PG la possiede, il PNG no
    with SessionLocal() as db:
        png = db.scalar(select(Npc).order_by(Npc.id))
        pg = db.get(Character, 1)
        for p in (png, pg):
            assert RIC.usa(db, p, spada, {"valore": 2, "unita": "anni"}) is True
        assert RIC.usa(db, pg, spada, None) is False                                     # senza ricarica non si conta nulla
        assert RIC.usa(db, pg, spada, {"valore": 0, "unita": "turni"}) is False
        assert RIC.per_motore(db, png) == ({}, {spada: 2 * 360 * 86400.0}, {spada: 1})
        assert RIC.di(db, pg) == [{"abilita_id": spada, "name": "Spada", "turns": 2 * 360 * 14400,
                                   "secondi": 2 * 360 * 86400, "lunga": True, "usi": 1}]
        assert RIC.di(db, png) == []                                                     # non la possiede: non si mostra
        assert RIC.passa(db, png, 360 * 86400) == [] and RIC.per_motore(db, png)[1] == {spada: 360 * 86400.0}
        RIC.azzera_turni(db, png)                                                        # una ricarica lunga non è «a turni»
        assert RIC.passa(db, png, 360 * 86400) == ["Spada"] and RIC.per_motore(db, png) == ({}, {}, {})
        # con tre usi per ricarica: il primo la fa partire, gli altri due si contano mentre scorre (D96)
        assert [RIC.usa(db, png, spada, DUE_TURNI, 3) for _ in range(3)] == [True, False, False]
        assert RIC.per_motore(db, png) == ({spada: 2}, {}, {spada: 3}) and RIC.usi_fatti(db, png) == {spada: 3}
        RIC.azzera_turni(db, png)                                                        # «Nuovo scontro», morte: via con il conto
        assert RIC.per_motore(db, png) == ({}, {}, {}) and RIC.usi_fatti(db, png) == {}
        RIC.imposta(db, png, spada, 500.0, lunga=True, usi=2)
        assert RIC.per_motore(db, png) == ({}, {spada: 500.0}, {spada: 2})
        RIC.imposta(db, png, spada, 0, lunga=True, usi=2)                                # senza ricarica non c'è un conto
        assert RIC.per_motore(db, png) == ({}, {}, {}) and RIC.usi_fatti(db, png) == {}
        db.add(Ricarica(pg_id=1, abilita_id=10 ** 6, secondi=5))                         # foreign key vera
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
    with engine.connect() as conn:
        insp = inspect(conn)
        fk = {f["name"]: (f["referred_table"], f["options"].get("ondelete")) for f in insp.get_foreign_keys("ricarica")}
        assert fk == {"fk_ricarica_pg_id_characters": ("characters", "CASCADE"), "fk_ricarica_npc_id_npcs": ("npcs", "CASCADE"),
                      "fk_ricarica_abilita_id_abilita": ("abilita", "CASCADE"),
                      "fk_ricarica_creatura_id_creatura_istanza": ("creatura_istanza", "CASCADE")}  # D400
        assert {u["name"] for u in insp.get_unique_constraints("ricarica")} == {"uq_ricarica_pg_id_abilita_id", "uq_ricarica_npc_id_abilita_id", "uq_ricarica_creatura_id_abilita_id"}
        assert "istanza_id" not in {c["name"] for c in insp.get_columns("ricarica")}


def test_only_the_cooldown_module_touches_its_table():
    app = Path(__file__).resolve().parent.parent / "app"
    for f in [*app.glob("*.py"), *(app / "routers").glob("*.py")]:
        testo = f.read_text(encoding="utf-8")
        if f.name not in ("ricariche.py", "models.py"):  # nessun altro importa il modello
            importati = " ".join(re.findall(r"from \.+models import (\([^)]*\)|[^\n]*)", testo))
            assert not re.search(r"\bRicarica\b", importati) and "models.Ricarica" not in testo, f.name


# ================================================================ la revisione 0025

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0025").module


def test_revision_0025_constants_equal_the_app(client):
    rev = revisione()
    from app import models
    assert rev.revision == "0025"
    # D112 (revisione 0032) aggiunge in coda due bersagli, `costo` e `intensita_status`: questa revisione conosce gli altri
    assert rev.BERSAGLI == models._BERSAGLI_MODIFICATORE[:5] == calcolo.BERSAGLI[:5] and rev.USI_RICARICA == calcolo.USI_RICARICA
    assert models._BERSAGLI_MODIFICATORE[5:] == calcolo.BERSAGLI[5:] == ("costo", "intensita_status", "contributo")  # D113: + `contributo` (0037)
    # da D98 (revisione 0029) anche una specializzazione porta gli usi per ricarica: il vincolo non chiede più la voce
    assert models._BERSAGLIO_COERENTE.startswith(rev.BERSAGLIO_COERENTE.replace("AND voce_id IS NOT NULL ", "") + " OR ")  # + i due casi di D112
    assert rev.BERSAGLIO_COERENTE != models._BERSAGLIO_COERENTE
    assert rev.PREFISSO_ISTANZA == USO.PREFISSO and f"{rev.PREFISSO_VOCE}7" == TD.rif_voce(7)


def test_revision_0025_moves_fight_counters_from_the_instance_to_the_ability_and_back():
    rev = revisione()
    c = {"abilita": [{"id": "ist:1", "istanza_id": 1, "abilita_id": 40}, {"id": "ist:2", "istanza_id": 2, "abilita_id": 40},
                     {"id": "ist:3", "istanza_id": 3, "abilita_id": 41},
                     {"id": "spec:9", "istanza_id": 1, "abilita_id": 40, "particolarita_id": 9}, {"nome": "Attacco"}],
         "cooldown": {"ist:1": 2, "ist:2": 3, "Attacco": 1}, "ricarica_lunga": {"ist:3": 500.0},
         "usi": {"ist:1": 1, "ist:2": 2}, "contatori": {"ist:1": 1, "ist:2": 2, "spec:9": 4}, "cariche": {"ist:1": 4, "ist:2": 1}}
    prima = copy.deepcopy(c)
    assert rev.combattente_avanti(c) is True
    assert c["cooldown"] == {"voce:40": 3, "Attacco": 1} and c["ricarica_lunga"] == {"voce:41": 500.0}
    assert c["usi"] == {"voce:40": 3} and c["contatori"] == {"voce:40": 3, "spec:9": 4} and c["cariche"] == {"voce:40": 1}
    dopo = copy.deepcopy(c)
    assert rev.combattente_avanti(c) is False and c == dopo               # rieseguita non cambia nulla
    c["usi_ricarica"] = {"voce:40": 1}
    c["cooldown"]["voce:99"] = 5                                          # un'abilità che il combattente non ha più
    assert rev.combattente_indietro(c) is True
    assert c["cooldown"] == {"ist:1": 3, "Attacco": 1} and c["ricarica_lunga"] == prima["ricarica_lunga"]
    assert c["usi"] == {"ist:1": 3} and c["contatori"] == {"ist:1": 3, "spec:9": 4} and "usi_ricarica" not in c
    assert rev.combattente_indietro(c) is False
    # fra più istanze della stessa abilità resta la ricarica più lunga; indietro va sulla più vecchia
    assert rev.per_abilita([(1, None, 40, 12.0, False), (1, None, 40, 86400.0, True), (None, 2, 40, 6.0, False),
                            (1, None, 41, 0, False), (None, None, 40, 5.0, False)]) == [
        {"pg_id": None, "npc_id": 2, "abilita_id": 40, "secondi": 6.0, "lunga": False, "usi": 0},
        {"pg_id": 1, "npc_id": None, "abilita_id": 40, "secondi": 86400.0, "lunga": True, "usi": 0}]
    assert rev.per_istanza([(1, None, 40, 86400.0, True), (1, None, 41, 0.0, True), (1, None, 42, 9.0, False)],
                           [(7, 1, None, 40), (5, 1, None, 40), (8, 1, None, 41)]) == \
        ([{"istanza_id": 5, "secondi": 86400.0, "lunga": True}], 2)


def test_revision_0025_back_and_forth(client, master):
    rev = revisione()
    dardo = dardo_arcano(client, master, {"valore": 1, "unita": "giorni"})
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    doppio = passiva(client, master, "Doppio dardo", [usi_mod(dardo)])["id"]
    lampo = dai(client, master, dardo_arcano(client, master, DUE_TURNI, "Lampo"))["id"]
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{lampo}")
    usa(client, master, d2)                                               # la ricarica di un giorno, dell'abilità
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    insp = inspect(engine)
    assert {c["name"] for c in insp.get_columns("ricarica")} == {"istanza_id", "secondi", "lunga"}
    assert {f["name"] for f in insp.get_foreign_keys("ricarica")} == {"fk_ricarica_istanza_id_pg_abilita"}
    assert not any("usi_ricarica" in str(c["sqltext"]) for c in insp.get_check_constraints("modificatore"))
    with engine.begin() as conn:
        # la ricarica torna sull'istanza più vecchia; il modificatore sugli usi si perde; lo scontro torna per istanza
        # D226: anche la ricarica a turni dello scontro è sulla scheda
        assert conn.execute(select(rev.ricarica_prima)).all() == [(d1, 86400.0, True), (lampo, 12.0, False)]
        assert conn.scalar(select(func.count()).select_from(rev.modificatore).where(rev.modificatore.c.bersaglio_tipo == "usi_ricarica")) == 0
        stato = conn.scalar(select(rev.scontri.c.state).where(rev.scontri.c.id == sc["id"]))
        assert stato["combattenti"]["p1"]["cooldown"] == {f"ist:{lampo}": 2}
        assert rev.scontri_salvati(conn, rev.combattente_indietro) == 0   # rieseguita non fa nulla
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    # D226: accanto, la ricarica a turni di Lampo partita nello scontro
    assert ricariche_di()[0] == (dardo, 86400.0, True, 0) and [r[1:] for r in ricariche_di()[1:]] == [(12.0, False, 0)]
    with SessionLocal() as db:
        assert MOD.righe_della_voce(db, doppio) == []
        quante = db.scalar(select(func.count()).select_from(Ricarica))
    engine.dispose()
    with engine.begin() as conn:
        stato = conn.scalar(select(rev.scontri.c.state).where(rev.scontri.c.id == sc["id"]))
        assert stato["combattenti"]["p1"]["cooldown"] == {f"voce:{lampo_def(stato, lampo)}": 2}
        assert rev.scontri_salvati(conn, rev.combattente_avanti) == 0     # rieseguita non fa nulla
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Ricarica)) == quante
    # il programma funziona: le due istanze condividono ancora la ricarica
    for iid in (d1, d2):
        assert "manca ancora" in usa(client, master, iid, atteso=422)["detail"]


def lampo_def(stato: dict, istanza_id: int) -> int:
    return next(a["abilita_id"] for a in stato["combattenti"]["p1"]["abilita"] if a.get("istanza_id") == istanza_id
                and a.get("particolarita_id") is None)


def test_revision_0025_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert {x["name"] for x in inspect(c).get_columns("ricarica")} == {"id", "pg_id", "npc_id", "abilita_id", "secondi", "lunga", "usi"}
        assert {x["name"] for x in inspect(c).get_check_constraints("ricarica")} == \
            {"ck_ricarica_portatore", "ck_ricarica_secondi", "ck_ricarica_usi", "ck_ricarica_in_corso"}
        assert any("usi_ricarica" in str(x["sqltext"]) for x in inspect(c).get_check_constraints("modificatore"))
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), revisione().down_revision)
    with eng.connect() as c:
        assert {x["name"] for x in inspect(c).get_columns("ricarica")} == {"istanza_id", "secondi", "lunga"}
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()
