"""B3 della mappa A001 (docs/artefatti/A001_mappa_strutture_dati.md): il riepilogo di una meccanica (`mech_testo`)
mette i nomi del catalogo al posto dei riferimenti e poi rilegge la meccanica. Un nome del catalogo arriva a
`catalogo.NOME_MAX` caratteri: i campi che lo portano devono accettarlo, o il riepilogo esce vuoto senza avviso."""
from app import abilita as AB
from app import catalogo
from app import tipi_danno as TD
from app.mech_templates import E as EFF, M

LUNGO = "Dominio dal nome lunghissimo che serve a provare il riepilogo di una meccanica " + "x" * 30


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _abilita(client, h, nome, mech):
    ab = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": nome, "mech": mech}, headers=h), 201)
    return next(x for x in ab["abilita"] if x["id"] == ab["id"])


def test_b3_un_tipo_di_danno_dal_nome_lungo_resta_nel_riepilogo():
    # un dominio divino è un tipo di danno e si mostra con il suo nome intero (le sfere con il codice)
    assert 20 < len(LUNGO) <= catalogo.NOME_MAX
    tab = {"tipi_danno": TD.tabella(domini=[{"id": 9001, "nome": LUNGO, "catena": [9001]}])}
    mech = M(EFF("danno", {"base": "fissa", "min": 5, "tipo": TD.rif_voce(9001)}),
             EFF("stat_mod", lato="se", stat=TD.rif_voce(9001), valore=10), tipo="skill")
    testo = AB.descrivi(tab, mech)
    assert testo and testo.count(LUNGO) == 2


def test_b3_uno_status_dal_nome_lungo_resta_nel_riepilogo(client, master):
    nome = ("Status dal nome lunghissimo " + "y" * 120)[:catalogo.NOME_MAX]
    sid = _ok(client.post("/api/status", json={"nome": nome, "polarita": "cattivo"}, headers=master), 201)["id"]
    rif = TD.rif_voce(sid)
    a = _abilita(client, master, "Prova B3 status", M(
        EFF("danno", {"base": "fissa", "min": 5, "tipo": "fisico"},
            condizioni=[{"soggetto": "bersaglio", "test": "ha_status", "status": rif}]),
        EFF("status_rimuovi", lato="se", status=rif), tipo="skill"))
    assert a["mech_testo"] and nome in a["mech_testo"]
