"""Le risposte D61–D64, D67 e D73 applicate al codice (docs/migrazione/archivio/D61_D73.md):
- D62: chiuso un ciclo l'istanza resta a X; «torna ai fondamentali» fa nascere una nuova istanza; il grado di
  un'abilità con più istanze (la tabella di D62), per ogni tipo; ogni istanza ha il suo storico e la sua passiva;
- D63: il grado nella sfera è una grandezza delle formule, per id della sfera, senza effetti impliciti;
- D64: una specializzazione vale dove serve la disciplina da cui deriva, non il contrario; il nodo scelto decide
  grado, passive applicate (con quelle dei suoi antenati: D84, tests/test_d84_d86.py) e dove l'uso si registra;
- D67: potenza = (1 + c × (grado − 1)) × (a + b × Fede), con i valori scritti qui;
- D61: «Cura» è un miracolo di Luxor;
- D73: ricariche lunghe sul tempo di gioco, per abilità (D86); «All In» si ricarica in un giorno, senza costo;
- la revisione 0022 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select

from app import abilita as AB
from app import config, rules, titoli
from app import engine as E
from app import mech as MECH
from app import pg_abilita as PA
from app import ricariche as RIC
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, PgAbilita, Ricarica, UsoAbilita
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_engine import base_state, use
from test_forge import preview
from test_passo7a import cat, crea, dio, sfera
from test_passo7b import BONUS, conosciute, dai, imposta, nodo, nuova, particolare, scheda
from test_passo7c import FENDENTE, conoscenza, start
from test_passo9 import dai as dai_titolo
from test_passo9 import re_dei_giochi

API = "/api/abilita"
MANICHINO = {"tipo": "voce", "nome": "Manichino", "difesa": 0}
# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")


def riapprendi(client, h, iid, atteso=201) -> dict:
    r = client.post(f"{API}/istanze/{iid}/riapprendi", headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def stima(client, h, iid, nodi=(), pg=1, bersaglio=MANICHINO) -> dict:
    """L'anteprima di «Usa abilità»: {paradigma, danno (min, max) sul manichino}. Niente critici né tiri."""
    r = client.post(f"/api/characters/{pg}/abilita/anteprima", json={"istanza_id": iid, "nodi": list(nodi), "bersaglio": bersaglio},
                    headers=h)
    assert r.status_code == 200, r.text
    p = r.json()
    return {"paradigma": p["paradigma"], "danno": (p["stima"].get("Manichino") or {}).get("danno", [0, 0])}


def usa(client, h, iid, nodi=(), pg=1, atteso=200, bersaglio=MANICHINO) -> dict:
    r = client.post(f"/api/characters/{pg}/abilita", json={"istanza_id": iid, "nodi": list(nodi), "bersaglio": bersaglio},
                    headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def storico(client, h, iid) -> list[dict]:
    r = client.get(f"{API}/istanze/{iid}/usi", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["usi"]


# ================================================================ D62: più istanze della stessa abilità

@pytest.mark.parametrize("istanze, atteso, complessivo", [
    # la tabella di D62: (grado di ogni istanza di Spada, grado di Spada: Iaido) → grado di Spada all'uso
    (([4, 3], None), 4, 4),
    (([10, 5], 2), 10, 12),
    (([10, 10], 5), 20, 25),
])
def test_the_grade_of_an_ability_with_several_instances_is_the_table_of_d62(client, master, istanze, atteso, complessivo):
    gradi, ramo = istanze
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    prima = dai(client, master, spada, grado=gradi[0])["id"]
    if ramo is not None:
        dai(client, master, nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada), grado=ramo)
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=gradi[1])
    with SessionLocal() as db:
        for iid in (prima, seconda):
            r = db.get(PgAbilita, iid)
            assert PA.grado_abilita(db, r) == atteso                       # i rami non entrano
            assert PA.grado_complessivo(db, r) == complessivo             # il complessivo li aggiunge dopo (D10)
            assert USO.paradigma(db, db.get(Character, 1), r)["grado"] == atteso
        assert [PA.grado_nodo(db.get(PgAbilita, i)) for i in (prima, seconda)] == gradi  # il grado di un'istanza resta il suo
        assert PA.padroneggiato(db, db.get(PgAbilita, seconda)) is (10 in gradi)
    # la scheda dice la stessa cosa, e chi usa una qualunque delle due istanze usa quel grado: 10 × grado
    lista = {a["id"]: a for a in conosciute(client, master)}
    if gradi == [10, 10]:  # D100: due istanze a X sono un nodo solo, Spada XX; la seconda è un suo percorso
        assert seconda not in lista and [p["id"] for p in lista[prima]["percorsi"]] == [prima, seconda]
        assert (lista[prima]["grado_abilita"], lista[prima]["grado_nodo"], lista[prima]["istanze"], lista[prima]["complessivo"]) == \
            (atteso, 20, 1, complessivo)
    else:
        assert [(lista[i]["grado_abilita"], lista[i]["istanze"], lista[i]["istanza_n"], lista[i]["complessivo"]) for i in (prima, seconda)] == \
            [(atteso, 2, 1, complessivo), (atteso, 2, 2, complessivo)]
    assert stima(client, master, seconda)["danno"] == [10 * atteso] * 2


def test_two_instances_of_a_spell_at_x_are_worth_twenty_and_a_miracle_too(client, master):
    """D62: vale per ogni tipo. Due «Dardo Arcano» a X valgono Dardo Arcano 20."""
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Dardo Arcano", sfere=[sfera(c, "Vis")],
                  mech=M(EFF("danno", F("fissa", tipo="Vis", min=10, molt="efficacia")), tiro_colpire=False))
    d1 = dai(client, master, dardo, grado=10)["id"]
    d2 = riapprendi(client, master, d1)["id"]
    assert stima(client, master, d2)["danno"] == [100, 100]  # la nuova è al grado I, l'altra a X: vale X
    imposta(client, master, d2, grado=10)
    p = stima(client, master, d2)
    assert p["paradigma"]["grado"] == 20 and p["danno"] == [200, 200]
    # D100: arrivata a X la seconda si è fusa con la prima: nel motore è una voce sola, il nodo Dardo Arcano XX
    with SessionLocal() as db:
        voci = [(a["nome"], a["grado"], a["efficacia"]) for a in USO.per_motore(db, db.get(Character, 1))]
    assert voci == [("Dardo Arcano", 20, 20)]
    # un miracolo: il grado usato è lo stesso, e la potenza lo moltiplica (D67)
    luce = crea(client, master, tipo="miracolo", nome="Luce", dio_id=dio(c, "Luxor"), potenza_a=10, potenza_b=0, potenza_c=1)["id"]
    m1 = dai(client, master, luce, grado=10)["id"]
    m2 = riapprendi(client, master, m1)["id"]
    imposta(client, master, m2, grado=10)
    pot = nodo({"abilita": conosciute(client, master)}, m1)["potenza"]  # il nodo: m2 è un suo percorso (D100)
    assert (pot["grado"], pot["valore"]) == (20, 200)  # (1 + 1 × 19) × 10


