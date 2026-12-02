"""Lo scontro strutturato sopra il nucleo (D224): una sola ricarica dentro e fuori (D226), la posizione cambiata da
un'abilità torna sulla plancia (D227), «Annulla» riporta tutto (D228), i PNG entrano come ogni entità."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita

from app import ricariche
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Npc, OggettoIstanza, Ricarica
from test_oggetti_a import dai as dai_oggetto, nuovo
from test_oggetti_b import BERE, comportamenti
from test_passo7b import nuova

pytestmark = pytest.mark.usefixtures("senza_esempi")

COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False,
          cooldown={"valore": 2, "unita": "turni"})
LUNGO = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False,
          cooldown={"valore": 1, "unita": "ore"})
SPINTA = M(EFF("sposta", modo="spingi"), tipo="skill", mp=0, tiro_colpire=False)


def chiave(client, master, nome, mech, pid=1) -> dict:
    return dai_abilita(client, master, pid, nome, mech, grado=3)


def avvia(client, master, **corpo) -> dict:
    r = client.post("/api/scontri", json={"pg_ids": [1], "creature": [{"name": "Troll", "level": 90, "rarity": "Raro"}],
                                          **corpo}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def nemico(sc) -> str:
    return next(k for k, c in sc["state"]["combattenti"].items() if c["lato"] == "nemici")


def agisci(client, master, sc, abilita, bersagli, atteso=200) -> dict:
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": abilita,
                                                             "bersagli": bersagli, "forza": True}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def riga(aid, pg=1) -> Ricarica | None:
    with SessionLocal() as db:
        return db.scalar(select(Ricarica).where(Ricarica.pg_id == pg, Ricarica.abilita_id == aid))


def test_d226_a_recharge_started_on_the_board_blocks_the_open_fight(client, master):
    """D226: la ricarica è una sola. Partita dalla plancia a scontro aperto, lo scontro la rilegge alla sua azione."""
    k = chiave(client, master, "Colpo secco", COLPO)
    sc = avvia(client, master)
    r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": k["chiave"],
                                        "bersagli": [{"tipo": "voce", "nome": "Golem"}], "modo": "applica"}, headers=master)
    assert r.status_code == 200, r.text
    assert riga(k["abilita_id"]).secondi == 12
    out = agisci(client, master, sc, k["chiave"], [nemico(sc)], atteso=422)
    assert "ricarica" in out["detail"]


def test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts(client, master):
    """D226: la ricarica partita nello scontro è subito sulla tabella; il tempo passato fuori a scontro aperto vale
    anche dentro (lo scontro non la riscrive con la sua copia)."""
    k = chiave(client, master, "Colpo lungo", LUNGO)
    c2 = chiave(client, master, "Colpo secco", M(EFF("danno", F("fissa", tipo="fisico", min=1)), tipo="skill", mp=0,
                                                   tiro_colpire=False))
    sc = avvia(client, master)
    sc = agisci(client, master, sc, k["chiave"], [nemico(sc)])
    r = riga(k["abilita_id"])
    assert r.lunga and r.secondi == 3600
    with SessionLocal() as db:  # fuori: il tempo è passato
        ricariche.imposta(db, db.get(Character, 1), k["abilita_id"], 100, lunga=True, usi=1)
        db.commit()
    sc = agisci(client, master, sc, c2["chiave"], [nemico(sc)])
    assert riga(k["abilita_id"]).secondi == 100
    from app import uso as USO
    assert sc["state"]["combattenti"]["p1"]["ricarica_lunga"][USO.chiave_uso(k["abilita_id"])] == 100


def test_d226_a_turn_recharge_scales_with_the_end_of_ones_turn_and_a_new_fight_keeps_it(client, master):
    """D226 e risposta tecnica 7: la ricarica a turni si scrive dall'uso (2 turni = 12 secondi) e scala di 6 secondi
    alla fine di ogni turno di chi l'ha usata (D229). Avviare un nuovo scontro non azzera le ricariche a turni (D230)."""
    k = chiave(client, master, "Colpo secco", COLPO)
    sc = avvia(client, master)
    sc = agisci(client, master, sc, k["chiave"], [nemico(sc)])
    assert riga(k["abilita_id"]).secondi == 12
    for _ in range(len(sc["state"]["ordine"])):  # un giro intero: finisce anche il turno di p1
        r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
        assert r.status_code == 200, r.text
        sc = r.json()
    assert riga(k["abilita_id"]).secondi == 6
    assert sc["state"]["combattenti"]["p1"]["cooldown"] == {f"voce:{k['abilita_id']}": 1}  # il motore conta come la tabella
    client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master)
    assert riga(k["abilita_id"]).secondi == 6  # resta al personaggio dopo lo scontro
    avvia(client, master)
    assert riga(k["abilita_id"]).secondi == 6  # D230: lo scontro nuovo la rilegge com'è


