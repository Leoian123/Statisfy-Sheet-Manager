"""Passive degli antenati e ricarica dell'abilità (docs/migrazione/archivio/D84_D86.md; D84, D86).

Revisione 0025 (precedente: 0024).
- **Espandi**:
  - `ricarica` cambia chiave (D86): da una riga per istanza (`istanza_id`) a **una riga per portatore e abilità**
    (`pg_id` oppure `npc_id`, più `abilita_id`, tutti con una foreign key vera). In più `usi`: gli usi già fatti
    dall'ultima ricarica finita, per le abilità che ne hanno più d'uno per ricarica;
  - `modificatore` accetta un bersaglio nuovo, `usi_ricarica` (D86): gli usi disponibili per ricarica di un'abilità
    (`abilita_id` obbligatorio). Lo porta solo una voce del catalogo (una passiva o uno status), mai una
    specializzazione: lo garantisce il vincolo `bersaglio`.
- **Trasforma** (idempotente):
  - le ricariche in corso passano dall'istanza all'abilità. Se un personaggio ne ha più d'una sulla stessa abilità
    (più istanze, ognuna con la sua) resta la più lunga: da oggi è una sola;
  - negli scontri salvati (`scontri.state` e `scontri.history`) ricariche, usi, cariche e contatori di un combattente
    passano dalla chiave dell'istanza (`ist:<id>`) a quella dell'abilità (`voce:<id>`). Fra più istanze della stessa
    abilità: la ricarica più lunga, la somma di usi e contatori, le cariche più basse.
- **Niente da trasformare per D84**: quali passive valgono usando un nodo è una regola di lettura.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.

**Tornando indietro si perde** (il programma di prima non lo sa esprimere):
- gli usi contati (`ricarica.usi`) e i modificatori con bersaglio `usi_ricarica`, che si tolgono;
- la ricarica condivisa: torna sull'istanza più vecchia che il portatore ha di quell'abilità, e le altre istanze
  risultano pronte. La ricarica di un'abilità che il portatore non possiede più si perde;
- negli scontri salvati le chiavi tornano quelle dell'istanza più vecchia di ogni abilità; gli usi contati
  (`usi_ricarica`) si tolgono.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

USI_RICARICA = "usi_ricarica"
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza')
BERSAGLI = (*BERSAGLI_PRIMA, USI_RICARICA)
BERSAGLIO_COERENTE_PRIMA = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND voce_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL)")
PREFISSO_ISTANZA = "ist:"   # la chiave di un'istanza nel motore (app/uso.py `PREFISSO`)
PREFISSO_VOCE = "voce:"     # il riferimento a una definizione (app/tipi_danno.py `rif_voce`)
# Che cosa resta fra i valori di più istanze della stessa abilità, per ogni contatore di un combattente
UNISCI = {"cooldown": max, "ricarica_lunga": max, "usi": sum, "contatori": sum, "cariche": min}
SOLO_NUOVI = ("usi_ricarica",)  # contatori che il programma di prima non conosce

md = sa.MetaData()
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("bersaglio_tipo", sa.String))
scontri = sa.Table("scontri", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("state", sa.JSON),
                   sa.Column("history", sa.JSON))
# le due forme di `ricarica`: per istanza (prima) e per portatore e abilità (D86)
ricarica_prima = sa.Table("ricarica", sa.MetaData(), sa.Column("istanza_id", sa.Integer, primary_key=True),
                          sa.Column("secondi", sa.Float), sa.Column("lunga", sa.Boolean))
ricarica = sa.Table("ricarica", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                    sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("secondi", sa.Float),
                    sa.Column("lunga", sa.Boolean), sa.Column("usi", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _accetta_usi(conn) -> bool:
    """`modificatore` accetta già il bersaglio `usi_ricarica`?"""
    return any(USI_RICARICA in str(c.get("sqltext") or "") for c in sa.inspect(conn).get_check_constraints("modificatore"))


def _vincoli_modificatore(conn, bersagli, coerente) -> None:
    prima = _riflessa(conn, 'modificatore', sqlite_autoincrement=True)
    with op.batch_alter_table('modificatore', schema=None, copy_from=prima, recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), _in('bersaglio_tipo', bersagli))
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), coerente)


# ---------------------------------------------------------------- la tabella `ricarica`

def _crea_ricarica() -> None:
    op.create_table(
        'ricarica',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('abilita_id', sa.Integer(), nullable=False),
        sa.Column('secondi', sa.Float(), server_default='0', nullable=False),
        sa.Column('lunga', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('usi', sa.Integer(), server_default='0', nullable=False),
        sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_ricarica_portatore')),
        sa.CheckConstraint('secondi >= 0', name=op.f('ck_ricarica_secondi')),
        sa.CheckConstraint('usi >= 0', name=op.f('ck_ricarica_usi')),
        sa.CheckConstraint('secondi > 0 OR usi > 0', name=op.f('ck_ricarica_in_corso')),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_ricarica_pg_id_characters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_ricarica_npc_id_npcs'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_ricarica_abilita_id_abilita'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_ricarica')),
        sa.UniqueConstraint('pg_id', 'abilita_id', name=op.f('uq_ricarica_pg_id_abilita_id')),
        sa.UniqueConstraint('npc_id', 'abilita_id', name=op.f('uq_ricarica_npc_id_abilita_id')),
        sqlite_autoincrement=True)
    with op.batch_alter_table('ricarica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ricarica_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricarica_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricarica_abilita_id'), ['abilita_id'], unique=False)


def _crea_ricarica_prima() -> None:
    op.create_table(
        'ricarica',
        sa.Column('istanza_id', sa.Integer(), nullable=False),
        sa.Column('secondi', sa.Float(), nullable=False),
        sa.Column('lunga', sa.Boolean(), server_default='0', nullable=False),
        sa.CheckConstraint('secondi > 0', name=op.f('ck_ricarica_secondi')),
        sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_ricarica_istanza_id_pg_abilita'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('istanza_id', name=op.f('pk_ricarica')))


def per_abilita(righe) -> list[dict]:
    """Le ricariche per istanza (`righe` = [(pg_id, npc_id, abilita_id, secondi, lunga)]) come righe per portatore e
    abilità: fra più istanze della stessa abilità resta la più lunga (D86: da oggi la ricarica è una sola)."""
    scelte: dict[tuple, dict] = {}
    for pg, npc, abilita, secondi, lunga in righe:
        if abilita is None or (pg is None) == (npc is None) or not secondi or float(secondi) <= 0:
            continue
        k = (pg, npc, abilita)
        if k not in scelte or float(secondi) > scelte[k]["secondi"]:
            scelte[k] = {"pg_id": pg, "npc_id": npc, "abilita_id": abilita, "secondi": float(secondi),
                         "lunga": bool(lunga), "usi": 0}
    return [scelte[k] for k in sorted(scelte, key=lambda k: (k[0] or 0, k[1] or 0, k[2]))]


def per_istanza(righe, istanze) -> tuple[list[dict], int]:
    """Indietro: le ricariche per abilità (`righe` = [(pg_id, npc_id, abilita_id, secondi, lunga)]) tornano
    sull'istanza più vecchia che il portatore ha di quell'abilità (`istanze` = [(id, pg_id, npc_id, abilita_id)]).
    Ritorna (righe per istanza, quante si perdono perché il portatore non ha più l'abilità o perché erano solo usi
    contati)."""
    vecchia: dict[tuple, int] = {}
    for iid, pg, npc, abilita in sorted(istanze):
        vecchia.setdefault((pg, npc, abilita), iid)
    out, perse = [], 0
    for pg, npc, abilita, secondi, lunga in righe:
        iid = vecchia.get((pg, npc, abilita))
        if iid is None or not secondi or float(secondi) <= 0:
            perse += 1
            continue
        out.append({"istanza_id": iid, "secondi": float(secondi), "lunga": bool(lunga)})
    return out, perse


# ---------------------------------------------------------------- gli scontri salvati

def _voce_di(ab) -> int | None:
    """L'id della definizione di un'abilità di un combattente, se è un'istanza del catalogo che si usa (non una
    specializzazione, che è una passiva a sé e tiene la sua chiave)."""
    if not isinstance(ab, dict) or ab.get("particolarita_id") is not None:
        return None
    aid, chiave = ab.get("abilita_id"), ab.get("id")
    if isinstance(aid, bool) or not isinstance(aid, int) or not str(chiave or "").startswith(PREFISSO_ISTANZA):
        return None
    return aid


def _numero(v) -> float:
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def combattente_avanti(c: dict) -> bool:
    """Ricariche, usi, cariche e contatori del combattente passano dalla chiave dell'istanza a quella dell'abilità
    (D86). Cambia `c` sul posto; ritorna True se qualcosa è cambiato. Rieseguita non cambia nulla."""
    nuova = {str(ab["id"]): f"{PREFISSO_VOCE}{_voce_di(ab)}" for ab in c.get("abilita") or [] if _voce_di(ab) is not None}
    cambiato = False
    for campo, unisci in UNISCI.items():
        valori = c.get(campo)
        if not isinstance(valori, dict) or not any(k in nuova for k in valori):
            continue
        gruppi: dict[str, list] = {}
        for k, v in valori.items():
            gruppi.setdefault(nuova.get(k, k), []).append(v)
        c[campo] = {k: (vs[0] if len(vs) == 1 else unisci(_numero(v) for v in vs)) for k, vs in gruppi.items()}
        cambiato = True
    return cambiato


def combattente_indietro(c: dict) -> bool:
    """Indietro: le chiavi dell'abilità tornano quelle dell'istanza più vecchia che il combattente ha di
    quell'abilità; ciò che non trova un'istanza e gli usi contati (`usi_ricarica`) si tolgono."""
    vecchia: dict[str, str] = {}
    for ab in c.get("abilita") or []:
        if _voce_di(ab) is not None:
            vecchia.setdefault(f"{PREFISSO_VOCE}{_voce_di(ab)}", str(ab["id"]))
    cambiato = False
    for campo in UNISCI:
        valori = c.get(campo)
        if not isinstance(valori, dict) or not any(str(k).startswith(PREFISSO_VOCE) for k in valori):
            continue
        c[campo] = {(vecchia[k] if str(k).startswith(PREFISSO_VOCE) else k): v for k, v in valori.items()
                    if not str(k).startswith(PREFISSO_VOCE) or k in vecchia}
        cambiato = True
    for campo in SOLO_NUOVI:
        if campo in c:
            del c[campo]
            cambiato = True
    return cambiato


def _stato(stato, funzione) -> bool:
    if not isinstance(stato, dict) or not isinstance(stato.get("combattenti"), dict):
        return False
    cambiato = False
    for c in stato["combattenti"].values():
        if isinstance(c, dict) and funzione(c):
            cambiato = True
    return cambiato


def scontri_salvati(conn, funzione) -> int:
    """Applica `funzione` (`combattente_avanti` o `combattente_indietro`) a ogni combattente degli scontri salvati:
    lo stato e gli stati tenuti per «Annulla». Ritorna quanti scontri sono cambiati."""
    if "scontri" not in set(sa.inspect(conn).get_table_names()):
        return 0
    toccati = 0
    for sid, state, history in conn.execute(sa.select(scontri.c.id, scontri.c.state, scontri.c.history)).all():
        valori = {}
        if _stato(state, funzione):
            valori["state"] = state
        if isinstance(history, list) and any([_stato(h, funzione) for h in history]):
            valori["history"] = history
        if valori:
            conn.execute(sa.update(scontri).where(scontri.c.id == sid).values(**valori))
            toccati += 1
    return toccati


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    if 'abilita_id' not in _colonne(conn, 'ricarica'):
        vecchie = conn.execute(
            sa.select(pg_abilita.c.pg_id, pg_abilita.c.npc_id, pg_abilita.c.abilita_id, ricarica_prima.c.secondi,
                      ricarica_prima.c.lunga)
            .join(pg_abilita, pg_abilita.c.id == ricarica_prima.c.istanza_id).order_by(ricarica_prima.c.istanza_id)).all()
        nuove = per_abilita(vecchie)
        op.drop_table('ricarica')
        _crea_ricarica()
        if nuove:
            conn.execute(ricarica.insert(), nuove)
        if vecchie:
            log.info("Ricariche: %s per istanza diventano %s per abilità (D86: una sola per abilità, la più lunga).",
                     len(vecchie), len(nuove))
    if not _accetta_usi(conn):
        _vincoli_modificatore(conn, BERSAGLI, BERSAGLIO_COERENTE)
    n = scontri_salvati(conn, combattente_avanti)
    if n:
        log.info("Scontri salvati: in %s ricariche, usi, cariche e contatori sono ora per abilità (D86).", n)


def downgrade() -> None:
    conn = op.get_bind()
    n = scontri_salvati(conn, combattente_indietro)
    if n:
        log.warning("Scontri salvati: in %s ricariche e contatori tornano sull'istanza più vecchia di ogni abilità; "
                    "gli usi contati per ricarica si perdono.", n)
    if _accetta_usi(conn):
        tolti = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == USI_RICARICA)).rowcount
        if tolti:
            log.warning("Modificatori: %s sugli usi per ricarica tolti (il programma di prima non li conosce).", tolti)
        _vincoli_modificatore(conn, BERSAGLI_PRIMA, BERSAGLIO_COERENTE_PRIMA)
    if 'abilita_id' in _colonne(conn, 'ricarica'):
        nuove = conn.execute(sa.select(ricarica.c.pg_id, ricarica.c.npc_id, ricarica.c.abilita_id, ricarica.c.secondi,
                                       ricarica.c.lunga).order_by(ricarica.c.id)).all()
        istanze = conn.execute(sa.select(pg_abilita.c.id, pg_abilita.c.pg_id, pg_abilita.c.npc_id,
                                         pg_abilita.c.abilita_id)).all()
        vecchie, perse = per_istanza(nuove, [tuple(r) for r in istanze])
        op.drop_table('ricarica')
        _crea_ricarica_prima()
        if vecchie:
            conn.execute(ricarica_prima.insert(), vecchie)
        if nuove:
            log.warning("Ricariche: %s tornano sull'istanza più vecchia della loro abilità, %s si perdono (usi contati, "
                        "abilità che il portatore non ha più).", len(vecchie), perse)
