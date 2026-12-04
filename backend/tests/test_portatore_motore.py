"""Il nucleo del motore (app/portatore_motore.py; docs/migrazione/NUCLEO_MOTORE.md, D224, D226, D227): un portatore
dentro e fuori dal motore puro, senza HTTP. `carica` porta tutto ciò che il portatore ha, `salva` riscrive solo ciò che
lo stato ha cambiato rispetto alla foto, con gli scrittori unici che esistono già."""
from contextlib import contextmanager

import pytest
from sqlalchemy import event, select

from app import creature, ricariche, risorse
from app import engine as E
from app import portatore_motore as PM
from app import status as ST
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, Npc, OggettoIstanza, PassivaSpesa, Ricarica, StatusIstanza
from app.serialize import bearer_input
from test_d112_e import vincolata
from test_d113_d import passiva_con
from test_pacchetto_d import _a_kelvin
from test_passo7b import dai, nuova
from test_status import sid

pytestmark = pytest.mark.usefixtures("senza_esempi")

COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False,
          cooldown={"valore": 2, "unita": "turni"})
LUNGO = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False,
          cooldown={"valore": 1, "unita": "ore"})


@contextmanager
def _scritture(db):
    """Le istruzioni SQL che scrivono (INSERT, UPDATE, DELETE) mandate al database mentre il blocco gira, compreso il
    flush finale: ciò che la sessione aveva in sospeso prima si scrive prima di entrare."""
    db.flush()
    scritte: list[str] = []

    def conta(conn, cursor, sql, params, context, executemany):
        if sql.lstrip().split(None, 1)[0].upper() in ("INSERT", "UPDATE", "DELETE"):
            scritte.append(sql)
    event.listen(engine, "before_cursor_execute", conta)
    try:
        yield scritte
        db.flush()
    finally:
        event.remove(engine, "before_cursor_execute", conta)


def _esemplare(db) -> CreaturaIstanza:
    c = creature.trova_o_crea(db, "Lupo grigio")
    e = creature.nuovo_esemplare(db, c, livello=5)
    risorse.scrivi_esemplare(db, e, {risorse.codici(db)["HP"]: 80}, {risorse.codici(db)["HP"]: 100})
    db.flush()
    return e


def _hp(state, cid) -> float:
    return state["combattenti"][cid]["hp"]


def test_carica_then_salva_without_changes_writes_nothing(client, master):
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        with _scritture(db) as scritte:
            state = PM.stato(db, [cb])
            PM.salva(db, state, [c])
        assert scritte == []


def test_pg_png_and_creature_have_the_same_keys_except_what_they_lack(client, master):
    """Nessun ramo per tipo: la forma del combattente è la stessa; un esemplare non ha statistiche della scheda
    (D205); ha abilità e ricariche (D400)."""
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        png = db.scalar(select(Npc).order_by(Npc.id))
        e = _esemplare(db)
        a, _ = PM.carica(db, pg, cid="a")
        b, _ = PM.carica(db, png, cid="b")
        k, ck = PM.carica(db, e, cid="k")
        comuni = {"id", "nome", "lato", "vivo", "hp", "hp_max", "mp", "sp", "stat", "status", "abilita", "portatore",
                  "posizione", "tetti", "contatori", "cooldown"}
        for cb in (a, b, k):
            assert comuni <= set(cb)
        assert a["portatore"] == {"pg_id": 1} and b["portatore"] == {"npc_id": png.id} \
            and k["portatore"] == {"creatura_id": e.id}
        assert k["hp"] == 80 and k["hp_max"] == 100
        assert "ricarica_lunga" in a and "ricarica_lunga" in k  # D400: un esemplare ha le sue ricariche
        assert ck.foto["risorse"]


def test_only_changed_resources_are_written_and_outside_changes_survive(client, master):
    """Solo le differenze dalla foto: gli MP cambiati fuori mentre lo stato era aperto non si sovrascrivono."""
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        state = PM.stato(db, [cb])
        mp_prima = cb["mp"]
        risorse.scrivi(pg, {"mp": 1}, bearer_input(pg))  # fuori, a stato aperto
        cb["hp"] = cb["hp"] - 7
        PM.salva(db, state, [c])
        db.flush()
        val = bearer_input(pg)
        from app import rules
        assert rules.resource_values(val)["mp"] == 1 and mp_prima != 1
        assert rules.resource_values(val)["hp"] == cb["hp"]


def test_the_maximum_of_a_creature_is_written(client, master):
    with SessionLocal() as db:
        e = _esemplare(db)
        cb, c = PM.carica(db, e, cid="k")
        state = PM.stato(db, [cb])
        cb["hp_max"], cb["hp"] = 150, 120
        PM.salva(db, state, [c])
        db.flush()
        hp = risorse.codici(db)["HP"]
        r = next(x for x in risorse._righe(db, e) if x.risorsa_id == hp)
        assert (r.attuale, r.massimo) == (120, 150)