def test_d227_a_position_changed_by_an_ability_goes_back_to_the_board(client, master):
    k = chiave(client, master, "Spinta", SPINTA)
    r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": k["chiave"],
                                        "bersagli": [{"tipo": "pg", "id": 2, "lato": "nemico"}], "modo": "applica"},
                    headers=master)
    assert r.status_code == 200, r.text
    pg2 = client.get("/api/characters/2", headers=master).json()
    assert pg2["combat"]["position"] == "Media distanza"
    assert any("Posizione: Media distanza." in str(x) for x in pg2["combat"]["log"])


def test_d228_undo_gives_back_the_long_recharge_and_the_consumed_item(client, master):
    k = chiave(client, master, "Colpo lungo", LUNGO)
    bere = nuova(client, master, "attiva", "Bere la pozione", mech=BERE)
    oid = nuovo(client, master, nome="Pozione minore", impilabile=True)["id"]
    comportamenti(client, master, oid, uso={"abilita_id": bere, "consuma": True})
    iid = dai_oggetto(client, master, oid, "pg", 1, 2)["ids"][0]
    sc = avvia(client, master)
    sc = agisci(client, master, sc, k["chiave"], [nemico(sc)])
    assert riga(k["abilita_id"]) is not None
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    assert riga(k["abilita_id"]) is None  # la ricarica lunga partita con l'azione annullata non c'è più
    sc = agisci(client, master, sc, f"ogg:{iid}", ["p1"])
    with SessionLocal() as db:
        assert db.get(OggettoIstanza, iid).quantita == 1
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.get(OggettoIstanza, iid).quantita == 2  # la copia bevuta torna


def test_d224_a_png_enters_the_fight_and_is_hit(client, master):
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Brigante", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=40)
        db.commit()
        npc = n.id
    k = chiave(client, master, "Colpo secco", M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0,
                                                  tiro_colpire=False))
    sc = avvia(client, master, png=[{"id": npc, "lato": "nemici"}])
    assert sc["state"]["combattenti"][f"g{npc}"]["lato"] == "nemici"
    agisci(client, master, sc, k["chiave"], [f"g{npc}"])
    with SessionLocal() as db:
        assert [r.attuale for r in risorse._righe(db, db.get(Npc, npc))][0] < 40


def test_revision_0058_removes_the_old_board_duplicates_and_goes_back_and_forth(client, master, caplog):
    """Revisione 0058: dalla plancia si tolgono i promemoria delle ricariche e gli «effetti» scritti a mano prima del
    catalogo (inerti, D59: non si convertono), con il registro; tornando indietro non si rimette nulla; rieseguita non
    fa nulla."""
    import logging
    from alembic import command
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory
    from sqlalchemy.orm.attributes import flag_modified
    from app import config
    from app.db import engine
    from migrations.runner import _config, prepara, verifica
    rev = ScriptDirectory.from_config(_config()).get_revision("0058").module
    assert (rev.revision, rev.down_revision) == ("0058", "0057")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    with SessionLocal() as db:
        c = db.get(Character, 1)
        c.combat = {**(c.combat or {}), "cooldowns": [{"name": "Comando", "turns": 2}],
                    "effects": [{"name": "Emorragia", "turns": 2}]}
        flag_modified(c, "combat")
        db.commit()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0057")
    engine.dispose()
    # tornando indietro nulla cambia. Letto senza il modello dell'app: alla 0057 `characters` non ha ancora le colonne
    # dei regni (revisione 0067)
    import sqlalchemy as sa
    chars = sa.table("characters", sa.column("id", sa.Integer), sa.column("combat", sa.JSON))
    with engine.connect() as conn:
        assert conn.scalar(sa.select(chars.c.combat).where(chars.c.id == 1))["cooldowns"] == [{"name": "Comando", "turns": 2}]
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0057"
    assert "1 promemoria, 1 effetti" in caplog.text and verifica(engine) == []
    with SessionLocal() as db:
        combat = db.get(Character, 1).combat
        assert "cooldowns" not in combat and "effects" not in combat and "position" in combat
    with engine.connect() as conn:
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: nulla da togliere
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
