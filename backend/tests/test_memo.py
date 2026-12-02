"""La memoria per sessione (app/memo.py, D3950): un calcolo si ripete solo quando qualcuno ha scritto, e chi usa la
stessa sessione non legge mai un dato vecchio."""
from sqlalchemy import select, update

from app import memo, status
from app.db import SessionLocal
from app.models import Status, Voce


def _contatore():
    giri = {"n": 0}

    def calcola():
        giri["n"] += 1
        return {"giro": giri["n"], "elenco": [1, 2]}
    return giri, calcola


def test_si_calcola_una_volta_e_si_copia(client):
    giri, calcola = _contatore()
    with SessionLocal() as db:
        a = memo.di_sessione(db, "prova", calcola)
        a["elenco"].append(3)  # chi riceve la copia la modifica: la memoria resta intatta
        b = memo.di_sessione(db, "prova", calcola)
        assert giri["n"] == 1 and b == {"giro": 1, "elenco": [1, 2]}
        assert memo.di_sessione(db, "prova", calcola, copia=False) is memo.di_sessione(db, "prova", calcola, copia=False)


def test_si_dimentica_a_ogni_scrittura(client):
    giri, calcola = _contatore()
    with SessionLocal() as db:
        s = db.scalars(select(Status)).first()
        memo.di_sessione(db, "prova", calcola)
        s.voce.descrizione = "cambiata"  # in sospeso: non si usa la memoria
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 2
        db.flush()  # scritta: la memoria si svuota
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 3
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 3
        db.execute(update(Voce).where(Voce.id == s.voce_id).values(descrizione="a mano"))
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 4
        db.rollback()
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 5
        memo.di_sessione(db, "prova", calcola)
        db.commit()
        assert memo.di_sessione(db, "prova", calcola)["giro"] == 6


def test_le_definizioni_degli_status_seguono_le_modifiche(client):
    with SessionLocal() as db:
        prima = status.definizioni(db)
        assert status.definizioni(db) is prima  # letta una volta
        s = db.get(Status, prima[0]["id"])
        s.voce.nome = "Nome nuovo"  # nemmeno scritta: la si rilegge
        assert status.definizioni(db)[0]["nome"] == "Nome nuovo"
        db.flush()
        assert status.definizioni(db)[0]["nome"] == "Nome nuovo"
        db.rollback()
        assert status.definizioni(db)[0]["nome"] == prima[0]["nome"]


def test_i_nomi_del_catalogo_e_il_dominio_seguono_le_modifiche(client):
    """Scelte 4103–4105: i nomi delle voci e il dominio di un titolare si leggono una volta per sessione, ma un nome
    cambiato (anche non ancora scritto) e un numero di un possedimento cambiato si vedono subito."""
    from app import catalogo
    from app import regni as RG
    from app.models import Possedimento
    from conftest import id_regno
    rid = id_regno("valeria")
    with SessionLocal() as db:
        v = db.scalars(select(Voce)).first()
        prima = v.nome
        assert catalogo.nome(db, v.id) == prima and catalogo.nome(db, None) is None
        v.nome = "Nome nuovo"  # in sospeso: si legge dalla sessione
        assert catalogo.nome(db, v.id) == "Nome nuovo"
        db.flush()
        assert catalogo.nome(db, v.id) == "Nome nuovo"
        db.rollback()
        assert catalogo.nome(db, v.id) == prima
        RG.dominio(db, "regno", rid)["statistiche"].clear()  # chi riceve il dominio lo modifica: il ricordo no
        ab = next(s for s in RG.dominio(db, "regno", rid)["statistiche"] if s["nome"] == "Abitanti")
        p = db.scalars(select(Possedimento).where(Possedimento.regno_id == rid)).first()
        RG.modifica_possedimento(db, p.id, misure={str(ab["misura_id"]): 1})
        dopo = next(s for s in RG.dominio(db, "regno", rid)["statistiche"] if s["nome"] == "Abitanti")
        assert RG.misure_di(db, [p.id])[p.id][ab["misura_id"]] == 1 and dopo["base"] < ab["base"]
        db.rollback()