def test_closing_a_cycle_keeps_the_instance_at_x_and_each_instance_has_its_own_passive(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    s1 = dai(client, master, spada, grado=10, pct=30)["id"]
    a = nodo(particolare(client, master, s1, "specializzazioni", BONUS), s1)
    assert (a["grado"], a["pct"], a["cicli_chiusi"], a["a_x"], a["ciclo_chiuso"], a["padroneggiata"]) == (10, 30, 1, True, True, True)
    # il grado di un'istanza non scende per effetto di un ciclo, e un'istanza chiude un ciclo solo
    assert "ha già chiuso il suo ciclo" in particolare(client, master, s1, "specializzazioni", BONUS, 422)["detail"]
    usa(client, master, s1)
    # tornare ai fondamentali: una nuova istanza al grado I, senza ramo né passiva decisi; quella di prima resta com'è
    r = riapprendi(client, master, s1)
    s2 = r["id"]
    b, a = nodo(r, s2), nodo(r, s1)
    assert (b["abilita_id"], b["parent_id"], b["grado"], b["pct"], b["cicli_chiusi"], b["usi"], b["specializzazioni"]) == \
        (spada, None, 1, 0, 0, 0, [])
    assert (a["grado"], a["cicli_chiusi"], a["usi"], len(a["specializzazioni"])) == (10, 1, 1, 1)
    # senza limiti: anche una terza, e senza che la seconda sia a X
    s3 = riapprendi(client, master, s2)["id"]
    # (D112: usando la skill il personaggio ha addosso uno status, e con lui le abilità passive che concede)
    assert [x["istanza_n"] for x in conosciute(client, master) if x["abilita_id"] == spada] == [1, 2, 3]
    # lo storico è di ogni istanza: la specializzazione della seconda nasce dal suo solo uso
    usa(client, master, s2)
    usa(client, master, s2)
    assert [len(storico(client, master, i)) for i in (s1, s2, s3)] == [1, 2, 0]
    imposta(client, master, s2, grado=10)
    # D100: arrivata a X la seconda si fonde con il nodo; la sua passiva nasce sul suo percorso e ricorda il suo ciclo
    b = nodo(particolare(client, master, s2, "specializzazioni", BONUS), s1)
    assert [(s["percorso_id"], s["ciclo"], s["ciclo_nodo"], s["grado_nascita"]) for s in b["specializzazioni"]] == \
        [(s1, 1, 1, 10), (s2, 1, 2, 10)]
    assert [(p["id"], p["cicli_chiusi"]) for p in b["percorsi"]] == [(s1, 1), (s2, 1)] and b["grado_nodo"] == 20
    # D112: due abilità passive concesse, una per percorso chiuso; al motore arrivano come abilità del personaggio
    concesse = [x for x in conosciute(client, master) if x["particolarita_id"] is not None]
    assert [x["concessa_da"]["nodo_istanza_id"] for x in concesse] == [s1, s2]
    with SessionLocal() as db:
        passive = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["mech"]["tipo"] == "passiva"]
    assert sorted(x["istanza_id"] for x in passive) == sorted(x["id"] for x in concesse)
    assert {x["vale_usando"]["abilita_id"] for x in passive} == {spada}
    # togliere un'istanza non tocca le altre
    assert client.delete(f"{API}/istanze/{s3}", headers=master).status_code == 200
    assert [x["id"] for x in conosciute(client, master) if x["abilita_id"] == spada] == [s1]


def test_the_player_goes_back_to_the_fundamentals_for_his_own_character_only(client, master, p1, p2):
    spada = nuova(client, master, "skill", "Spada")
    s1 = dai(client, master, spada, grado=4)["id"]
    r = client.post(f"/api/characters/1/abilita/{s1}/riapprendi", headers=p1)  # nessuna approvazione, nessun requisito di grado
    assert r.status_code == 201, r.text
    s2 = r.json()["istanza_id"]
    assert [(a["id"], a["grado"]) for a in r.json()["character"]["abilita"]] == [(s1, 4), (s2, 1)]
    assert client.post(f"/api/characters/1/abilita/{s1}/riapprendi", headers=p2).status_code == 404   # non è il suo PG
    assert client.post(f"/api/characters/2/abilita/{s1}/riapprendi", headers=p2).status_code == 404   # non è un'abilità del suo PG
    assert client.post(f"{API}/istanze/{s1}/riapprendi", headers=p1).status_code == 403               # la rotta del Master
    # un ramo si riapprende accanto a sé: stessa madre
    iaido = dai(client, master, nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada))
    i2 = riapprendi(client, master, iaido["id"])
    assert nodo(i2, i2["id"])["parent_id"] == nodo(iaido, iaido["id"])["parent_id"]
    # un'abilità concessa da una fonte non è un ciclo del personaggio
    t = re_dei_giochi(client, master)
    dai_titolo(client, master, 1, t["id"])
    concessa = next(a for a in scheda(client, p1)["abilita"] if a["nome"] == "All In")
    r = client.post(f"/api/characters/1/abilita/{concessa['id']}/riapprendi", headers=p1)
    assert r.status_code == 422 and "concessa da una fonte" in r.json()["detail"]
    # un'istanza vincolata e una del personaggio della stessa abilità stanno insieme (D80, D81): il livello concesso
    # non si conta fra le istanze del personaggio (D62 vale per le sue), e perdendo la fonte sparisce solo lui
    with SessionLocal() as db:
        vincolata = db.get(PgAbilita, concessa["id"])
        sua = PgAbilita(pg_id=1, abilita_id=vincolata.abilita_id, grado=1, pct=5)
        db.add(sua)
        db.flush()
        assert [g.id for g in PA.gruppo(db, sua)] == [vincolata.id, sua.id] and PA.grado_abilita(db, sua) == 1
        db.commit()
        sua_id = sua.id
    due = [a for a in scheda(client, p1)["abilita"] if a["nome"] == "All In"]
    assert [(a["id"], a["istanze"], a["istanza_n"], bool(a["concessione_id"])) for a in due] == \
        [(concessa["id"], 1, 1, True), (sua_id, 1, 1, False)]
    assert client.delete(f"/api/titoli/pg/1/{t['id']}", headers=master).status_code == 200
    assert [(a["id"], a["istanze"]) for a in scheda(client, p1)["abilita"] if a["nome"] == "All In"] == [(sua_id, 1)]