def test_status_apply_remove_and_traits_never_become_rows(client, master):
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        state = PM.stato(db, [cb])
        ctx = E.Ctx(state, None, None)
        E.add_status(ctx, cb, cb, sid("Veleno"), 1, valore=5, durata_s=60)
        PM.salva(db, state, [c])
        righe = list(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)))
        assert [r.status_id for r in righe] == [sid("Veleno")]
        E.remove_status(cb, lambda x: x.get("status_id") == sid("Veleno"))
        PM.salva(db, state, [c])
        assert not list(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)))
        cb["status"].append({**SI._tratto_per_motore(state["catalogo_status"], {
            "status_id": sid("Veleno"), "stack": 1, "valore": 1, "fonte_id": None, "concessione_id": 999})})
        PM.salva(db, state, [c])
        assert not list(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)))


def test_the_spent_shield_is_read_and_written(client, master):
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 1, "unita": "ore"})
    _a_kelvin(client, master, "Protetto", vincolata(barriera, 100))
    with SessionLocal() as db:
        ricariche.scrivi_spese(db, db.get(Character, 1), {barriera: 30})
        db.commit()
    with SessionLocal() as db:
        cb, c = PM.carica(db, db.get(Character, 1), cid="a")
        state = PM.stato(db, [cb])
        k = next(E.chiave_uso(a) for a in cb["abilita"] if a.get("abilita_id") == barriera)
        assert cb["passive_spese"][k] == {"scudo": 30}
        cb["passive_spese"][k] = {"scudo": 55}
        PM.salva(db, state, [c])
        r = db.scalar(select(PassivaSpesa).where(PassivaSpesa.pg_id == 1, PassivaSpesa.abilita_id == barriera))
        assert r.scudo == 55


def test_counted_uses_start_the_recharge_once_per_use(client, master):
    """Risposta tecnica 7: la ricarica si scrive dagli usi contati, con `ricariche.usa` (la regola unica)."""
    colpo = nuova(client, master, "skill", "Colpo secco", mech=COLPO)
    dai(client, master, colpo)
    with SessionLocal() as db:
        cb, c = PM.carica(db, db.get(Character, 1), cid="a")
        state = PM.stato(db, [cb, E.combatant("z", "Bersaglio", "nemici", 1000)])
        ab = next(a for a in cb["abilita"] if a.get("abilita_id") == colpo)
        E.act(state, {"attore": "a", "abilita": E.kid(ab), "bersagli": ["z"], "forza": True})
        PM.salva(db, state, [c])
        r = db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == colpo))
        assert r is not None and r.secondi == 12 and not r.lunga  # 2 turni, non 3 (il turno in più del motore)
        PM.salva(db, state, [c])  # un secondo salva non conta di nuovo lo stesso uso
        assert db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == colpo)).usi == 1


def test_time_passed_in_the_state_scales_the_recharge_and_outside_changes_are_kept(client, master):
    """D226: una ricarica lunga che scorre nello stato si scrive; una a turni scala di 6 secondi per turno; una
    cambiata fuori a stato aperto e non toccata dallo stato resta com'è."""
    colpo = nuova(client, master, "skill", "Colpo secco", mech=COLPO)
    lungo = nuova(client, master, "skill", "Colpo lungo", mech=LUNGO)
    dai(client, master, colpo)
    dai(client, master, lungo)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        ricariche.imposta(db, pg, colpo, 18)
        ricariche.imposta(db, pg, lungo, 3600, lunga=True, usi=1)
        db.commit()
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        state = PM.stato(db, [cb])
        ku_c = next(E.chiave_uso(a) for a in cb["abilita"] if a.get("abilita_id") == colpo)
        ku_l = next(E.chiave_uso(a) for a in cb["abilita"] if a.get("abilita_id") == lungo)
        assert cb["cooldown"][ku_c] == 3 and cb["ricarica_lunga"][ku_l] == 3600
        cb["cooldown"][ku_c] = 2
        PM.salva(db, state, [c])
        assert db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == colpo)).secondi == 12
        ricariche.imposta(db, pg, lungo, 100, lunga=True, usi=1)  # fuori: il tempo è passato
        cb["cooldown"][ku_c] = 1
        PM.salva(db, state, [c])
        assert db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == lungo)).secondi == 100
        cb["ricarica_lunga"][ku_l] = 3594
        PM.salva(db, state, [c])
        assert db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == lungo)).secondi == 3594


