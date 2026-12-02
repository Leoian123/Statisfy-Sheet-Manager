"""Le missioni, passo 1b (D256–D267; scelte tecniche 3882–3949).

Revisione 0061 (precedente: 0060).

- **L'orologio della campagna (D261)**: `campaigns.ora_gioco`, in secondi di gioco (parte da 0). Le scadenze dei finali
  diventano un'ora di quell'orologio: `missione_finale.scade_a` al posto di `secondi_rimasti`; il tempo impiegato di
  una partecipazione si legge da `aperta_ora` e `chiusa_ora` al posto di `secondi_trascorsi`. I valori che ci sono si
  portano sull'orologio fermo a 0: `scade_a` = i secondi che restavano, `aperta_ora` = meno i secondi trascorsi
  (`chiusa_ora` = 0 per una chiusa): scadenze e tempo impiegato restano gli stessi.
- **La storia (D263)**: `missione_partecipazione` tiene il titolo della missione e il nome del titolare di allora
  (`missione_titolo`, `titolare_nome`, riempiti da quelli di adesso); missione, PG e gruppo diventano `SET NULL`, e i
  vincoli ammettono una partecipazione senza missione o senza titolare solo se è chiusa. `missione_membro`: i
  portatori diventano `SET NULL` (la riga resta con il nome).
- **La missione successiva (D259)**: `missione_partecipazione.successiva` (vuota, `aperta`, `scartata`).
- **Chi conosce (D266)**: `missione_conoscenza.gruppo_id` accanto a `pg_id` (uno dei due), con i suoi vincoli unici.
- **Le fonti fuori dal catalogo (D264)**: `concessione.missione_id` accanto a `fonte_id` (una delle due).
- **Condividere (D267)**: la tabella `missione_offerta`.

Idempotente: ogni colonna e ogni tabella si aggiunge o si toglie solo se serve.

Tornando indietro (`downgrade`) si perde ciò che la 0060 non sa tenere, con il registro: le offerte, le righe di chi
conosce di un gruppo, le partecipazioni chiuse rimaste senza missione o senza titolare, le righe di membri senza id,
le concessioni delle missioni (le abilità che davano restano ai PG come loro: il programma di prima non sa toglierle).
Le scadenze tornano secondi rimasti (dall'ora dell'orologio), il tempo impiegato torna secondi trascorsi.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0061'
down_revision = '0060'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

STATI_OFFERTA = ('aperta', 'accettata', 'rifiutata', 'ritirata')
SUCCESSIVA = ('aperta', 'scartata')
TITOLARE_PRIMA = "(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1"
TITOLARE_DOPO = ("(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1 OR "
                 "(stato = 'chiusa' AND pg_id IS NULL AND gruppo_id IS NULL)")
PORTATORE_PRIMA = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"
PORTATORE_DOPO = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) <= 1"

md = sa.MetaData()
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True),
                     sa.Column("ora_gioco", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
gruppo = sa.Table("gruppo", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String))
missione = sa.Table("missione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("titolo", sa.String))
partecipazione = sa.Table(
    "missione_partecipazione", md, sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("missione_id", sa.Integer), sa.Column("pg_id", sa.Integer), sa.Column("gruppo_id", sa.Integer),
    sa.Column("stato", sa.String), sa.Column("secondi_trascorsi", sa.Integer), sa.Column("aperta_ora", sa.Integer),
    sa.Column("chiusa_ora", sa.Integer), sa.Column("missione_titolo", sa.String),
    sa.Column("titolare_nome", sa.String))
finale = sa.Table("missione_finale", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("partecipazione_id", sa.Integer), sa.Column("secondi_rimasti", sa.Integer),
                  sa.Column("scade_a", sa.Integer))
membro = sa.Table("missione_membro", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer))
conoscenza = sa.Table("missione_conoscenza", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("gruppo_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("missione_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer))
insight = sa.Table("insight", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0060."""

    def __init__(self, conn, tabella: str, auto: bool = True):
        self.conn, self.tabella, self.auto = conn, tabella, auto

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


def _fk(b, tabella: str, col: str, verso: str, ondelete: str | None, *, togli: bool = True) -> None:
    """La foreign key di `col` verso `verso` diventa con questo `ondelete` (stesso nome)."""
    nome = b.f(f"fk_{tabella}_{col}_{verso}")
    if togli:
        b.drop_constraint(nome, type_="foreignkey")
    b.create_foreign_key(nome, verso, [col], ["id"], ondelete=ondelete)


def _ck(b, tabella: str, nome: str, testo: str | None, *, togli: bool = True) -> None:
    if togli:
        b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
    if testo is not None:
        b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), testo)


def _ora(conn) -> int:
    return int(conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1)) or 0) \
        if "ora_gioco" in _colonne(conn, "campaigns") else 0