def test_a_new_branch_is_born_under_the_instance_that_closes_its_cycle(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    s1 = dai(client, master, spada, grado=10)["id"]
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    assert nodo(dai(client, master, iaido))["parent_id"] == s1
    s2 = riapprendi(client, master, s1)["id"]
    lista = {a["id"]: a for a in conosciute(client, master)}
    assert (lista[s1]["puo_evolvere"], lista[s2]["puo_evolvere"]) == (False, False)  # la prima ha il suo ramo, la seconda è al grado I
    imposta(client, master, s2, grado=10)
    # D100: s2 è ora un percorso del nodo s1: è lui ad avere un ramo da aprire, e il nodo lo dice (`evolve_id`)
    a = nodo({"abilita": conosciute(client, master)}, s1)
    assert (a["puo_evolvere"], a["evolve_id"]) == (True, s2)
    r = client.post("/api/richieste-abilita/evoluzione", json={"istanza_id": s2, "abilita_id": scherma}, headers=p1)
    assert r.status_code == 201, r.text
    r = client.post(f"/api/tickets/{r.json()['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200 and r.json()["esito"]["risultato"]["parent_id"] == s2
    # i due rami stanno sotto il nodo; ognuno ricorda il percorso da cui è nato (D100)
    rami = {a["nome"]: (a["parent_id"], a["nato_da_id"]) for a in conosciute(client, master) if a["parent_id"] is not None}
    assert rami == {"Spada: Iaido": (s1, s1), "Spada: Scherma": (s1, s2)}


# ================================================================ D64: una specializzazione vale come la disciplina

def test_a_specialization_is_also_the_discipline_it_derives_from_and_not_the_reverse(client, master):
    vis = conoscenza(client, master, "Vis")
    fq = nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis)
    onde = nuova(client, master, "skill", "Vis Fisica quantica: Onde", deriva_da_id=fq)
    with SessionLocal() as db:
        # la stessa funzione che risale i genitori degli status derivati
        assert AB.catena(db, onde) == [onde, fq, vis]
        assert AB.e_un(db, fq, vis) and AB.e_un(db, onde, vis) and AB.e_un(db, vis, vis)
        assert not AB.e_un(db, vis, fq) and not AB.e_un(db, fq, onde)
    # nel motore: chi cita «Vis» trova anche la specializzazione; chi cita la specializzazione non trova «Vis»
    assert E.cita(TD.rif_voce(vis), "ist:1", E.voci_di({"abilita_id": fq, "antenati": [vis]}), ()) is True
    assert E.cita(TD.rif_voce(fq), "ist:1", E.voci_di({"abilita_id": vis, "antenati": []}), ()) is False
    assert E.cita(TD.rif_voce(vis), "ist:1", vis, ()) is True  # la forma di prima: una sola definizione


def test_the_chosen_node_decides_grade_passives_and_where_the_use_is_recorded(client, master):
    """Un incantesimo di Vis si lancia con Vis o con una sua specializzazione. Con la specializzazione si applicano
    le sue passive e quelle della disciplina da cui deriva (D84); con la radice solo quelle della radice."""
    c = cat(client, master)
    vis = conoscenza(client, master, "Vis")
    fq = nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis)
    radice = dai(client, master, vis, grado=10)["id"]
    ramo = dai(client, master, fq, grado=10)["id"]

    def rider(quanto):  # «ogni incantesimo di Vis fa anche N danni»
        return {"rider": [{"etichetta": "Vis", "effetto": EFF("danno", F("fissa", tipo="Vis", min=quanto))}]}
    particolare(client, master, radice, "specializzazioni", rider(5))
    particolare(client, master, ramo, "specializzazioni", rider(7))
    dardo = dai(client, master, nuova(client, master, "incantesimo", "Dardo Arcano", sfere=[sfera(c, "Vis")], livello_lancio=3,
                                      mech=M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False)))["id"]
    # i nodi validi: la conoscenza della sfera e le sue specializzazioni; predefinita la radice (come prima)
    alberi = client.get("/api/characters/1/abilita", headers=master).json()["abilita"]
    [albero] = next(a for a in alberi if a["istanza_id"] == dardo)["paradigma"]
    assert ([n["id"] for n in albero["nodi"]], albero["predefinito"]) == ([radice, ramo], [radice])
    assert stima(client, master, dardo)["danno"] == [15, 15]                      # con la radice: 10 + la sua passiva
    assert stima(client, master, dardo, [ramo])["danno"] == [22, 22]              # con la specializzazione: 10 + la sua + quella di Vis (D84)
    p = stima(client, master, dardo, [radice, ramo])                              # combinati: tutte e due, gradi sommati
    assert p["danno"] == [22, 22] and p["paradigma"]["alberi"][0]["grado"] == 20
    # l'uso si registra sul nodo scelto: lo conta lui, ed è nel suo storico (il materiale per la sua passiva)
    usa(client, master, dardo, [ramo])
    lista = {a["id"]: a for a in conosciute(client, master)}
    assert (lista[dardo]["usi"], lista[ramo]["usi"], lista[radice]["usi"]) == (1, 1, 0)
    assert [u["istanza_id"] for u in storico(client, master, ramo)] == [dardo] and storico(client, master, radice) == []
    assert [[n["istanza_id"] for n in u["nodi"]] for u in storico(client, master, dardo)] == [[ramo]]
    # una skill: la specializzazione si esegue con sé stessa, non con la disciplina madre
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    s = dai(client, master, spada, grado=6)["id"]
    i = dai(client, master, nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada, mech=FENDENTE), grado=3)["id"]
    assert stima(client, master, s, [i])["danno"] == [30, 30]       # Spada eseguita con Iaido: vale il grado di Iaido
    r = client.post("/api/characters/1/abilita/anteprima", json={"istanza_id": i, "nodi": [s], "bersaglio": MANICHINO}, headers=master)
    assert r.status_code == 422 and "non la disciplina da cui deriva" in r.json()["detail"]
    usa(client, master, s, [i])                                      # e l'uso è della specializzazione
    lista = {a["id"]: a for a in conosciute(client, master)}
    assert (lista[s]["usi"], lista[i]["usi"]) == (0, 1)
    assert storico(client, master, s) == [] and len(storico(client, master, i)) == 1


