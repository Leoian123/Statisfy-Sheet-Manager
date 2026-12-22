"""D640: di uno scambio il giocatore legge il prezzo, non ciò che il suo PG non conosce (il luogo, il regno, il Commercio).

La scena è quella di `test_scambi.mondo`: Kelvin (giocatore1) compra dal fabbro della Fucina, che è nel regno di prova.
"""
import json

from app import prezzi, scambio_visto, visione as V
from app.db import SessionLocal
from app.models import Character, Npc, Possedimento
from test_economia import _del_registro, _scambia
from test_prezzi import commercio, luogo
from test_scambi import KELVIN, O, _compra, _ok, mondo  # noqa: F401

SEGRETI = ("Fucina di prova", "Lumengarde di prova", "Regno di prova dei prezzi")


def _rivela(m, *cose) -> None:
    """Il Master rivela a Kelvin: (modello, id, campo, grado)."""
    with SessionLocal() as db:
        for modello, ident, campo, g in cose:
            V.rivela(db, db.get(Character, KELVIN), db.get(modello, ident), campo, g)
        db.commit()


def _offri(client, master, m) -> dict:
    return _ok(client.post(O, headers=master, json=_compra(m)), 201)


def _anteprime(client, master, p1, m) -> tuple[dict, dict]:
    """La stessa offerta letta dal Master e dal giocatore di Kelvin."""
    oid = _offri(client, master, m)["id"]
    return tuple(_ok(client.post(f"{O}/{oid}/anteprima", headers=h, json={})) for h in (master, p1))


def _stesso_prezzo(a, b) -> None:
    for k in ("prezzo", "pagamento", "si_puo", "impedisce"):
        assert a[k] == b[k], k


def test_senza_conoscere_nulla_resta_il_prezzo_e_non_il_perche(client, master, p1, mondo):
    del_master, mia = _anteprime(client, master, p1, mondo)
    _stesso_prezzo(del_master, mia)
    assert all(s in json.dumps(del_master, ensure_ascii=False) for s in ("Fucina di prova", "Regno di prova dei prezzi"))
    assert not any(s in json.dumps(mia, ensure_ascii=False) for s in SEGRETI)
    assert mia["luogo"] is None and mia["scarto"] is None and del_master["scarto"] is not None
    # le righe del valore restano, con «????» al posto del luogo; dello scarto resta il solo prezzo della voce
    effetti = lambda an: [(r["effetto"], r["totale"]) for r in an["righe"] if r["passo"] == prezzi.VALORE]  # noqa: E731
    assert effetti(mia) == effetti(del_master)
    assert any("????" in r["testo"] for r in mia["righe"])
    scarto = [r for r in mia["righe"] if r["passo"] == prezzi.SCARTO]
    assert len(scarto) == 1 and scarto[0]["effetto"] == "" and scarto[0]["totale"] == mia["prezzo"]
    assert "Margine" not in json.dumps(mia) and "Bravura" not in json.dumps(mia)


def test_ogni_cosa_rivelata_torna_a_leggersi_da_sola(client, master, p1, mondo):
    _rivela(mondo, (Possedimento, mondo["fucina"], "", V.ESISTE))
    del_master, mia = _anteprime(client, master, p1, mondo)
    assert mia["luogo"] == del_master["luogo"] and mia["scarto"] is None
    assert any("Fucina di prova" in r["testo"] for r in mia["righe"])
    _rivela(mondo, (Npc, mondo["fabbro"], "statistiche", V.MINIMO))
    assert _anteprime(client, master, p1, mondo)[1]["scarto"] is None  # un'idea non basta: serve il valore
    _rivela(mondo, (Npc, mondo["fabbro"], "statistiche", V.ESATTO))
    del_master, mia = _anteprime(client, master, p1, mondo)
    assert mia["scarto"] == del_master["scarto"] and mia["righe"] == del_master["righe"]


def test_un_png_lontano_da_casa_non_dice_dov_e(client, master, p1, mondo):
    with SessionLocal() as db:
        altrove = luogo(db, "Covo di prova")
        db.get(Npc, mondo["fabbro"]).si_trova_id = altrove.id
        covo = altrove.id
        commercio(db, db.get(Npc, mondo["fabbro"]), 30)
        db.commit()
    _rivela(mondo, (Possedimento, covo, "", V.ESISTE))  # conosce il covo, non che il fabbro ci sia
    del_master, mia = _anteprime(client, master, p1, mondo)
    assert del_master["luogo"]["nome"] == "Covo di prova" and mia["luogo"] is None
    assert "Covo di prova" not in json.dumps(mia, ensure_ascii=False)
    _rivela(mondo, (Npc, mondo["fabbro"], "", V.INTERO))
    assert _anteprime(client, master, p1, mondo)[1]["luogo"] == del_master["luogo"]


def test_anche_il_registro_e_l_offerta_tacciono(client, master, p1, mondo):
    with SessionLocal() as db:
        commercio(db, db.get(Npc, mondo["fabbro"]), 30)
        db.commit()
    sid = _scambia(client, master, _compra(mondo, luogo_id=mondo["fucina"]))
    dopo = _scambia(client, master, _compra(mondo, luogo_id=mondo["fucina"]))
    suo, mio = _del_registro(client, master, sid), _del_registro(client, p1, sid)
    testo = json.dumps(mio, ensure_ascii=False)
    assert not any(s in testo for s in SEGRETI) and "Margine" not in testo
    assert mio["luogo"] is None and mio["scarto"] is None and mio["movimenti"] == suo["movimenti"]
    assert mio["prezzo"] == suo["prezzo"] and "Fucina di prova" in suo["annulla"]["motivo"]
    assert "????" in mio["annulla"]["motivo"] and mio["annulla"]["contrario"]["luogo_id"] is None
    offerte = _ok(client.get(O, headers=p1, params={"pg_id": KELVIN}))
    assert offerte and all(o["luogo"] is None for o in offerte)
    _rivela(mondo, (Possedimento, mondo["fucina"], "", V.ESISTE), (Npc, mondo["fabbro"], "statistiche", V.ESATTO))
    mio, suo = _del_registro(client, p1, dopo), _del_registro(client, master, dopo)
    assert (mio["luogo"], mio["scarto"], mio["righe"]) == (suo["luogo"], suo["scarto"], suo["righe"])


def test_un_nome_noto_che_ne_contiene_uno_ignoto_resta_intero(client, master, p1, mondo):
    with SessionLocal() as db:
        corto = luogo(db, "Fucina")
        db.commit()
        lettore = V.Lettore(db, db.get(Character, KELVIN))
        fucina = db.get(Possedimento, mondo["fucina"])
        testi = ["Prezzi di Fucina di prova", "Prezzi di Fucina", "Regno di prova dei prezzi produce «Fucina di prova»"]
        V.rivela(db, lettore.oss, fucina, "", V.ESISTE)
        lettore = V.Lettore(db, lettore.oss)
        pulito = scambio_visto._nascondi(db, lettore, testi, None)
        assert [pulito(t) for t in testi] == [testi[0], "Prezzi di ????", testi[2]]
        # il luogo nascosto vince: né lui né il suo regno, anche se di nome li conosce
        pulito = scambio_visto._nascondi(db, lettore, testi, fucina)
        assert [pulito(t) for t in testi] == ["Prezzi di ????", "Prezzi di ????", "???? produce «????»"]
        assert corto.id
        db.rollback()
