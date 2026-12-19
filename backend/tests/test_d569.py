"""D569: la frontiera va solo avanti. Chi rientra nella conta ed è indietro riparte da lì, vivendo riposando il tempo
che gli manca, solo sulla sua scheda. «Annulla», la sola eccezione, è provato in test_presenti.py (D469)."""
from app.db import SessionLocal
from app.models import ContattoTempo, Npc, TempoVissuto, UsoAbilita
from test_presenti import CORAX, GIORNO, KELVIN, P, T0, _ok, ora_di, passa, quadro, tutti


def _conta(client, master, pg, si, code=200):
    return _ok(client.put(f"{P}/{pg}/conta", json={"in_conta": si}, headers=master), code)


def _mondo() -> tuple:
    with SessionLocal() as db:
        return (db.query(UsoAbilita).count(), db.query(ContattoTempo).count(),
                sorted((r.portatore_id, r.ora) for r in db.query(TempoVissuto) if r.pg_id is None),
                sorted((n.id, n.si_trova_id) for n in db.query(Npc)))


def test_d569_chi_rientra_riparte_dalla_frontiera_e_il_mondo_resta(client, master):
    _conta(client, master, CORAX, False)
    passa(client, master, 6 * GIORNO, [x for x in tutti(client, master) if x != CORAX])
    prima, orologio = _mondo(), quadro(client, master)["orologio"]["ora"]
    q = _conta(client, master, CORAX, True)
    assert ora_di(q, CORAX) == q["frontiera"]["ora"] == T0 + 6 * GIORNO
    assert q["orologio"]["ora"] == orologio and _mondo() == prima


def test_d569_chi_e_avanti_o_conta_gia_resta_al_suo_presente(client, master):
    _conta(client, master, KELVIN, False)
    passa(client, master, GIORNO, [KELVIN])
    q = _conta(client, master, KELVIN, True)
    assert ora_di(q, KELVIN) == T0 + GIORNO and q["frontiera"]["ora"] == T0
    # chi è indietro ma non è mai uscito dalla conta può ancora giocare i suoi giorni (D541)
    q = _conta(client, master, CORAX, True)
    assert ora_di(q, CORAX) == T0


def test_d569_un_pg_fermo_si_sblocca_prima(client, master):
    _conta(client, master, CORAX, False)
    _ok(client.put(f"{P}/{CORAX}/fermo", json={"fermo": True}, headers=master))
    passa(client, master, GIORNO, [x for x in tutti(client, master) if x != CORAX])
    _conta(client, master, CORAX, True, 409)
    x = next(x for x in quadro(client, master)["presenti"] if x["id"] == CORAX)
    assert not x["in_conta"] and x["ora"] == T0