# ================================================================ D63: il grado nella sfera nelle formule

def test_sphere_grade_is_a_quantity_formulas_may_cite_and_nothing_implicit(client, master):
    c = cat(client, master)
    vis, aqua = sfera(c, "Vis"), sfera(c, "Aqua")
    per_grado = M(EFF("danno", F("fissa", tipo="Vis", min=10, molt="grado_sfera")), tiro_colpire=False)
    fisso = M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False)
    onda = dai(client, master, nuova(client, master, "incantesimo", "Onda", sfere=[vis], mech=per_grado))["id"]
    dardo = dai(client, master, nuova(client, master, "incantesimo", "Dardo", sfere=[vis], mech=fisso))["id"]
    # chi non ha studiato la sfera lancia lo stesso, con grado 0 in quella sfera: la formula che lo cita vale 0
    assert stima(client, master, onda)["danno"] == [0, 0] and stima(client, master, dardo)["danno"] == [10, 10]
    radice = dai(client, master, conoscenza(client, master, "Vis"), grado=4)["id"]
    ramo = dai(client, master, nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=conoscenza(client, master, "Vis")),
               grado=6)["id"]
    assert stima(client, master, onda)["danno"] == [40, 40]                # il nodo scelto al lancio: la radice
    assert stima(client, master, onda, [ramo])["danno"] == [60, 60]        # oppure la specializzazione
    imposta(client, master, radice, grado=10)
    imposta(client, master, ramo, grado=10)
    assert stima(client, master, onda, [radice, ramo])["danno"] == [200, 200]  # nodi combinati, ciascuno a X: la somma
    # nessun effetto implicito: l'incantesimo che non lo cita non cambia, qualunque nodo si scelga
    assert [stima(client, master, dardo, n)["danno"] for n in ([], [ramo], [radice, ramo])] == [[10, 10]] * 3
    # anche come scala: +10% per grado
    scala = M(EFF("danno", F("fissa", tipo="Vis", min=100), scaling=[{"da": "grado_sfera", "passo": 10}]), tiro_colpire=False)
    lampo = dai(client, master, nuova(client, master, "incantesimo", "Lampo", sfere=[vis], mech=scala))["id"]
    assert stima(client, master, lampo)["danno"] == [200, 200]             # 100 × (1 + 10 × 10%)
    # più sfere: la formula dice quale, e nel catalogo resta l'id della sfera, non il nome
    due = M(EFF("danno", F("fissa", tipo="Vis", min=10, molt="grado_sfera", sfera="Vis")),
            EFF("danno", F("fissa", tipo="Aqua", min=10, molt="grado_sfera", sfera="aqua")), tiro_colpire=False)
    vapore_def = nuova(client, master, "incantesimo", "Vapore", sfere=[vis, aqua], mech=due)
    dai(client, master, conoscenza(client, master, "Aqua"), grado=2)
    vapore = dai(client, master, vapore_def)["id"]
    assert stima(client, master, vapore)["danno"] == [120, 120]            # 10 × Vis X + 10 × Aqua II
    with SessionLocal() as db:
        salvata = db.get(Abilita, vapore_def).mech
        assert [e["formula"]["sfera"] for e in salvata["effetti"]] == [TD.rif_voce(vis), TD.rif_voce(aqua)]
        assert AB.solo_riferimenti(salvata) == [] and MECH.sfere_citate(salvata) == [TD.rif_voce(vis), TD.rif_voce(aqua)]
    mostrata = next(a for a in cat(client, master)["abilita"] if a["id"] == vapore_def)
    assert [e["formula"]["sfera"] for e in mostrata["mech_nomi"]["effetti"]] == ["Vis", "Aqua"]
    assert "grado nella sfera Vis" in mostrata["mech_testo"]


def test_sphere_grade_in_a_formula_is_validated_on_the_catalog(client, master):
    c = cat(client, master)
    vis, aqua, ignis = sfera(c, "Vis"), sfera(c, "Aqua"), sfera(c, "Ignis")

    def con(sfera_=None, tipo="incantesimo"):
        f = F("fissa", tipo="Vis" if tipo == "incantesimo" else "fisico", min=10, molt="grado_sfera", **({"sfera": sfera_} if sfera_ else {}))
        return M(EFF("danno", f), tipo=tipo, tiro_colpire=False)
    r = crea(client, master, 422, tipo="incantesimo", nome="Due sfere", sfere=[vis, aqua], mech=con())
    assert "indica in ogni formula a quale sfera" in r["detail"]
    r = crea(client, master, 422, tipo="incantesimo", nome="Sfera altrui", sfere=[vis, aqua], mech=con("Ignis"))
    assert "una sfera che l'incantesimo non ha" in r["detail"]
    r = crea(client, master, 422, tipo="incantesimo", nome="Sfera inventata", sfere=[vis], mech=con("Plasma"))
    assert "non è una sfera del catalogo" in r["detail"]
    r = crea(client, master, 422, tipo="incantesimo", nome="Senza sfere", mech=con())
    assert "ha le sue sfere" in r["detail"]
    assert "grandezza degli incantesimi" in crea(client, master, 422, tipo="skill", nome="Colpo", mech=con(tipo="skill"))["detail"]
    ok = crea(client, master, tipo="incantesimo", nome="Per id", sfere=[vis, ignis], mech=con(TD.rif_voce(ignis)))
    # togliere all'incantesimo la sfera che la formula cita è rifiutato
    r = client.patch(f"{API}/{ok['id']}", json={"sfere": [vis]}, headers=master)
    assert r.status_code == 422 and "una sfera che l'incantesimo non ha" in r.json()["detail"]
    # il vocabolario dell'editor lo offre
    m, errori = MECH.parse(con())
    assert errori == [] and MECH.vocabulary()["mults"]["grado_sfera"] == "Grado nella sfera" and "grado_sfera" in MECH.vocabulary()["scales"]


