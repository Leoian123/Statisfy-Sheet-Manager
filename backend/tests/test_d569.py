"""D569, D573: la frontiera va solo avanti. Chi rientra nella conta ed è indietro riparte da lì, vivendo riposando il tempo
che gli manca, solo sulla sua scheda. «Annulla», la sola eccezione, è provato in test_presenti.py (D469)."""
from app.db import SessionLocal
from app.models import ContattoTempo, Npc, TempoVissuto, UsoAbilita
from test_dopo_blocchi_3_4 import _nuovo_pg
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


def test_d573_un_pg_nuovo_nasce_alla_frontiera_se_e_avanti_all_orologio(client, master, p2):
    passa(client, master, 2 * GIORNO, tutti(client, master), orologio=False)
    pid = _nuovo_pg(client, p2, "Alba", "Guerriero")["id"]
    q = quadro(client, master)
    assert q["orologio"]["ora"] == T0
    assert ora_di(q, pid) == q["frontiera"]["ora"] == T0 + 2 * GIORNO


def test_d573_con_la_frontiera_indietro_un_pg_nuovo_nasce_all_ora_del_mondo(client, master, p2):
    passa(client, master, GIORNO, [x for x in tutti(client, master) if x != CORAX])
    pid = _nuovo_pg(client, p2, "Alba", "Guerriero")["id"]
    q = quadro(client, master)
    assert ora_di(q, pid) == q["orologio"]["ora"] == T0 + GIORNO and q["frontiera"]["ora"] == T0


def test_d573_finito_l_evento_chi_non_partecipava_conta_dal_suo_presente(client, master):
    ev = _ok(client.post("/api/inneschi", json={"azione": "evento", "proprietario": {"tipo": "mondo"},
                                                "testo": "Il torneo", "prossima_ora": T0, "durata_s": 3 * GIORNO},
                         headers=master), 201)
    altri = [x for x in tutti(client, master) if x != KELVIN]
    _ok(client.put(f"{P}/eventi/{ev['id']}/partecipanti", json={"pg_ids": altri}, headers=master))
    passa(client, master, 5 * GIORNO, altri, orologio=False)
    assert quadro(client, master)["frontiera"]["ora"] == T0 + 5 * GIORNO  # Kelvin è fuori: indaga durante il torneo
    passa(client, master, 3 * GIORNO, [KELVIN], orologio=False)  # vive la fine del torneo
    q = quadro(client, master)
    assert ora_di(q, KELVIN) == q["frontiera"]["ora"] == T0 + 3 * GIORNO  # i giorni che gli mancano li gioca
