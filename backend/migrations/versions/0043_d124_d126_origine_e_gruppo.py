"""D124 (durata «finché l'origine lo mantiene»), D125 (il gruppo), D126 («insieme»): docs/migrazione/archivio/D124_D126.md.

Revisione 0043 (precedente: 0042).
- **Espandi**:
  - su `status_istanza`: `finche_origine` (il terzo tipo di durata, accanto ai secondi e al perenne: con lui
    `durata_s` è vuoto, e un vincolo lo garantisce), `usata_da_npc_id` e `usata_da_creatura_id` (chi l'ha causato
    quando non è un PG: D55 vale per ogni portatore);
  - su `status`: `durata_suggerita_origine` (la definizione suggerisce «finché l'origine lo mantiene»; vuoto = non
    dichiarato, si eredita);
  - `gruppo` (nome) e `gruppo_membro` (un PG, un PNG o l'esemplare di una creatura; ognuno in un solo gruppo).
- **Dati** (D125): se il gruppo è vuoto e ci sono personaggi, nasce «Gruppo di Alba Chiara» con **tutti** i PG
  (`characters`, per id: sui dati veri sono gli 8 PG della campagna), nessun PNG. Rieseguita non fa nulla: un gruppo
  c'è già.

Idempotente: tabelle e colonne si creano se mancano.

Tornando indietro: le colonne e le tabelle nuove si tolgono e il registro dice quante righe si perdono. Un'istanza
«finché l'origine lo mantiene» diventa perenne (il programma di prima non conosce altro: il Master la toglie a mano).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0043'
down_revision = '0042'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

NOME_GRUPPO = "Gruppo di Alba Chiara"
_UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True))
gruppo = sa.Table("gruppo", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String),
                  sa.Column("creato_at", sa.String))
membro = sa.Table("gruppo_membro", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("gruppo_id", sa.Integer),
                  sa.Column("pg_id", sa.Integer), sa.Column("entrato_at", sa.String))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ricrea_istanze(conn, fai) -> None:
    """Ricostruisce `status_istanza` con le modifiche di `fai(batch_op)`. La tabella ha AUTOINCREMENT: la
    ricostruzione tiene il contatore degli id (un id non si riusa mai)."""
    seq = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
    sqlite = conn.dialect.name == "sqlite" and sa.inspect(conn).has_table("sqlite_sequence")
    ultimo = conn.scalar(sa.select(seq.c.seq).where(seq.c.name == "status_istanza")) if sqlite else None
    prima = sa.Table("status_istanza", sa.MetaData(), autoload_with=conn, sqlite_autoincrement=True)
    with op.batch_alter_table("status_istanza", schema=None, copy_from=prima, recreate="always") as batch_op:
        fai(batch_op)
    if ultimo is not None:
        ora = conn.scalar(sa.select(seq.c.seq).where(seq.c.name == "status_istanza"))
        if ora is None:
            conn.execute(sa.insert(seq).values(name="status_istanza", seq=ultimo))
        elif ora < ultimo:
            conn.execute(sa.update(seq).where(seq.c.name == "status_istanza").values(seq=ultimo))


def gruppo_iniziale(conn) -> list[int]:
    """D125: se non c'è nessun gruppo e ci sono personaggi, nasce «Gruppo di Alba Chiara» con tutti i PG, per id.
    Ritorna gli id dei PG messi nel gruppo (vuoto se non è nato nulla)."""
    if conn.scalar(sa.select(sa.func.count()).select_from(gruppo)):
        return []
    pg = list(conn.scalars(sa.select(characters.c.id).order_by(characters.c.id)))
    if not pg:
        return []
    ora = _ora()
    gid = conn.execute(sa.insert(gruppo).values(nome=NOME_GRUPPO, creato_at=ora)).inserted_primary_key[0]
    conn.execute(sa.insert(membro), [{"gruppo_id": gid, "pg_id": i, "entrato_at": ora} for i in pg])
    return pg


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    organizzazioni = "appartenenza" in tabelle
    # rieseguita dopo la 0070 (D329: il gruppo è diventato un'organizzazione, tabella `appartenenza`): nulla da fare
    if "gruppo" not in tabelle and not organizzazioni:
        op.create_table(
            "gruppo",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=80), nullable=False),
            sa.Column("creato_at", sa.String(length=40), server_default="", nullable=False),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_gruppo")),
            sqlite_autoincrement=True)
    if "gruppo_membro" not in tabelle and not organizzazioni:
        op.create_table(
            "gruppo_membro",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("gruppo_id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=True),
            sa.Column("npc_id", sa.Integer(), nullable=True),
            sa.Column("creatura_id", sa.Integer(), nullable=True),
            sa.Column("entrato_at", sa.String(length=40), server_default="", nullable=False),
            sa.CheckConstraint(_UN_PORTATORE, name=op.f("ck_gruppo_membro_portatore")),
            sa.ForeignKeyConstraint(["gruppo_id"], ["gruppo.id"], name=op.f("fk_gruppo_membro_gruppo_id_gruppo"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_gruppo_membro_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_gruppo_membro_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["creatura_id"], ["creatura_istanza.id"],
                                    name=op.f("fk_gruppo_membro_creatura_id_creatura_istanza"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_gruppo_membro")),
            sa.UniqueConstraint("pg_id", name=op.f("uq_gruppo_membro_pg_id")),
            sa.UniqueConstraint("npc_id", name=op.f("uq_gruppo_membro_npc_id")),
            sa.UniqueConstraint("creatura_id", name=op.f("uq_gruppo_membro_creatura_id")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("gruppo_membro", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_gruppo_membro_gruppo_id"), ["gruppo_id"], unique=False)
    if "durata_suggerita_origine" not in _colonne(conn, "status"):
        with op.batch_alter_table("status", schema=None) as batch_op:
            batch_op.add_column(sa.Column("durata_suggerita_origine", sa.Boolean(), nullable=True))
    if "finche_origine" not in _colonne(conn, "status_istanza"):
        def espandi(batch_op):
            batch_op.add_column(sa.Column("usata_da_npc_id", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("usata_da_creatura_id", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("finche_origine", sa.Boolean(), server_default="0", nullable=False))
            batch_op.create_foreign_key(batch_op.f("fk_status_istanza_usata_da_npc_id_npcs"), "npcs",
                                        ["usata_da_npc_id"], ["id"], ondelete="SET NULL")
            batch_op.create_foreign_key(batch_op.f("fk_status_istanza_usata_da_creatura_id_creatura_istanza"),
                                        "creatura_istanza", ["usata_da_creatura_id"], ["id"], ondelete="SET NULL")
            batch_op.create_check_constraint(batch_op.f("ck_status_istanza_finche_origine"),
                                             "finche_origine = 0 OR durata_s IS NULL")
        _ricrea_istanze(conn, espandi)
    pg = [] if organizzazioni else gruppo_iniziale(conn)
    if pg:
        log.info("D125: nasce «%s» con %s PG (id %s), nessun PNG.", NOME_GRUPPO, len(pg), pg)


def _conta(conn, nome: str) -> int:
    t = sa.Table(nome, sa.MetaData(), autoload_with=conn)
    return conn.scalar(sa.select(sa.func.count()).select_from(t)) or 0


def downgrade() -> None:
    conn = op.get_bind()
    if "finche_origine" in _colonne(conn, "status_istanza"):
        ist = sa.Table("status_istanza", sa.MetaData(), autoload_with=conn)
        n = conn.scalar(sa.select(sa.func.count()).select_from(ist).where(ist.c.finche_origine.is_(True))) or 0
        if n:
            log.warning("D124: %s istanze «finché l'origine lo mantiene» diventano perenni (il programma di prima non "
                        "conosce questa durata): toglile a mano se serve.", n)
        altri = conn.scalar(sa.select(sa.func.count()).select_from(ist).where(sa.or_(
            ist.c.usata_da_npc_id.is_not(None), ist.c.usata_da_creatura_id.is_not(None)))) or 0
        if altri:
            log.warning("D124: %s istanze perdono chi le ha causate (un PNG o una creatura).", altri)

        def contrai(batch_op):
            batch_op.drop_constraint(batch_op.f("ck_status_istanza_finche_origine"), type_="check")
            batch_op.drop_constraint(batch_op.f("fk_status_istanza_usata_da_creatura_id_creatura_istanza"),
                                     type_="foreignkey")
            batch_op.drop_constraint(batch_op.f("fk_status_istanza_usata_da_npc_id_npcs"), type_="foreignkey")
            batch_op.drop_column("finche_origine")
            batch_op.drop_column("usata_da_creatura_id")
            batch_op.drop_column("usata_da_npc_id")
        _ricrea_istanze(conn, contrai)
    if "durata_suggerita_origine" in _colonne(conn, "status"):
        st = sa.Table("status", sa.MetaData(), autoload_with=conn)
        n = conn.scalar(sa.select(sa.func.count()).select_from(st).where(st.c.durata_suggerita_origine.is_not(None))) or 0
        if n:
            log.warning("D124: %s status perdono il suggerimento «finché l'origine lo mantiene».", n)
        with op.batch_alter_table("status", schema=None, copy_from=st, recreate="always") as batch_op:
            batch_op.drop_column("durata_suggerita_origine")
    tabelle = _tabelle(conn)
    for nome in ("gruppo_membro", "gruppo"):
        if nome in tabelle:
            n = _conta(conn, nome)
            if n:
                log.warning("Il gruppo (D125): %s righe di `%s` tolte.", n, nome)
            op.drop_table(nome)