def test_engine_reads_the_sphere_grade_only_where_a_formula_cites_it():
    mech = MECH.dump(MECH.parse(M(EFF("danno", F("fissa", tipo="magico", min=10, molt="grado_sfera", sfera="voce:7")),
                                  tiro_colpire=False))[0])
    ab = {"nome": "Onda", "grado": 1, "efficacia": 1, "mech": mech, "gradi_sfere": {"7": 3, "8": 9}}
    s = base_state([ab], hp=10000)
    use(s, "Onda")
    assert s["combattenti"]["n1"]["hp"] == 10000 - 30                       # il paradigma predefinito, preparato con l'abilità
    E.act(s, {"attore": "p1", "abilita": "Onda", "bersagli": ["n2"], "forza": True,
              "uso": {"grado": 1, "efficacia": 1, "note": [], "sfere": {"7": 6, "8": 9}}})
    assert s["combattenti"]["n2"]["hp"] == 10000 - 60                       # il grado del nodo scelto arriva con l'azione
    assert E.grado_sfera({"gradi_sfere": {"7": 4}}, "") == 4                # una sola sfera: non serve indicarla
    assert E.grado_sfera({"gradi_sfere": {"7": 4, "8": 2}}, "") == 0 and E.grado_sfera(None, "voce:7") == 0


# ================================================================ D67: il grado moltiplica la potenza

def test_miracle_power_formula_with_the_grade():
    """Valori definiti qui, non quelli del seed (D67)."""
    assert rules.potenza_miracolo(50, 0.1, 0, c=1, grado=1) == 50          # grado I e Fede 0 → a
    assert rules.potenza_miracolo(50, 0.1, 1000, c=1, grado=10) == 1500    # grado X, Fede 1.000, a = 50, b = 0,1, c = 1
    assert rules.potenza_miracolo(50, 0.1, 1000, c=0, grado=10) == 150     # c = 0: il grado non conta
    assert rules.potenza_miracolo(50, 0.1, 1000, grado=10) == 1500         # c non indicato: 1, ciò che l'editor propone
    assert rules.potenza_miracolo(50, 0.1, 1000) == 150                    # chi non indica il grado calcola al grado I
    assert rules.potenza_miracolo(40, 0, 0, c=0.5, grado=5) == 120         # (1 + 0,5 × 4) × 40
    assert [rules.fattore_grado(1, g) for g in (1, 2, 10, 20)] == [1, 2, 10, 20] and rules.POTENZA_C == 1
    # i modificatori restano quelli di D27, sulla potenza già moltiplicata
    piu30 = [{"bersaglio_tipo": "potenza", "tipo": "somma", "valore": 30, "effetto": "permanente", "nome": "x"}]
    assert rules.potenza_miracolo(50, 0.1, 1000, piu30, c=1, grado=10) == 1530


