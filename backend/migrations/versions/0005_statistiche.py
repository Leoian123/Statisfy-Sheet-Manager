"""Statistiche: tabelle `statistica` e `pg_statistica` (passo 3, docs/migrazione/SCHEMA.md §3.1 e §4.1).

Revisione 0005 (precedente: 0004). «Espandi» e «trasforma»: crea le due tabelle e le riempie dalla colonna JSON
`characters.stats`, che resta dov'è (si contrae più avanti, solo dopo conferma) ma non è più letta né scritta dall'app.
- Ogni codice trovato sulle schede diventa una voce del catalogo (trovata o creata per codice: operazione meccanica,
  i codici nei dati sono identici). Sono di sistema solo STR, DEX, VIT, INT, che nascono comunque.
- Se due schede danno nomi diversi allo stesso codice vale il primo; gli altri restano come alias per la ricerca.
- La voce con codice LCK riceve il flag `fortuna`; quella con codice FED/FEDE (o di nome «Fede») il flag `fede`:
  è come il programma le riconosceva finora. Da qui in poi conta solo il flag.
- La colonna `titoli` passa com'è: diventa calcolata al passo 9 (D21).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
import math
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

DI_SISTEMA = {"STR": "Forza", "DEX": "Destrezza", "VIT": "Vitalità", "INT": "Intelligenza"}
COLONNE = ("iniziale", "creazione", "investiti", "levelup", "altro", "titoli")

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("stats", sa.JSON))
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("stato", sa.String),
    sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                      sa.Column("di_sistema", sa.Boolean))
pg_statistica = sa.Table(
    "pg_statistica", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
    sa.Column("npc_id", sa.Integer), sa.Column("statistica_id", sa.Integer), sa.Column("ordine", sa.Integer),
    *(sa.Column(k, sa.Float) for k in COLONNE), sa.Column("note", sa.Text))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def num(v) -> float:
    """Numero finito o 0, come rules.num."""
    try:
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return 0
    return n if math.isfinite(n) else 0


def _voce_statistica(conn, codice: str, nome: str, ora: str) -> int:
    """Id della statistica con quel codice; se manca, crea la voce del catalogo e la statistica."""
    sid = conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.codice == codice))
    if sid is not None:
        return sid
    nome = re.sub(r"\s+", " ", str(nome or "")).strip()[:120] or codice

    def con_nome(n: str):  # voce di statistica che ha già quel nome, anche come alias
        q = sa.select(voce.c.id).where(voce.c.tipo == "statistica", voce.c.sottotipo == "", voce.c.nome_norm == norm(n))
        qa = (sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
              .where(voce.c.tipo == "statistica", voce.c.sottotipo == "", voce_alias.c.testo_norm == norm(n)))
        vid = conn.scalar(q)
        return vid if vid is not None else conn.scalar(qa)
    vid = con_nome(nome)
    if vid is not None and conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.voce_id == vid)) is not None:
        nome, vid = f"{nome} ({codice})"[:120], None  # il nome è di una statistica con un altro codice
        vid = con_nome(nome)
    if vid is None:  # altrimenti la voce c'è già senza la sua statistica (revisione rieseguita): si riusa
        vid = conn.execute(sa.insert(voce).values(
            tipo="statistica", sottotipo="", nome=nome, nome_norm=norm(nome), stato="definita",
            created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    conn.execute(sa.insert(statistica).values(voce_id=vid, codice=codice, di_sistema=codice in DI_SISTEMA))
    return vid


def _alias(conn, vid: int, testo: str) -> None:
    testo = re.sub(r"\s+", " ", str(testo or "")).strip()[:120]
    n = norm(testo)
    if not n or conn.scalar(sa.select(voce.c.nome_norm).where(voce.c.id == vid)) == n:
        return
    if conn.scalar(sa.select(voce_alias.c.id).where(voce_alias.c.voce_id == vid, voce_alias.c.testo_norm == n)) is None:
        conn.execute(sa.insert(voce_alias).values(voce_id=vid, testo=testo, testo_norm=n))


def _flag(conn, vid: int, flag: str) -> None:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag)) is None:
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))


def trasforma(conn) -> dict:
    """Riempie `statistica` e `pg_statistica` da `characters.stats`. Idempotente: rieseguirla non aggiunge né cambia nulla.
    Ritorna {voci, righe}: quante voci e quante righe ha creato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"voci": 0, "righe": 0}
    for pg_id, stats in conn.execute(sa.select(characters.c.id, characters.c.stats).order_by(characters.c.id)).all():
        visti: set[str] = set()
        for ordine, r in enumerate(stats if isinstance(stats, list) else []):
            codice = str(r.get("code") or "").strip() if isinstance(r, dict) else ""
            if not codice:
                raise RuntimeError(f"PG {pg_id}: una riga di statistica non ha il codice ({r!r}).")
            if codice in visti:
                raise RuntimeError(f"PG {pg_id}: la statistica {codice} compare due volte.")
            visti.add(codice)
            prima = conn.scalar(sa.select(sa.func.count()).select_from(statistica))
            sid = _voce_statistica(conn, codice, r.get("name"), ora)
            fatte["voci"] += conn.scalar(sa.select(sa.func.count()).select_from(statistica)) - prima
            _alias(conn, sid, r.get("name"))
            if codice.upper() == "LCK":
                _flag(conn, sid, "fortuna")
            if codice.upper() in ("FED", "FEDE") or str(r.get("name") or "").lower() == "fede":
                _flag(conn, sid, "fede")
            if conn.scalar(sa.select(pg_statistica.c.id).where(pg_statistica.c.pg_id == pg_id,
                                                               pg_statistica.c.statistica_id == sid)) is None:
                conn.execute(sa.insert(pg_statistica).values(
                    pg_id=pg_id, npc_id=None, statistica_id=sid, ordine=ordine,
                    **{k: num(r.get(k)) for k in COLONNE}, note=r.get("note") if isinstance(r.get("note"), str) else None))
                fatte["righe"] += 1
    for codice, nome in DI_SISTEMA.items():  # le quattro di sistema esistono sempre, anche senza personaggi
        prima = conn.scalar(sa.select(sa.func.count()).select_from(statistica))
        _voce_statistica(conn, codice, nome, ora)
        fatte["voci"] += conn.scalar(sa.select(sa.func.count()).select_from(statistica)) - prima
    return fatte


