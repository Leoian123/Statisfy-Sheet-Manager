"""D122, status che si escludono: la regola di ramo (docs/migrazione/archivio/D120_D122.md, PROPOSTA_D122.md, confermata
dall'autore il 26/11/2026).

Revisione 0042 (precedente: 0041).
- **Espandi**:
  - `status_genitore`: i genitori in più di uno status (come `abilita_genitore` di D99); `status.parent_id` resta il
    primo genitore;
  - su `status`: `unibile` (vuoto = non dichiarato), `priorita` (vuoto = ereditata), `eccezione_priorita` (l'eccezione
    «si unisce comunque» con la sua priorità; vuoto = nessuna);
  - su `status_istanza`: `eccezione_priorita`, l'eccezione data all'istanza da un'abilità passiva di chi l'ha applicata;
  - `eccezione_status`: su un'abilità passiva, «gli status X che applico si uniscono comunque, con questa priorità»;
  - `status_combinazione.risultato_id` può essere vuoto (D12 esteso: accettata, i due status si tolgono e basta).
- **Trasforma** (PROPOSTA_D122): ogni categoria diventa uno status capostipite e i suoi status ne diventano derivati.
  Per ogni valore di `categoria`, il capostipite è lo status più vecchio della categoria il cui genitore non ne fa
  parte; dichiara `unibile` = no (se non dichiara già qualcosa). Gli altri status della categoria senza genitore ne
  diventano derivati. Riconosciuti dalla colonna, mai dal nome. Sui dati veri c'è una sola categoria, `forma`, con un
  solo status («Forma»): «Forma» dichiara `unibile` = no e nient'altro cambia.
- **Contrai**: la colonna `status.categoria` sparisce.
- **Elenca**: le meccaniche salvate che usano ancora l'operazione `trasforma`, tolta da D122 (una trasformazione è
  l'applicazione di uno status derivato da «Forma»). Non si convertono: il registro le nomina. Sui dati veri: nessuna.

Idempotente: tabelle e colonne si creano se mancano; senza la colonna `categoria` la conversione non trova nulla.

Tornando indietro: `categoria` torna, `forma` per ogni capostipite che dichiara `unibile` = no (il programma di prima
riconosce così lo status di base delle trasformazioni); le colonne e le tabelle nuove si tolgono, il registro dice
quante righe si perdono; una combinazione con il risultato vuoto si toglie (il programma di prima non la conosce).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0042'
down_revision = '0041'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CATEGORIA_DOWNGRADE = "forma"  # l'unica categoria che il programma di prima conosce
OP_TOLTA = "trasforma"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
combinazione = sa.Table("status_combinazione", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("risultato_id", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _riflessa(conn, nome: str) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn)


def _status(conn) -> sa.Table:
    return sa.Table("status", sa.MetaData(), autoload_with=conn)


def converti(conn) -> list[dict]:
    """Le categorie diventano alberi. Ritorna [{categoria, capostipite, figli[]}] di ciò che è cambiato."""
    if "categoria" not in _colonne(conn, "status"):
        return []
    st = _status(conn)
    righe = conn.execute(sa.select(st.c.voce_id, st.c.parent_id, st.c.categoria, st.c.unibile)
                         .where(st.c.categoria.is_not(None)).order_by(st.c.voce_id)).all()
    per_cat: dict[str, list] = {}
    for r in righe:
        per_cat.setdefault(r.categoria, []).append(r)
    out = []
    for cat, membri in per_cat.items():
        ids = {r.voce_id for r in membri}
        capo = next((r for r in membri if r.parent_id is None or r.parent_id not in ids), None)
        if capo is None:  # un ciclo non c'è (lo vieta il servizio): per prudenza, nulla
            continue
        if capo.unibile is None:
            conn.execute(st.update().where(st.c.voce_id == capo.voce_id).values(unibile=False))
        figli = [r.voce_id for r in membri if r.voce_id != capo.voce_id and r.parent_id is None]
        if figli:
            conn.execute(st.update().where(st.c.voce_id.in_(figli)).values(parent_id=capo.voce_id))
        out.append({"categoria": cat, "capostipite": capo.voce_id, "figli": figli,
                    "unibile": capo.unibile if capo.unibile is not None else False})
    return out


def _usa_trasforma(mech) -> bool:
    def giu(effetti) -> bool:
        return any(isinstance(e, dict) and (e.get("op") == OP_TOLTA or giu(e.get("figli") or []))
                   for e in effetti or [])
    return isinstance(mech, dict) and giu(mech.get("effetti"))


def con_trasforma(conn) -> list[tuple[str, int, str]]:
    """Le meccaniche salvate che usano ancora `trasforma`: [(dove, id, nome)]."""
    out = []
    for vid, mech, nome in conn.execute(sa.select(abilita.c.voce_id, abilita.c.mech, voce.c.nome)
                                        .join(voce, voce.c.id == abilita.c.voce_id)):
        if _usa_trasforma(mech):
            out.append(("abilità", vid, nome))
    for pid, mech in conn.execute(sa.select(particolarita.c.id, particolarita.c.mech)):
        if _usa_trasforma(mech):
            out.append(("particolarità", pid, ""))
    return out


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "status_genitore" not in tabelle:
        op.create_table(
            "status_genitore",
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.Column("genitore_id", sa.Integer(), nullable=False),
            sa.CheckConstraint("status_id <> genitore_id", name=op.f("ck_status_genitore_distinti")),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"], name=op.f("fk_status_genitore_status_id_status"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["genitore_id"], ["status.voce_id"],
                                    name=op.f("fk_status_genitore_genitore_id_status"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("status_id", "genitore_id", name=op.f("pk_status_genitore")))
        with op.batch_alter_table("status_genitore", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_status_genitore_genitore_id"), ["genitore_id"], unique=False)
    if "eccezione_status" not in tabelle:
        op.create_table(
            "eccezione_status",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.Column("priorita", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"],
                                    name=op.f("fk_eccezione_status_abilita_id_abilita"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"],
                                    name=op.f("fk_eccezione_status_status_id_status"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_eccezione_status")),
            sa.UniqueConstraint("abilita_id", "status_id", name=op.f("uq_eccezione_status_abilita_id_status_id")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("eccezione_status", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_eccezione_status_abilita_id"), ["abilita_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_eccezione_status_status_id"), ["status_id"], unique=False)
    if "eccezione_priorita" not in _colonne(conn, "status_istanza"):
        with op.batch_alter_table("status_istanza", schema=None) as batch_op:
            batch_op.add_column(sa.Column("eccezione_priorita", sa.Integer(), nullable=True))
    colonne = _colonne(conn, "status")
    if "unibile" not in colonne:
        with op.batch_alter_table("status", schema=None) as batch_op:
            batch_op.add_column(sa.Column("unibile", sa.Boolean(), nullable=True))
            batch_op.add_column(sa.Column("priorita", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("eccezione_priorita", sa.Integer(), nullable=True))
    for c in converti(conn):
        log.info("D122: la categoria «%s» è ora l'albero dello status %s, che dichiara «unibile» = %s%s.",
                 c["categoria"], c["capostipite"], "sì" if c["unibile"] else "no",
                 f"; ne derivano ora {c['figli']}" if c["figli"] else "")
    if "categoria" in _colonne(conn, "status"):
        with op.batch_alter_table("status", schema=None, copy_from=_riflessa(conn, "status"),
                                  recreate="always") as batch_op:
            batch_op.drop_column("categoria")
    ris = [c for c in sa.inspect(conn).get_columns("status_combinazione") if c["name"] == "risultato_id"]
    if ris and not ris[0]["nullable"]:
        with op.batch_alter_table("status_combinazione", schema=None,
                                  copy_from=_riflessa(conn, "status_combinazione"), recreate="always") as batch_op:
            batch_op.alter_column("risultato_id", existing_type=sa.Integer(), nullable=True)
    for dove, i, nome in con_trasforma(conn):
        log.warning("D122: %s %s%s usa ancora l'operazione «trasforma», che non c'è più: una trasformazione è "
                    "l'applicazione di uno status derivato da «Forma». Riscrivila dall'editor.",
                    dove, i, f" («{nome}»)" if nome else "")


def _conta(conn, nome: str) -> int:
    t = sa.Table(nome, sa.MetaData(), autoload_with=conn)
    return conn.scalar(sa.select(sa.func.count()).select_from(t)) or 0


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    vuote = conn.execute(combinazione.delete().where(combinazione.c.risultato_id.is_(None))).rowcount
    if vuote:
        log.warning("Combinazioni (D122): %s con il risultato vuoto tolte (il programma di prima non le conosce).", vuote)
    ris = [c for c in sa.inspect(conn).get_columns("status_combinazione") if c["name"] == "risultato_id"]
    if ris and ris[0]["nullable"]:
        with op.batch_alter_table("status_combinazione", schema=None,
                                  copy_from=_riflessa(conn, "status_combinazione"), recreate="always") as batch_op:
            batch_op.alter_column("risultato_id", existing_type=sa.Integer(), nullable=False)
    colonne = _colonne(conn, "status")
    if "categoria" not in colonne:
        with op.batch_alter_table("status", schema=None) as batch_op:
            batch_op.add_column(sa.Column("categoria", sa.String(length=40), nullable=True))
    if "unibile" in _colonne(conn, "status"):
        st = _status(conn)
        conn.execute(st.update().where(st.c.parent_id.is_(None), st.c.unibile.is_(False))
                     .values(categoria=CATEGORIA_DOWNGRADE))
        dichiarati = conn.scalar(sa.select(sa.func.count()).select_from(st).where(
            sa.or_(st.c.unibile.is_not(None), st.c.priorita.is_not(None), st.c.eccezione_priorita.is_not(None)))) or 0
        if dichiarati:
            log.warning("Regola di ramo (D122): %s status perdono «unibile», la priorità o l'eccezione.", dichiarati)
        with op.batch_alter_table("status", schema=None, copy_from=_riflessa(conn, "status"),
                                  recreate="always") as batch_op:
            batch_op.drop_column("eccezione_priorita")
            batch_op.drop_column("priorita")
            batch_op.drop_column("unibile")
    if "eccezione_priorita" in _colonne(conn, "status_istanza"):
        # `status_istanza` ha AUTOINCREMENT: la ricostruzione tiene il contatore degli id (un id non si riusa mai)
        seq = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
        ultimo = conn.scalar(sa.select(seq.c.seq).where(seq.c.name == "status_istanza")) \
            if conn.dialect.name == "sqlite" and sa.inspect(conn).has_table("sqlite_sequence") else None
        prima = sa.Table("status_istanza", sa.MetaData(), autoload_with=conn, sqlite_autoincrement=True)
        with op.batch_alter_table("status_istanza", schema=None, copy_from=prima, recreate="always") as batch_op:
            batch_op.drop_column("eccezione_priorita")
        if ultimo is not None:
            ora = conn.scalar(sa.select(seq.c.seq).where(seq.c.name == "status_istanza"))
            if ora is None:
                conn.execute(sa.insert(seq).values(name="status_istanza", seq=ultimo))
            elif ora < ultimo:
                conn.execute(sa.update(seq).where(seq.c.name == "status_istanza").values(seq=ultimo))
    for nome in ("eccezione_status", "status_genitore"):
        if nome in tabelle:
            n = _conta(conn, nome)
            if n:
                log.warning("Regola di ramo (D122): %s righe di `%s` tolte.", n, nome)
            op.drop_table(nome)