# ---------------------------------------------------------------- avanti

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "campaigns" in t and "ora_gioco" not in _colonne(conn, "campaigns"):
        with op.batch_alter_table("campaigns") as b:
            b.add_column(sa.Column("ora_gioco", sa.Integer(), server_default="0", nullable=False))

    # D264: la fonte fuori dal catalogo
    if "concessione" in t and "missione_id" not in _colonne(conn, "concessione"):
        with _Ricostruita(conn, "concessione") as b:
            b.alter_column("fonte_id", existing_type=sa.Integer(), nullable=True)
            b.add_column(sa.Column("missione_id", sa.Integer(), nullable=True))
            _fk(b, "concessione", "missione_id", "missione", "CASCADE", togli=False)
            b.create_index(b.f("ix_concessione_missione_id"), ["missione_id"], unique=False)
            _ck(b, "concessione", "fonte", "(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) = 1", togli=False)

    # D261, D263, D259: la partecipazione
    tab = "missione_partecipazione"
    if tab in t and "secondi_trascorsi" in _colonne(conn, tab):
        with op.batch_alter_table(tab) as b:
            for col in ("aperta_ora",):
                b.add_column(sa.Column(col, sa.Integer(), server_default="0", nullable=False))
            b.add_column(sa.Column("chiusa_ora", sa.Integer(), nullable=True))
            b.add_column(sa.Column("missione_titolo", sa.String(length=120), server_default="", nullable=False))
            b.add_column(sa.Column("titolare_nome", sa.String(length=120), server_default="", nullable=False))
            b.add_column(sa.Column("successiva", sa.String(length=10), nullable=True))
        p = partecipazione
        conn.execute(sa.update(p).values(
            aperta_ora=-p.c.secondi_trascorsi,
            chiusa_ora=sa.case((p.c.stato == "chiusa", 0), else_=None),
            missione_titolo=sa.func.coalesce(sa.select(missione.c.titolo).where(missione.c.id == p.c.missione_id)
                                             .scalar_subquery(), ""),
            titolare_nome=sa.func.coalesce(
                sa.select(characters.c.name).where(characters.c.id == p.c.pg_id).scalar_subquery(),
                sa.select(gruppo.c.nome).where(gruppo.c.id == p.c.gruppo_id).scalar_subquery(), "")))
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "secondi_trascorsi", None)
            b.drop_column("secondi_trascorsi")
            b.alter_column("missione_id", existing_type=sa.Integer(), nullable=True)
            _fk(b, tab, "missione_id", "missione", "SET NULL")
            _fk(b, tab, "pg_id", "characters", "SET NULL")
            _fk(b, tab, "gruppo_id", "gruppo", "SET NULL")
            _ck(b, tab, "titolare", TITOLARE_DOPO)
            _ck(b, tab, "missione", "missione_id IS NOT NULL OR stato = 'chiusa'", togli=False)
            _ck(b, tab, "successiva", "successiva IS NULL OR " + _in("successiva", SUCCESSIVA), togli=False)

    # D263: i membri restano con il nome
    tab = "missione_membro"
    if tab in t and "<= 1" not in str({c["name"]: c.get("sqltext") for c in
                                      sa.inspect(conn).get_check_constraints(tab)}.get("ck_missione_membro_portatore")):
        with _Ricostruita(conn, tab) as b:
            _fk(b, tab, "pg_id", "characters", "SET NULL")
            _fk(b, tab, "npc_id", "npcs", "SET NULL")
            _fk(b, tab, "creatura_id", "creatura_istanza", "SET NULL")
            _ck(b, tab, "portatore", PORTATORE_DOPO)

    # D261: la scadenza è un'ora dell'orologio
    tab = "missione_finale"
    if tab in t and "secondi_rimasti" in _colonne(conn, tab):
        with op.batch_alter_table(tab) as b:
            b.add_column(sa.Column("scade_a", sa.Integer(), nullable=True))
        conn.execute(sa.update(finale).where(finale.c.partecipazione_id.is_not(None),
                                             finale.c.secondi_rimasti.is_not(None))
                     .values(scade_a=finale.c.secondi_rimasti))
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "secondi_rimasti", None)
            b.drop_column("secondi_rimasti")

    # D266: chi conosce può essere un gruppo
    tab = "missione_conoscenza"
    # rieseguita dopo la 0070 (D329: il gruppo è diventato un'organizzazione, tabella `appartenenza`): nulla da fare
    if tab in t and "gruppo_id" not in _colonne(conn, tab) and "appartenenza" not in t:
        with _Ricostruita(conn, tab) as b:
            b.alter_column("pg_id", existing_type=sa.Integer(), nullable=True)
            b.add_column(sa.Column("gruppo_id", sa.Integer(), nullable=True))
            _fk(b, tab, "gruppo_id", "gruppo", "CASCADE", togli=False)
            b.create_index(b.f("ix_missione_conoscenza_gruppo_id"), ["gruppo_id"], unique=False)
            for col in ("finale_id", "missione_id", "obiettivo_id"):
                b.create_unique_constraint(b.f(f"uq_missione_conoscenza_gruppo_id_{col}"), ["gruppo_id", col])
            _ck(b, tab, "soggetto", "(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1", togli=False)

    # D267: le offerte
    tab = "missione_offerta"
    if tab not in t:
        op.create_table(
            tab, sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("partecipazione_id", sa.Integer(), nullable=False),
            sa.Column("da_pg_id", sa.Integer(), nullable=False), sa.Column("a_pg_id", sa.Integer(), nullable=False),
            sa.Column("stato", sa.String(length=10), server_default="aperta", nullable=False),
            sa.Column("creata_at", sa.String(length=40), server_default="", nullable=False),
            sa.Column("decisa_at", sa.String(length=40), nullable=True),
            sa.Column("nata_id", sa.Integer(), nullable=True),
            sa.CheckConstraint("da_pg_id <> a_pg_id", name=op.f("ck_missione_offerta_altro_pg")),
            sa.CheckConstraint(_in("stato", STATI_OFFERTA), name=op.f("ck_missione_offerta_stato")),
            sa.ForeignKeyConstraint(["a_pg_id"], ["characters.id"], name=op.f("fk_missione_offerta_a_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["da_pg_id"], ["characters.id"],
                                    name=op.f("fk_missione_offerta_da_pg_id_characters"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["nata_id"], ["missione_partecipazione.id"],
                                    name=op.f("fk_missione_offerta_nata_id_missione_partecipazione"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["partecipazione_id"], ["missione_partecipazione.id"],
                                    name=op.f("fk_missione_offerta_partecipazione_id_missione_partecipazione"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_missione_offerta")), sqlite_autoincrement=True)
        for col in ("a_pg_id", "da_pg_id", "nata_id", "partecipazione_id"):
            op.create_index(op.f(f"ix_missione_offerta_{col}"), tab, [col], unique=False)


# ---------------------------------------------------------------- indietro

def _orfane(conn) -> None:
    """Con le foreign key spente durante la migrazione il database non toglie le righe figlie di una partecipazione
    tolta: si tolgono qui, dalle figlie alle nipoti (`(tabella, colonna, tabella a cui punta)`)."""
    for figlia, col, madre in (("missione_obiettivo", "partecipazione_id", "missione_partecipazione"),
                               ("missione_finale", "partecipazione_id", "missione_partecipazione"),
                               ("missione_membro", "partecipazione_id", "missione_partecipazione"),
                               ("missione_ricompensa", "partecipazione_id", "missione_partecipazione"),
                               ("missione_ricompensa", "finale_id", "missione_finale"),
                               ("missione_condizione", "finale_id", "missione_finale"),
                               ("missione_condizione", "obiettivo_id", "missione_obiettivo"),
                               ("missione_conoscenza", "finale_id", "missione_finale"),
                               ("missione_conoscenza", "obiettivo_id", "missione_obiettivo")):
        ft = sa.Table(figlia, sa.MetaData(), sa.Column(col, sa.Integer))
        mt = sa.Table(madre, sa.MetaData(), sa.Column("id", sa.Integer))
        conn.execute(sa.delete(ft).where(ft.c[col].is_not(None), ft.c[col].not_in(sa.select(mt.c.id))))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    ora = _ora(conn)
    if "missione_offerta" in t:
        n = conn.scalar(sa.select(sa.func.count()).select_from(sa.table("missione_offerta"))) or 0
        if n:
            log.warning("Missioni: %s offerte di condivisione si perdono (D267).", n)
        op.drop_table("missione_offerta")

    tab = "missione_conoscenza"
    if tab in t and "gruppo_id" in _colonne(conn, tab):
        n = conn.execute(sa.delete(conoscenza).where(conoscenza.c.gruppo_id.is_not(None))).rowcount
        if n:
            log.warning("Missioni: %s righe di chi conosce di un gruppo si perdono (D266).", n)
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "soggetto", None)
            for col in ("finale_id", "missione_id", "obiettivo_id"):
                b.drop_constraint(b.f(f"uq_missione_conoscenza_gruppo_id_{col}"), type_="unique")
            b.drop_index(b.f("ix_missione_conoscenza_gruppo_id"))
            b.drop_constraint(b.f("fk_missione_conoscenza_gruppo_id_gruppo"), type_="foreignkey")
            b.drop_column("gruppo_id")
            b.alter_column("pg_id", existing_type=sa.Integer(), nullable=False)

    tab = "missione_finale"
    if tab in t and "scade_a" in _colonne(conn, tab):
        with op.batch_alter_table(tab) as b:
            b.add_column(sa.Column("secondi_rimasti", sa.Integer(), nullable=True))
        conn.execute(sa.update(finale).where(finale.c.scade_a.is_not(None)).values(
            secondi_rimasti=sa.case((finale.c.scade_a > ora, finale.c.scade_a - ora), else_=0)))
        with _Ricostruita(conn, tab) as b:
            b.drop_column("scade_a")
            _ck(b, tab, "secondi_rimasti", "secondi_rimasti IS NULL OR secondi_rimasti >= 0", togli=False)

    tab = "missione_membro"
    if tab in t and "<= 1" in str({c["name"]: c.get("sqltext") for c in
                                  sa.inspect(conn).get_check_constraints(tab)}.get("ck_missione_membro_portatore")):
        n = conn.execute(sa.delete(membro).where(membro.c.pg_id.is_(None), membro.c.npc_id.is_(None),
                                                 membro.c.creatura_id.is_(None))).rowcount
        if n:
            log.warning("Missioni: %s righe di membri che non ci sono più si perdono (D263).", n)
        with _Ricostruita(conn, tab) as b:
            _fk(b, tab, "pg_id", "characters", "CASCADE")
            _fk(b, tab, "npc_id", "npcs", "CASCADE")
            _fk(b, tab, "creatura_id", "creatura_istanza", "CASCADE")
            _ck(b, tab, "portatore", PORTATORE_PRIMA)

    tab = "missione_partecipazione"
    if tab in t and "secondi_trascorsi" not in _colonne(conn, tab):
        p = partecipazione
        orfane = conn.execute(sa.delete(p).where(sa.or_(p.c.missione_id.is_(None),
                                                        sa.and_(p.c.pg_id.is_(None), p.c.gruppo_id.is_(None)))))
        if orfane.rowcount:
            log.warning("Missioni: %s partecipazioni chiuse senza missione o senza titolare si perdono (D263), con i "
                        "loro obiettivi, finali e resoconti.", orfane.rowcount)
            _orfane(conn)
        with op.batch_alter_table(tab) as b:
            b.add_column(sa.Column("secondi_trascorsi", sa.Integer(), server_default="0", nullable=False))
        fine = sa.func.coalesce(p.c.chiusa_ora, ora)
        conn.execute(sa.update(p).values(secondi_trascorsi=sa.case((fine > p.c.aperta_ora, fine - p.c.aperta_ora),
                                                                  else_=0)))
        with _Ricostruita(conn, tab) as b:
            for nome in ("missione", "successiva"):
                _ck(b, tab, nome, None)
            for col in ("aperta_ora", "chiusa_ora", "missione_titolo", "titolare_nome", "successiva"):
                b.drop_column(col)
            b.alter_column("missione_id", existing_type=sa.Integer(), nullable=False)
            _fk(b, tab, "missione_id", "missione", "CASCADE")
            _fk(b, tab, "pg_id", "characters", "CASCADE")
            _fk(b, tab, "gruppo_id", "gruppo", "CASCADE")
            _ck(b, tab, "titolare", TITOLARE_PRIMA)
            _ck(b, tab, "secondi_trascorsi", "secondi_trascorsi >= 0", togli=False)

    if "concessione" in t and "missione_id" in _colonne(conn, "concessione"):
        via = sa.select(concessione.c.id).where(concessione.c.missione_id.is_not(None))
        n = conn.scalar(sa.select(sa.func.count()).select_from(via.subquery())) or 0
        if n:
            tenute = conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(via))
                                  .values(concessione_id=None)).rowcount
            log.warning("Missioni: %s concessioni delle missioni si perdono (D264); %s abilità che davano restano ai "
                        "PG come loro (il programma di prima non sa toglierle).", n, tenute)
            conn.execute(sa.update(insight).where(insight.c.concessione_id.in_(via)).values(concessione_id=None))
            conn.execute(sa.delete(consegna).where(consegna.c.concessione_id.in_(via)))
            conn.execute(sa.delete(concessione).where(concessione.c.missione_id.is_not(None)))
        with _Ricostruita(conn, "concessione") as b:
            _ck(b, "concessione", "fonte", None)
            b.drop_index(b.f("ix_concessione_missione_id"))
            b.drop_constraint(b.f("fk_concessione_missione_id_missione"), type_="foreignkey")
            b.drop_column("missione_id")
            b.alter_column("fonte_id", existing_type=sa.Integer(), nullable=False)

    if "campaigns" in t and "ora_gioco" in _colonne(conn, "campaigns"):
        with _Ricostruita(conn, "campaigns", auto=False) as b:
            b.drop_column("ora_gioco")