def test_engine_multiplies_the_power_by_the_grade_used():
    cura = MECH.dump(MECH.parse({"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "potenza", "pct": 100}}]})[0])

    def stato(grado, c=1):
        s = base_state([{"nome": "Cura", "grado": grado, "efficacia": grado, "mech": cura,
                         "potenza": {"a": 50, "b": 0.1, "c": c, "fede": 1000}}])
        s["combattenti"]["p2"]["hp_max"], s["combattenti"]["p2"]["hp"] = 5000, 100
        return s
    s = stato(10)
    r = use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 1600 and any("grado 10: × 10" in p for p in r["passi"]), r["passi"]
    s = stato(10, c=0)
    use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 250
    s = stato(1)
    r = use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 250 and not any("grado" in p for p in r["passi"])
    # il grado scelto all'uso (paradigma: la somma delle istanze padroneggiate, D62) vince su quello preparato
    s = stato(1)
    E.act(s, {"attore": "p1", "abilita": "Cura", "bersagli": ["p2"], "uso": {"grado": 20, "efficacia": 20, "note": []}})
    assert s["combattenti"]["p2"]["hp"] == 100 + 20 * 150


def test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade(client, master):
    c = cat(client, master)
    assert c["potenza_c_predefinita"] == 1 and c["anteprima_potenza"] == {"gradi": [1, 5, 10], "fedi": [0, 100, 500, 1000]}
    solaria = dio(c, "Solaria")
    assert crea(client, master, 422, tipo="miracolo", nome="Sotto zero", dio_id=solaria, potenza_a=1, potenza_b=1, potenza_c=-1)
    r = crea(client, master, 422, tipo="incantesimo", nome="Non è un miracolo", potenza_c=1)
    assert "Solo un miracolo" in r["detail"]
    m = crea(client, master, tipo="miracolo", nome="Alba", dio_id=solaria, potenza_a=50, potenza_b=0.1, potenza_c=0.5)
    d = next(a for a in m["abilita"] if a["id"] == m["id"])
    assert d["potenza_c"] == 0.5
    iid = dai(client, master, m["id"], grado=3)["id"]
    pot = nodo({"abilita": conosciute(client, master)}, iid)["potenza"]
    assert pot == {"a": 50.0, "b": 0.1, "c": 0.5, "fede": 0, "grado": 3, "valore": 100.0}     # (1 + 0,5 × 2) × 50
    # il Master lo cambia dall'editor: vale subito per chi lo conosce
    client.patch(f"{API}/{m['id']}", json={"potenza_c": 0}, headers=master)
    assert nodo({"abilita": conosciute(client, master)}, iid)["potenza"]["valore"] == 50.0
    # l'anteprima della Forgia: per Fede (al grado I) e per grado
    bozza = {"god": "solaria", "name": "Prodigio", "nature": "guarigione", "effect": "Un effetto di prova", "level": 1, "cost": 0,
             "cd": None, "vows": [], "customVows": "Un voto", "against": "cessa", "charId": "1", "assign": False,
             "mech": {"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
                 {"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"}, "formula": {"base": "potenza", "pct": 100}}]},
             "potenzaA": 50, "potenzaB": "0,1"}
    p = preview(client, master, "miracles", bozza)["computed"]["power"]
    assert p["c"] == 1 and [x["valore"] for x in p["anteprima"]] == [50, 60, 100, 150]
    assert [(g["grado"], [x["valore"] for x in g["valori"]]) for g in p["per_grado"]] == [
        (1, [50, 60, 100, 150]), (5, [250, 300, 500, 750]), (10, [500, 600, 1000, 1500])]
    p = preview(client, master, "miracles", {**bozza, "potenzaC": 0})["computed"]["power"]
    assert p["c"] == 0 and p["per_grado"][2]["valori"][3]["valore"] == 150
    assert "da 0 in su" in preview(client, master, "miracles", {**bozza, "potenzaC": -2})["steps"][3]


# ================================================================ D61: «Cura» è un miracolo di Luxor

def test_cura_is_a_miracle_of_luxor(client, master):
    c = cat(client, master)
    [cura] = [a for a in c["abilita"] if a["tipo"] == "miracolo"]
    assert (cura["nome"], cura["dio_id"], cura["dio"]) == ("Cura", dio(c, "Luxor"), "Luxor")
    assert (cura["potenza_a"], cura["potenza_b"], cura["potenza_c"], cura["usa_potenza"]) == (50, 0.1, 1, True)
    assert cura["tipi_danno"] == ["Luce"]                               # il dominio, e quindi il tipo di danno, viene da lui
    iid = dai(client, master, cura["id"], pid=2)["id"]
    pot = nodo({"abilita": conosciute(client, master, pid=2)}, iid)["potenza"]
    assert (pot["grado"], pot["valore"]) == (1, 50)
    with SessionLocal() as db:
        assert AB.per_nome(db, "miracolo", "Cura").dio_id == dio(c, "Luxor")


# ================================================================ D73: ricariche lunghe, sul tempo di gioco

def test_a_cooldown_can_last_days_months_or_years_of_game_time():
    assert MECH.TURNO_SECONDI == rules.TURNO_SECONDI
    assert set(MECH.CD_UNITS) == set(MECH.CD_SECONDI) == set(MECH.CD_UNO) == {"turni", "minuti", "ore", "giorni", "settimana", "mesi", "anni"}
    casi = {("turni", 3): 18, ("ore", 2): 7200, ("giorni", 1): 86400, ("settimana", 1): 604800, ("mesi", 6): 6 * 30 * 86400,
            ("anni", 100): 100 * 365 * 86400}
    for (unita, valore), secondi in casi.items():
        m, errori = MECH.parse({"v": 1, "tipo": "skill", "cooldown": {"valore": valore, "unita": unita},
                                "effetti": [EFF("danno", F("fissa", tipo="fisico", min=1))]})
        assert errori == [] and MECH.cd_secondi(m.cooldown) == secondi and MECH.cd_lunga(m.cooldown) is (unita != "turni")
    assert MECH.cd_testo({"valore": 1, "unita": "giorni"}) == "1 giorno" and MECH.cd_testo({"valore": 3, "unita": "mesi"}) == "3 mesi"
    assert "CD 1 giorno" in MECH.describe(MECH.parse({"v": 1, "tipo": "skill", "cooldown": {"valore": 1, "unita": "giorni"},
                                                      "effetti": [EFF("danno", F("fissa", tipo="fisico", min=1))]})[0])
    assert MECH.cd_secondi(None) == 0 and not MECH.cd_lunga({"valore": 0, "unita": "giorni"})
    assert [rules.durata_circa(s) for s in (86400, 86394, 12, 3 * 30 * 86400, 2 * 365 * 86400)] == \
        ["1 giorno", "24 ore", "2 turni", "3 mesi", "2 anni"]


def test_engine_counts_a_long_cooldown_in_game_seconds():
    mech = MECH.dump(MECH.parse({"v": 1, "tipo": "skill", "tiro_colpire": False, "cooldown": {"valore": 1, "unita": "giorni"},
                                 "effetti": [EFF("danno", F("fissa", tipo="fisico", min=1))]})[0])
    s = base_state([{"id": "ist:9", "istanza_id": 9, "nome": "Colpo Raro", "grado": 1, "efficacia": 1, "mech": mech}])
    use(s, "ist:9")
    p1 = s["combattenti"]["p1"]
    assert p1["ricarica_lunga"] == {"ist:9": 86400} and not p1.get("cooldown")
    with pytest.raises(E.EngineError, match="manca ancora 1 giorno di tempo di gioco"):
        E.act(s, {"attore": "p1", "abilita": "ist:9", "bersagli": ["n1"], "forza": True})
    E.end_turn_of(E.Ctx(s, None, None), p1)                             # un turno è tempo di gioco che passa: 6 secondi
    assert p1["ricarica_lunga"] == {"ist:9": 86400 - rules.TURNO_SECONDI}
    p1["ricarica_lunga"]["ist:9"] = 5
    E.end_turn_of(E.Ctx(s, None, None), p1)
    assert p1["ricarica_lunga"] == {"ist:9": 0}                         # finita: chi salva lo scontro la toglie
    E.act(s, {"attore": "p1", "abilita": "ist:9", "bersagli": ["n1"], "forza": True})  # di nuovo pronta
    assert p1["ricarica_lunga"] == {"ist:9": 86400}
    assert "ricarica_reale" not in p1                                   # niente ora del mondo reale


def test_all_in_recharges_in_one_day_of_game_time_and_costs_nothing(client, master, p1):
    t = re_dei_giochi(client, master)
    dai_titolo(client, master, 1, t["id"])
    all_in = next(a for a in scheda(client, p1)["abilita"] if a["nome"] == "All In")
    assert all_in["mech"]["cooldown"] == {"valore": 1, "unita": "giorni"} == titoli.SEED_RICARICA_ALL_IN
    assert all_in["mech"]["costi"] == [] and "CD 1 giorno" in all_in["mech_testo"]
    prima = scheda(client, p1)["resources"]
    r = client.post("/api/characters/1/abilita", json={"istanza_id": all_in["id"]}, headers=p1)
    assert r.status_code == 200, r.text
    c = r.json()["character"]
    assert c["resources"] == prima                                       # senza costo
    [cd] = [x for x in c["combat"]["cooldowns"] if x.get("abilita_id") == all_in["abilita_id"]]
    assert cd == {"abilita_id": all_in["abilita_id"], "name": "All In", "turns": 14400, "secondi": 86400, "lunga": True, "usi": 1}
    assert "ricariche" not in c["combat"]                                # nessuna ricarica «reale» per nome
    lista = client.get("/api/characters/1/abilita", headers=p1).json()["abilita"]
    assert next(a for a in lista if a["istanza_id"] == all_in["id"])["ricarica_secondi"] == 86400
    r = client.post("/api/characters/1/abilita", json={"istanza_id": all_in["id"]}, headers=p1)
    assert r.status_code == 422 and "manca ancora 1 giorno di tempo di gioco" in r.json()["detail"]
    # «Nuovo scontro» svuota le ricariche a turni, non quelle lunghe; una fine turno toglie 6 secondi
    assert client.post("/api/characters/1/combat/reset", headers=p1).status_code == 200
    c = client.post("/api/characters/1/combat/end-turn", headers=p1).json()
    assert [x["secondi"] for x in c["combat"]["cooldowns"] if x.get("lunga")] == [86400 - rules.TURNO_SECONDI]
    # il tempo che il Master fa passare la consuma: non dipende da come lo si divide
    ctx = client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]
    passa = lambda s: client.post("/api/tempo/avanza", json={"char_ids": [1], "secondi": s, "contesto_id": ctx}, headers=master)  # noqa: E731
    r = passa(12 * 3600)
    assert r.status_code == 200 and r.json()["personaggi"][0]["pronte"] == []
    r = passa(12 * 3600)
    assert r.json()["personaggi"][0]["pronte"] == ["All In"]
    assert [x for x in scheda(client, p1)["combat"]["cooldowns"] if x.get("lunga")] == []
    assert client.post("/api/characters/1/abilita", json={"istanza_id": all_in["id"]}, headers=p1).status_code == 200
    with SessionLocal() as db:
        riga = db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == all_in["abilita_id"]))
        assert (riga.secondi, riga.lunga, riga.usi) == (86400, True, 1)   # D96: l'uso che l'ha fatta partire


