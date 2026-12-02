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


# ---------------------------------------------------------------- le definizioni del catalogo (scelte 4450–4456)

def test_il_catalogo_resiste_alle_scritture_dello_stato(client):
    """Scrivere lo stato di un PG (una riga di `characters`) non butta le definizioni del catalogo: restano lo stesso
    oggetto, con la modifica in sospeso, dopo il flush e dopo la conferma."""
    from app import risorse
    from app.models import Character
    with SessionLocal() as db:
        prima, defs = status.definizioni(db), risorse.definizioni(db)
        c = db.get(Character, 1)
        c.level += 1  # in sospeso, ma è stato: la memoria del catalogo vale
        assert status.definizioni(db) is prima
        db.flush()
        assert status.definizioni(db) is prima and risorse.definizioni(db) is defs
        db.commit()
        assert status.definizioni(db) is prima and risorse.definizioni(db) is defs


def test_il_catalogo_segue_ogni_sua_scrittura(client):
    """Una voce cambiata si vede subito: in sospeso, scritta, scritta a mano, annullata, e da un'altra sessione."""
    with SessionLocal() as db:
        prima = status.definizioni(db)
        sid, nome = prima[0]["id"], prima[0]["nome"]
        s = db.get(Status, sid)
        s.voce.nome = "Nome nuovo"
        assert status.definizioni(db)[0]["nome"] == "Nome nuovo"  # in sospeso
        db.flush()
        assert status.definizioni(db)[0]["nome"] == "Nome nuovo"
        db.execute(update(Voce).where(Voce.id == sid).values(nome="A mano"))
        assert status.definizioni(db)[0]["nome"] == "A mano"
        db.rollback()
        assert status.definizioni(db)[0]["nome"] == nome
        # un'altra sessione conferma: questa non tiene il ricordo vecchio (i nomi si leggono per colonne: gli oggetti
        # già caricati nella sessione restano come sono, da sempre, con o senza memoria)
        from app import catalogo
        assert catalogo.nome(db, sid) == nome
        with SessionLocal() as altra:
            altra.get(Status, sid).voce.nome = "Da un'altra"
            altra.commit()
        assert catalogo.nome(db, sid) == "Da un'altra"


def test_un_savepoint_annullato_non_lascia_ricordi(client):
    with SessionLocal() as db:
        sid, nome = status.definizioni(db)[0]["id"], status.definizioni(db)[0]["nome"]
        sp = db.begin_nested()
        db.execute(update(Voce).where(Voce.id == sid).values(nome="Nel savepoint"))
        assert status.definizioni(db)[0]["nome"] == "Nel savepoint"
        sp.rollback()
        assert status.definizioni(db)[0]["nome"] == nome


def test_un_calcolo_che_legge_lo_stato_non_resiste(client):
    """Se una «definizione» legge una tabella dello stato, si ricorda come ogni altra cosa: un flush la butta. Vale
    anche per la definizione che la usa."""
    from app.models import Character
    giri = {"n": 0}

    def calcola():
        giri["n"] += 1
        return db.scalar(select(Character.level).where(Character.id == 1))

    def sopra():
        return memo.di_catalogo(db, "prova.stato", calcola)
    with SessionLocal() as db:
        livello = memo.di_catalogo(db, "prova.stato", calcola)
        assert memo.di_catalogo(db, "prova.stato", calcola) == livello and giri["n"] == 1
        assert memo.di_catalogo(db, "prova.sopra", sopra) == livello
        db.get(Character, 1).level = livello + 5
        db.flush()
        assert memo.di_catalogo(db, "prova.stato", calcola) == livello + 5
        assert memo.di_catalogo(db, "prova.sopra", sopra) == livello + 5


def test_quali_scritture_toccano_il_catalogo():
    """Cancellare un PG si porta dietro (foreign key) righe che non sono di stato (missioni, possedimenti…): conta come
    scrittura del catalogo. Aggiornare un PG o cancellare uno status addosso no; ciò che non si riconosce sì."""
    assert not memo._scrive_il_catalogo("UPDATE characters SET level=? WHERE characters.id = ?")
    assert not memo._scrive_il_catalogo("DELETE FROM status_istanza WHERE status_istanza.id = ?")
    assert memo._scrive_il_catalogo("DELETE FROM characters WHERE characters.id = ?")
    assert memo._scrive_il_catalogo("INSERT INTO voce (tipo) VALUES (?)")
    assert memo._scrive_il_catalogo("CREATE TABLE x (a)")


def test_dare_uno_status_e_rileggere_la_scheda_nella_stessa_sessione(client):
    """Il caso della richiesta che scrive e poi rilegge: dato uno status con modificatori, i modificatori del PG e i
    suoi numeri cambiano subito, nella stessa sessione, anche se prima erano già in memoria."""
    from app import modificatori
    from app import status_istanze as SI
    from app.models import Character
    from app.serialize import rules_input
    with SessionLocal() as db:
        c = db.get(Character, 1)
        prima_mods = modificatori.del_portatore(db, c)
        prima = rules_input(c)
        assert modificatori.del_portatore(db, c) == prima_mods
        sid = next(d["id"] for d in status.definizioni(db) if "malus_morte" in d["flags"])
        SI.applica(db, c, sid)
        db.flush()
        dopo_mods = modificatori.del_portatore(db, c)
        assert len(dopo_mods) > len(prima_mods)
        assert rules_input(c) != prima
        db.commit()
        assert modificatori.del_portatore(db, c) == dopo_mods


def test_dare_uno_status_e_rileggere_la_scheda_dalle_rotte(client, master):
    """Lo stesso dalle rotte: la scheda dopo lo status è quella di un PG con lo status (il motore lo vede)."""
    prima = client.get("/api/characters/1", headers=master).json()
    nome = next(d["nome"] for d in client.get("/api/status", headers=master).json()["status"]
                if "malus_morte" in (d.get("flags") or []))
    r = client.post("/api/status/portatori/pg/1", json={"status": nome}, headers=master)
    assert r.status_code == 201, r.text
    dopo = client.get("/api/characters/1", headers=master).json()
    assert dopo != prima
