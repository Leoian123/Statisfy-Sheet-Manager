"""D527: le risposte alle ipotesi di DA_RIVEDERE."""
import pytest

from app import engine, modificatori, portatore_motore, regni, ricompense, risorse, rules, serialize, tempo
from app import status as ST
from app.db import SessionLocal
from app.models import Character, MisuraModificatore, Possedimento, Regno, Voce
from sqlalchemy import select


def test_il_bonus_exp_moltiplica_l_exp(client, master):
    with SessionLocal() as db:
        c = db.get(Character, 1)
        d = next(x for x in rules.derived(serialize.rules_input(c)) if x["key"] == modificatori.SEED_DERIVATA_EXP)
        assert d["value"] > 0
        assert ricompense.con_bonus(c, 10) == pytest.approx(10 * (1 + d["value"] / 100))
        assert ricompense.con_bonus(c, 0) == 0


def test_un_morto_non_rigenera(client, master):
    with SessionLocal() as db:
        c = db.get(Character, 1)
        ctx = risorse.contesto_riposo(db)["id"]
        ri = serialize.bearer_input(c)
        risorse.scrivi(c, {"hp": 0}, ri)
        db.flush()
        c.death = {"lost": 0}
        assert portatore_motore.morto(c)
        [e] = tempo.avanza_tempo(db, [c], 36000, ctx)
        assert rules.num(rules.resource_values(serialize.bearer_input(c)).get("hp")) == 0 and e["rigenerazione"] == {}
        c.death = None  # solo a terra, il Master non l'ha segnato morto: rigenera come sempre
        ri = serialize.bearer_input(c)
        risorse.scrivi(c, {"hp": 0}, ri)
        db.flush()
        tempo.avanza_tempo(db, [c], 36000, ctx)
        assert rules.num(rules.resource_values(serialize.bearer_input(c)).get("hp")) > 0
        db.rollback()
    cb = {"morto": True, "risorse": {"1": {"regen": {"quanto": 5, "ogni": 6}}}}
    assert engine.rigenera(cb, 6) == []


@pytest.mark.parametrize("origine,atteso", [({}, (3600, False)), ({"veicolo": "master"}, (3600, False)),
                                            ({"usata_da": {"npc_id": 1}}, (None, True))])
def test_mantenuto_senza_origine_prende_la_durata_suggerita(origine, atteso):
    tab = {"def": {"1": {"id": 1, "nome": "A", "alla_scadenza": {"status_id": 2, "finche_origine": True}},
                    "2": {"id": 2, "nome": "B", "durata_suggerita_s": 3600}}}
    [x] = ST.alla_scadenza(tab, [{"status_id": 1, "oltre": 0, **origine}])
    assert (x["secondi"], x["finche_origine"]) == atteso


def test_un_tipo_di_possedimento_modifica_il_dominio(client, master):
    with SessionLocal() as db:
        r = db.scalar(select(Regno).where(Regno.voce_id.in_(select(Possedimento.regno_id))))
        propri = list(db.scalars(select(Possedimento).where(Possedimento.regno_id == r.voce_id)))
        misura = db.scalar(select(Voce).where(Voce.tipo == "misura"))

        def valore():
            return next((s["valore"] for s in regni.dominio_api(db, "regno", r.voce_id)["statistiche"]
                         if s["misura_id"] == misura.id), 0)
        prima = valore()
        n = sum(1 for p in propri if p.tipo_id == propri[0].tipo_id)
        db.add(MisuraModificatore(fonte_id=propri[0].tipo_id, misura_id=misura.id, tipo="somma", valore=7.0))
        db.flush()
        assert valore() >= prima + 7 * n  # una volta per possedimento; gli aumenti percentuali del governo si sommano
        db.rollback()


def test_usando_una_sfera_vale_per_chi_lancia_con_un_suo_nodo():
    ab = {"id": 9, "nome": "Dardo", "abilita_id": 40, "usi_ricarica": {"mods": [
        {"tipo": "somma", "valore": 1, "effetto": "permanente", "ordine": ["", 0], "bersaglio_tipo": "usi_ricarica",
         "abilita_id": 40, "condizione": {"abilita_id": 77, "nome": "Vis"}}]}}
    c = {"id": "pg:1", "status": [], "modificatori": []}
    assert engine.usi_per_ricarica(None, c, ab) == 1
    assert engine.usi_per_ricarica(None, c, engine.con_uso(ab, {"attivi": [40, 77]})) == 2