def test_a_long_cooldown_goes_through_a_fight_and_stays_on_the_character(client, master):
    lento = M(EFF("danno", F("fissa", tipo="fisico", min=1)), tipo="skill", mp=0, tiro_colpire=False,
              cooldown={"valore": 2, "unita": "mesi"})
    aid = nuova(client, master, "skill", "Colpo Raro", mech=lento)
    iid = dai(client, master, aid)["id"]

    def riga(db):  # D86: la ricarica è del personaggio e dell'abilità, non dell'istanza
        return db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == aid))
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": f"ist:{iid}",
                                                              "bersagli": ["n1"], "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    assert sc["state"]["combattenti"]["p1"]["ricarica_lunga"] == {f"voce:{aid}": 60 * 86400}
    with SessionLocal() as db:                                         # chi salva lo scontro l'ha riportata sul personaggio
        assert (riga(db).secondi, riga(db).lunga) == (60 * 86400, True)
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": f"ist:{iid}",
                                                              "bersagli": ["n1"], "forza": True}, headers=master)
    assert r.status_code == 422 and "manca ancora 2 mesi" in r.json()["detail"]
    # una ricarica finita durante lo scontro sparisce dal personaggio; una che lo scontro non conosce non si tocca
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        RIC.dallo_scontro(db, pg, {})
        assert riga(db) is not None
        RIC.dallo_scontro(db, pg, {aid: 0})
        assert riga(db) is None
        db.rollback()
    # fuori dallo scontro la ricarica c'è ancora: per abilità, non per nome
    [cd] = [x for x in scheda(client, master)["combat"]["cooldowns"] if x.get("abilita_id") == aid]
    assert (cd["lunga"], cd["secondi"]) == (True, 60 * 86400)
    assert "manca ancora 2 mesi" in client.post("/api/characters/1/abilita", json={"istanza_id": iid}, headers=master).json()["detail"]
    # un nuovo scontro la trova: entra nello stato del motore dalla riga del personaggio
    assert client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master).status_code == 200
    sc2 = start(client, master, pg_ids=(1,))
    assert sc2["state"]["combattenti"]["p1"]["ricarica_lunga"] == {f"voce:{aid}": 60 * 86400}
    # togliere l'abilità non toglie la ricarica: resta al personaggio (D86, scelta 1518), ma non si mostra più
    assert client.delete(f"{API}/istanze/{iid}", headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Ricarica)) == 1
    assert [x for x in scheda(client, master)["combat"]["cooldowns"] if x.get("abilita_id") == aid] == []


def test_the_cooldown_service_is_the_only_writer_and_works_for_npcs(client, master):
    from test_passo7b import npc_id
    aid = nuova(client, master, "skill", "Spada")
    dai(client, master, aid, tipo="npc", pid=npc_id())
    with SessionLocal() as db:
        from app.models import Npc
        png = db.get(Npc, npc_id())
        assert RIC.usa(db, png, aid, None) is False and RIC.usa(db, png, aid, {"valore": 0, "unita": "anni"}) is False
        assert RIC.usa(db, png, aid, {"valore": 2, "unita": "anni"}) is True
        assert RIC.di(db, png) == [{"abilita_id": aid, "name": "Spada", "turns": 2 * 365 * 14400, "secondi": 2 * 365 * 86400, "lunga": True, "usi": 1}]
        assert RIC.passa(db, png, 365 * 86400) == [] and RIC.per_motore(db, png) == ({}, {aid: 365 * 86400.0}, {aid: 1})
        RIC.azzera_turni(db, png)                                        # una ricarica lunga non è «a turni»
        assert RIC.passa(db, png, 365 * 86400) == ["Spada"] and RIC.di(db, png) == []
        RIC.usa(db, png, aid, {"valore": 3, "unita": "turni"})
        RIC.azzera_turni(db, png)
        assert RIC.di(db, png) == []
        db.rollback()


# ================================================================ la revisione 0022

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0022").module


def test_revision_constants_equal_the_app_seed(client, master):
    rev = revisione()
    seme = next(s for s in AB.SEED_MIRACOLI if s["nome"] == rev.SEED_CURA["nome"])
    assert {k: seme[k] for k in rev.SEED_CURA} == rev.SEED_CURA and seme["dio"] == rev.CHIAVE_DIO_CURA
    assert (rev.TURNO_SECONDI, rev.POTENZA_C) == (rules.TURNO_SECONDI, rules.POTENZA_C)
    assert rev.RICARICA_ALL_IN == titoli.SEED_RICARICA_ALL_IN and rev.NOME_ALL_IN == titoli.SEED["attiva"]["nome"]
    with SessionLocal() as db:  # la meccanica che la revisione scrive è quella che il catalogo salva
        assert AB.mech_da_nomi(db, seme["mech"], "miracolo") == rev.mech_cura() == AB.per_nome(db, "miracolo", "Cura").mech