def test_rileggi_brings_in_what_changed_outside(client, master):
    """D226: le tabelle sono la verità; dentro uno stato aperto si rilegge ciò che è cambiato fuori."""
    colpo = nuova(client, master, "skill", "Colpo secco", mech=COLPO)
    dai(client, master, colpo)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        state = PM.stato(db, [cb])
        ricariche.imposta(db, pg, colpo, 12)
        risorse.scrivi(pg, {"hp": 5}, bearer_input(pg))
        SI.applica(db, pg, sid("Veleno"), durata_s=30)
        PM.rileggi(db, state, c)
        ku = next(E.chiave_uso(a) for a in cb["abilita"] if a.get("abilita_id") == colpo)
        assert cb["cooldown"][ku] == 2 and cb["hp"] == 5
        assert [s["status_id"] for s in cb["status"]] == [sid("Veleno")]
        with _scritture(db) as scritte:
            PM.salva(db, state, [c])
        assert scritte == []


def test_fuori_carries_only_passives_and_stays_alive_at_zero(client, master):
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        risorse.scrivi(pg, {"hp": 0}, bearer_input(pg))
        cb, _ = PM.carica(db, pg, cid="x", pezzi=PM.FUORI)
        assert cb["vivo"] and all(a.get("tipo_abilita") == "passiva" for a in cb["abilita"])
        cb2, _ = PM.carica(db, pg, cid="y")
        assert not cb2["vivo"] and any(a.get("base") for a in cb2["abilita"])


def test_a_status_maintained_by_one_bearer_on_another_records_its_origin(client, master):
    """D124: due portatori nello stesso stato; lo status che uno mantiene sull'altro ricorda chi lo mantiene."""
    with SessionLocal() as db:
        a, ca = PM.carica(db, db.get(Character, 1), cid="a")
        b, cbb = PM.carica(db, db.get(Character, 2), cid="b")
        state = PM.stato(db, [a, b])
        E.add_status(E.Ctx(state, None, None), a, b, sid("Veleno"), 1, valore=5, finche_origine=True)
        PM.salva(db, state, [ca, cbb])
        r = db.scalar(select(StatusIstanza).where(StatusIstanza.pg_id == 2))
        assert r is not None and r.finche_origine and r.usata_da_pg_id == 1


def test_a_combatant_without_bearer_is_ignored(client, master):
    with SessionLocal() as db:
        a, ca = PM.carica(db, db.get(Character, 1), cid="a")
        evocato = E.combatant("e1", "Spirito", "alleati", 50)
        state = PM.stato(db, [a, evocato])
        E.add_status(E.Ctx(state, None, None), a, evocato, sid("Veleno"), 1, valore=5, durata_s=30)
        PM.salva(db, state, [ca])
        assert not list(db.scalars(select(StatusIstanza)))
        assert [c.cid for c in PM.caricati_di(db, state)] == ["a"]


def test_a_position_changed_in_the_state_goes_back_to_the_board(client, master):
    """D227: la posizione cambiata dal motore torna sulla plancia, con una riga nel registro."""
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        cb, c = PM.carica(db, pg, cid="a")
        state = PM.stato(db, [cb])
        cb["posizione"] = "Lunga distanza"
        PM.salva(db, state, [c])
        assert pg.combat["position"] == "Lunga distanza"
        assert "Posizione: Lunga distanza." in str(pg.combat["log"])


def test_undo_snapshot_restores_recharges_and_items(client, master):
    """D228: la foto delle tabelle che lo stato non tiene (ricariche, scudo speso, copie e cariche degli oggetti)
    torna com'era."""
    from test_oggetti_a import dai as dai_oggetto, nuovo
    colpo = nuova(client, master, "skill", "Colpo secco", mech=COLPO)
    dai(client, master, colpo)
    iid = dai_oggetto(client, master, nuovo(client, master, nome="Pozione", impilabile=True)["id"], "pg", 1, 3)["ids"][0]
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        ricariche.scrivi_spese(db, pg, {colpo: 30})
        _, c = PM.carica(db, pg, cid="a")
        foto = PM.fotografa_tabelle(db, [c])
        # l'azione da annullare: una ricarica partita, una copia bevuta, cariche spese, altro scudo assorbito
        ricariche.imposta(db, pg, colpo, 3600, lunga=True)
        copia = db.get(OggettoIstanza, iid)
        copia.quantita, copia.cariche_spese, copia.ricarica_s = 2, 1, 50
        ricariche.scrivi_spese(db, pg, {colpo: 70})
        PM.ripristina_tabelle(db, foto)
        db.flush()
        assert db.scalar(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == colpo)) is None
        copia = db.get(OggettoIstanza, iid)
        assert (copia.quantita, copia.cariche_spese, copia.ricarica_s) == (3, 0, None)
        assert ricariche.spese(db, pg) == {colpo: 30}