def ripristina(conn) -> None:
    """Contrario di `trasforma`, per tornare alla revisione 0004: riscrive `characters.stats` dalle tabelle."""
    def n(v):
        v = round(num(v), 10)
        return int(v) if float(v).is_integer() else v
    q = (sa.select(pg_statistica, statistica.c.codice, statistica.c.di_sistema, voce.c.nome)
         .join(statistica, statistica.c.voce_id == pg_statistica.c.statistica_id)
         .join(voce, voce.c.id == statistica.c.voce_id)
         .where(pg_statistica.c.pg_id.is_not(None)).order_by(pg_statistica.c.pg_id, pg_statistica.c.ordine, pg_statistica.c.id))
    per_pg: dict[int, list] = {}
    for r in conn.execute(q).mappings():
        per_pg.setdefault(r["pg_id"], []).append({
            "code": r["codice"], "name": r["nome"], "kind": "base" if r["di_sistema"] else "avanzata",
            **{k: n(r[k]) for k in COLONNE}, "note": r["note"]})
    for pg_id, righe in per_pg.items():
        conn.execute(sa.update(characters).where(characters.c.id == pg_id).values(stats=righe))


def upgrade() -> None:
    op.create_table('statistica',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=10), nullable=False),
    sa.Column('di_sistema', sa.Boolean(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_statistica_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_statistica')),
    sa.UniqueConstraint('codice', name=op.f('uq_statistica_codice'))
    )
    op.create_table('pg_statistica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('iniziale', sa.Float(), server_default='0', nullable=False),
    sa.Column('creazione', sa.Float(), server_default='0', nullable=False),
    sa.Column('investiti', sa.Float(), server_default='0', nullable=False),
    sa.Column('levelup', sa.Float(), server_default='0', nullable=False),
    sa.Column('altro', sa.Float(), server_default='0', nullable=False),
    sa.Column('titoli', sa.Float(), server_default='0', nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_pg_statistica_portatore')),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_pg_statistica_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_statistica_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_pg_statistica_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_statistica')),
    sa.UniqueConstraint('npc_id', 'statistica_id', name=op.f('uq_pg_statistica_npc_id_statistica_id')),
    sa.UniqueConstraint('pg_id', 'statistica_id', name=op.f('uq_pg_statistica_pg_id_statistica_id'))
    )
    with op.batch_alter_table('pg_statistica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_statistica_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_statistica_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_statistica_statistica_id'), ['statistica_id'], unique=False)

    trasforma(op.get_bind())


def downgrade() -> None:
    ripristina(op.get_bind())
    with op.batch_alter_table('pg_statistica', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_statistica_statistica_id'))
        batch_op.drop_index(batch_op.f('ix_pg_statistica_pg_id'))
        batch_op.drop_index(batch_op.f('ix_pg_statistica_npc_id'))

    op.drop_table('pg_statistica')
    op.drop_table('statistica')
    # Le voci del catalogo create da questa revisione restano: non si cancellano mai (scelta tecnica 2).