def test_revision_0022_back_and_forth(client, master):
    rev = revisione()
    spada = nuova(client, master, "skill", "Spada", mech={**FENDENTE, "cooldown": {"valore": 2, "unita": "turni"}})
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    s1 = dai(client, master, spada, grado=10)["id"]
    i1 = dai(client, master, iaido, grado=2)["id"]
    particolare(client, master, s1, "specializzazioni", BONUS)
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=3, pct=20)
    usa(client, master, s2)                                              # un uso, e la ricarica a turni dell'abilità
    with SessionLocal() as db:
        RIC.imposta(db, db.get(Character, 1), iaido, 86400, lunga=True)  # una ricarica lunga
        uso_id = db.scalar(select(UsoAbilita.id))
        cura_id = AB.per_nome(db, "miracolo", "Cura").voce_id
        all_in_id = AB.per_nome(db, "attiva", "All In").voce_id
        db.commit()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    assert "ricarica" not in set(inspect(engine).get_table_names())
    assert "potenza_c" not in {c["name"] for c in inspect(engine).get_columns("abilita")}
    assert {rev.UQ_PG, rev.UQ_NPC} <= {u["name"] for u in inspect(engine).get_unique_constraints("pg_abilita")}
    with engine.begin() as conn:
        t = {n: Table(n, MetaData(), autoload_with=conn) for n in ("pg_abilita", "particolarita", "uso_abilita", "uso_nodo",
                                                                   "abilita", "characters")}
        pa = t["pg_abilita"]
        # resta l'istanza più vecchia, con i cicli e gli usi di tutte e il grado di quella che si stava riapprendendo
        assert conn.execute(select(pa.c.id, pa.c.grado, pa.c.pct, pa.c.cicli_chiusi, pa.c.usi)
                            .where(pa.c.pg_id == 1, pa.c.abilita_id == spada)).all() == [(s1, 3, 20.0, 1, 1)]
        assert conn.scalar(select(pa.c.parent_id).where(pa.c.id == i1)) == s1
        assert conn.scalars(select(t["particolarita"].c.istanza_id)).all() == [s1]
        assert conn.scalar(select(t["uso_abilita"].c.istanza_id).where(t["uso_abilita"].c.id == uso_id)) == s1
        assert conn.execute(select(t["uso_nodo"].c.uso_id, t["uso_nodo"].c.istanza_id)).all() == [(uso_id, s1)]
        # le ricariche tornano sulla plancia, in turni, sull'istanza più vecchia di ogni abilità (revisione 0025)
        cds = [x for x in conn.scalar(select(t["characters"].c.combat).where(t["characters"].c.id == 1))["cooldowns"]
               if "istanza_id" in x]
        assert cds == [{"name": "Spada", "turns": 2, "istanza_id": s1}, {"name": "Spada: Iaido", "turns": 14400, "istanza_id": i1}]
        ab = t["abilita"]
        assert conn.scalar(select(ab.c.mech).where(ab.c.voce_id == all_in_id))["cooldown"] == {"valore": 0, "unita": "turni"}
        assert conn.scalar(select(ab.c.potenza_a).where(ab.c.voce_id == cura_id)) == 50  # «Cura» resta nel catalogo
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert (AB.per_id(db, cura_id).potenza_c, AB.per_id(db, cura_id).mech) == (1.0, rev.mech_cura())
        assert AB.per_id(db, all_in_id).mech["cooldown"] == rev.RICARICA_ALL_IN
        # le ricariche della plancia sono di nuovo righe, per abilità (D86); quella lunga è tornata come turni (si è perso «lunga»)
        assert [(r.pg_id, r.abilita_id, r.secondi, r.lunga) for r in db.scalars(select(Ricarica).order_by(Ricarica.abilita_id))] == \
            [(1, spada, 12.0, False), (1, iaido, 86400.0, False)]
        # la 0058 toglie dalla plancia i promemoria scritti a mano (D59): nessuno rimane, nemmeno per istanza
        assert not any("istanza_id" in x for x in db.get(Character, 1).combat.get("cooldowns") or [])
        quante = [db.scalar(select(func.count()).select_from(x)) for x in (Abilita, PgAbilita, Ricarica)]
    engine.dispose()
    with engine.begin() as conn:  # rieseguita, la trasformazione non aggiunge e non cambia nulla
        assert rev.potenza_per_grado(conn) == 0 and rev.cura(conn) is None
        assert rev.all_in(conn, rev.RICARICA_ALL_IN, {"valore": 0, "unita": "turni"}) is False
        # (le ricariche dalla plancia non si rieseguono qui: dalla revisione 0025 `ricarica` ha un'altra chiave, D86)
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(x)) for x in (Abilita, PgAbilita, Ricarica)] == quante
    # il programma funziona: si torna ai fondamentali di nuovo
    assert nodo(riapprendi(client, master, s1))["grado"] == 1


def test_revision_0022_does_not_touch_a_cooldown_the_master_changed(client, master):
    rev = revisione()
    with SessionLocal() as db:
        all_in = AB.per_nome(db, "attiva", "All In")
        AB.modifica(db, all_in.voce_id, mech={**all_in.mech, "cooldown": {"valore": 3, "unita": "ore"}})
        db.commit()
    engine.dispose()
    with engine.begin() as conn:
        assert rev.all_in(conn, rev.RICARICA_ALL_IN, {"valore": 0, "unita": "turni"}) is False   # in avanti
        assert rev.all_in(conn, {"valore": 0, "unita": "turni"}, rev.RICARICA_ALL_IN) is False   # e indietro
    with SessionLocal() as db:
        assert AB.per_nome(db, "attiva", "All In").mech["cooldown"] == {"valore": 3, "unita": "ore"}


def test_revision_0022_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert "ricarica" in set(inspect(c).get_table_names())
        assert {u["name"] for u in inspect(c).get_unique_constraints("pg_abilita")} == {"uq_pg_abilita_id_pg_id", "uq_pg_abilita_id_npc_id"}
        assert {"ck_abilita_potenza", "ck_abilita_potenza_c"} <= {x["name"] for x in inspect(c).get_check_constraints("abilita")}
        # la chiave di `ricarica` è quella di D86 (revisione 0025): portatore e abilità
        assert {f["name"] for f in inspect(c).get_foreign_keys("ricarica")} == \
            {"fk_ricarica_pg_id_characters", "fk_ricarica_npc_id_npcs", "fk_ricarica_abilita_id_abilita"}
        ab, v, d = (Table(n, MetaData(), autoload_with=c) for n in ("abilita", "voce", "dio"))
        # gli dei nascono con le revisioni: «Cura» c'è già, di Luxor
        assert c.execute(select(v.c.nome, d.c.chiave, ab.c.potenza_c).join(ab, ab.c.voce_id == v.c.id)
                         .join(d, d.c.voce_id == ab.c.dio_id).where(ab.c.sottotipo == "miracolo")).all() == [("Cura", "luxor", 1.0)]
    assert verifica(eng) == []
    with eng.connect() as c:
        command.downgrade(_config(c), revisione().down_revision)
    with eng.connect() as c:
        assert "ricarica" not in set(inspect(c).get_table_names())
    eng.dispose()


def test_revision_0022_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0022_istanze_e_formule.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
