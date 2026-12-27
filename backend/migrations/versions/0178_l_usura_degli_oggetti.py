"""L'usura degli oggetti: chi si consuma, chi si rompe, che cosa un pezzo toglie (D660, D661, D716).

Revisione 0178 (precedente: 0177).
- **Si toglie** `oggetto_istanza.durabilita`: quanto regge ancora è la durabilità massima meno l'usura che la copia ha addosso.
  Ciò che una copia aveva già perso diventa usura; a zero, è rotta.
- `pezzo_effetto`: il valore `toglie` di `cosa`, con `status_id`. `progetto.categoria_id`: quali oggetti si rielaborano.
- `routine_passo.progetto_id` e `possedimento_id`: la ricetta con cui un passo raccoglie, e dove.
- In un catalogo che c'è già nascono gli status «In uso», «Usura» e «Rotta», se nessuno ne ha i flag. Uno nuovo li ha dal seme.

Idempotente: ciò che c'è già non si tocca. All'indietro la durabilità torna scritta; i pezzi che tolgono, le
categorie dei progetti e i passi che raccolgono si perdono; gli status restano, senza i flag che il programma di prima non conosce.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0178'
down_revision = '0177'
branch_labels = None
depends_on = None

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.DateTime),
                sa.Column("updated_at", sa.DateTime))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String),
                     sa.Column("valore", sa.JSON(none_as_null=True)))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("stack_max", sa.Integer),
                  sa.Column("soglia", sa.Integer), sa.Column("diventa_id", sa.Integer), sa.Column("dispellabile", sa.Boolean))
scadenza = sa.Table("status_alla_scadenza", md, sa.Column("status_id", sa.Integer), sa.Column("applica_status_id", sa.Integer),
                    sa.Column("durata_s", sa.Integer), sa.Column("perenne", sa.Boolean), sa.Column("finche_origine", sa.Boolean),
                    sa.Column("stack", sa.Integer), sa.Column("valore", sa.Float), sa.Column("probabilita", sa.Float))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer), sa.Column("durabilita_max", sa.Integer))
copia = sa.Table("oggetto_istanza", md, sa.Column("id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                 sa.Column("durabilita", sa.Integer), sa.Column("suo_portatore_id", sa.Integer))
sopra = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("status_id", sa.Integer),
                 sa.Column("portatore_id", sa.Integer), sa.Column("durata_s", sa.Integer), sa.Column("stack", sa.Integer),
                 sa.Column("valore", sa.Float), sa.Column("scatto_s", sa.Integer), sa.Column("finche_origine", sa.Boolean),
                 sa.Column("visibile_al_giocatore", sa.Boolean), sa.Column("veicolo", sa.String), sa.Column("applicata_at", sa.DateTime))
portatore = sa.Table("portatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
pezzo_effetto = sa.Table("pezzo_effetto", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("cosa", sa.String))
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("decisione_tipo", sa.String),
                   sa.Column("contenuto", sa.JSON))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))

COPIA, EFFETTO, PROGETTO = "oggetto_istanza", "pezzo_effetto", "progetto"
PASSO = "routine_passo"
RACCOLTA = "progetto_id IS NULL OR (abilita_id IS NULL AND specie_id IS NULL AND oggetto_id IS NULL)"
COSE = ('danno', 'durabilita', 'statistica', 'abilita', 'requisito', 'uso', 'alleggerisce')
FLAGS = ("in_uso", "soglia_durabilita", "rotto")
IN_USO = "Lo si è usato da poco. Quando passa, resta un po' di usura."
USURA = "I segni dell'uso. Quando sono quanti ne regge l'oggetto, si rompe."
ROTTO = "Finché non lo si aggiusta non si usa e non dà niente."


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0089."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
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


def _ha(conn, tabella: str, colonna: str) -> bool:
    return colonna in {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ora():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def _voce(conn, nome: str, descrizione: str, flag: str, **campi) -> tuple[int, bool]:
    """L'id dello status con quel flag, e se è nato qui. Uno con lo stesso nome e senza il flag è un'altra cosa: resta com'è."""
    vid = conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == flag))
    if vid is not None:
        return vid, False
    while conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.nome_norm == nome.lower())) is not None:
        nome += " (oggetto)"
    ora = _ora()
    vid = conn.execute(sa.insert(voce).values(tipo="status", sottotipo="", nome=nome, nome_norm=nome.lower(), descrizione=descrizione,
                                              stato="definita", created_at=ora, updated_at=ora)).inserted_primary_key[0]
    conn.execute(sa.insert(status).values(voce_id=vid, polarita="cattivo", dispellabile=False, **campi))
    conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))
    return vid, True


def _semina(conn) -> tuple[int, int] | None:
    if conn.scalar(sa.select(voce.c.id).limit(1)) is None:
        return None
    rotto, _ = _voce(conn, "Rotta", ROTTO, "rotto", stack_max=1)
    usura, _ = _voce(conn, "Usura", USURA, "soglia_durabilita", soglia=60, diventa_id=rotto)
    in_uso, nato = _voce(conn, "In uso", IN_USO, "in_uso", stack_max=1, durata_suggerita_s=600)
    if nato:
        conn.execute(sa.insert(scadenza).values(status_id=in_uso, applica_status_id=usura, durata_s=None, perenne=True,
                                                finche_origine=False, stack=4, valore=0, probabilita=100))
    return usura, rotto


def _in_usura(conn, usura: int, rotto: int) -> None:
    for cid, suo, resta, massima in conn.execute(
            sa.select(copia.c.id, copia.c.suo_portatore_id, copia.c.durabilita, oggetto.c.durabilita_max)
            .join(oggetto, oggetto.c.voce_id == copia.c.oggetto_id)
            .where(copia.c.durabilita < oggetto.c.durabilita_max)).all():
        if suo is None:
            suo = conn.execute(sa.insert(portatore).values(tipo="copia")).inserted_primary_key[0]
            conn.execute(sa.update(copia).where(copia.c.id == cid).values(suo_portatore_id=suo))
        conn.execute(sa.insert(sopra).values(
            portatore_id=suo, status_id=usura if resta > 0 else rotto, stack=massima - resta if resta > 0 else 1, valore=0, scatto_s=0,
            finche_origine=False, visibile_al_giocatore=True, veicolo="sistema", applicata_at=_ora()))


def _cose(b, valori) -> None:
    b.create_check_constraint(b.f("ck_pezzo_effetto_cosa"), f"cosa IN ({', '.join(repr(v) for v in valori)})")


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha(conn, EFFETTO, "status_id"):
        with _Ricostruita(conn, EFFETTO) as b:
            b.drop_constraint(b.f("ck_pezzo_effetto_cosa"), type_="check")
            _cose(b, (*COSE, "toglie"))
            b.add_column(sa.Column("status_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_pezzo_effetto_status_id_status"), "status", ["status_id"], ["voce_id"])
            b.create_index(b.f("ix_pezzo_effetto_status_id"), ["status_id"], unique=False)
            b.create_check_constraint(b.f("ck_pezzo_effetto_toglie"), "(cosa = 'toglie') = (status_id IS NOT NULL)")
    if not _ha(conn, PROGETTO, "categoria_id"):
        with op.batch_alter_table(PROGETTO, schema=None) as b:
            b.add_column(sa.Column("categoria_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_progetto_categoria_id_categoria_oggetto"), "categoria_oggetto", ["categoria_id"], ["voce_id"])
            b.create_index(b.f("ix_progetto_categoria_id"), ["categoria_id"], unique=False)
            b.create_check_constraint(b.f("ck_progetto_categoria"), "categoria_id IS NULL OR oggetto_id IS NULL")
    if not _ha(conn, PASSO, "progetto_id"):
        with _Ricostruita(conn, PASSO) as b:
            b.add_column(sa.Column("progetto_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("possedimento_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_routine_passo_progetto_id_progetto"), "progetto", ["progetto_id"], ["voce_id"])
            b.create_foreign_key(b.f("fk_routine_passo_possedimento_id_possedimento"), "possedimento", ["possedimento_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_index(b.f("ix_routine_passo_progetto_id"), ["progetto_id"], unique=False)
            b.create_index(b.f("ix_routine_passo_possedimento_id"), ["possedimento_id"], unique=False)
            b.create_check_constraint(b.f("ck_routine_passo_dove"), "progetto_id IS NOT NULL OR possedimento_id IS NULL")
            b.create_check_constraint(b.f("ck_routine_passo_raccolta"), RACCOLTA)
    nati = _semina(conn)
    if _ha(conn, COPIA, "durabilita"):
        if nati is not None:
            _in_usura(conn, *nati)
        with _Ricostruita(conn, COPIA) as b:
            b.drop_constraint(b.f("ck_oggetto_istanza_durabilita"), type_="check")
            b.drop_column("durabilita")


def _richieste_di_prima(conn) -> None:
    """Le richieste sulle routine tornano senza le chiavi che la revisione di prima non conosce."""
    nuove = {"progetto_id", "possedimento_id"}
    for tid, c in conn.execute(sa.select(tickets.c.id, tickets.c.contenuto).where(tickets.c.decisione_tipo == "routine")).all():
        if any(nuove & set(p) for p in (c or {}).get("passi", [])):
            c = {**c, "passi": [{k: v for k, v in p.items() if k not in nuove} for p in c["passi"]]}
            conn.execute(sa.update(tickets).where(tickets.c.id == tid).values(contenuto=c))


def downgrade() -> None:
    conn = op.get_bind()
    con = {f: conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == f)) for f in FLAGS}
    if not _ha(conn, COPIA, "durabilita"):
        with _Ricostruita(conn, COPIA) as b:
            b.add_column(sa.Column("durabilita", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f("ck_oggetto_istanza_durabilita"), "durabilita IS NULL OR durabilita >= 0")
        massima = sa.select(oggetto.c.durabilita_max).where(oggetto.c.voce_id == copia.c.oggetto_id).scalar_subquery()
        conn.execute(sa.update(copia).values(durabilita=massima))
        for cid, sid, stack in conn.execute(sa.select(copia.c.id, sopra.c.status_id, sopra.c.stack)
                                            .join(copia, copia.c.suo_portatore_id == sopra.c.portatore_id)
                                            .where(sopra.c.status_id.in_([con["soglia_durabilita"], con["rotto"]]))).all():
            resta = 0 if sid == con["rotto"] else sa.case((copia.c.durabilita > stack, copia.c.durabilita - stack), else_=0)
            conn.execute(sa.update(copia).where(copia.c.id == cid, copia.c.durabilita.is_not(None)).values(durabilita=resta))
    conn.execute(sa.delete(sopra).where(sopra.c.status_id.in_([v for v in con.values() if v is not None]),
                                        sopra.c.portatore_id.in_(sa.select(portatore.c.id).where(portatore.c.tipo == "copia"))))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag.in_(FLAGS)))
    _richieste_di_prima(conn)
    if _ha(conn, PASSO, "progetto_id"):
        with _Ricostruita(conn, PASSO) as b:
            for ck in ("dove", "raccolta"):
                b.drop_constraint(b.f(f"ck_routine_passo_{ck}"), type_="check")
            for colonna, dove in (("progetto_id", "progetto"), ("possedimento_id", "possedimento")):
                b.drop_index(b.f(f"ix_routine_passo_{colonna}"))
                b.drop_constraint(b.f(f"fk_routine_passo_{colonna}_{dove}"), type_="foreignkey")
                b.drop_column(colonna)
    if _ha(conn, PROGETTO, "categoria_id"):
        with op.batch_alter_table(PROGETTO, schema=None) as b:
            b.drop_constraint(b.f("ck_progetto_categoria"), type_="check")
            b.drop_index(b.f("ix_progetto_categoria_id"))
            b.drop_constraint(b.f("fk_progetto_categoria_id_categoria_oggetto"), type_="foreignkey")
            b.drop_column("categoria_id")
    if _ha(conn, EFFETTO, "status_id"):
        conn.execute(sa.delete(pezzo_effetto).where(pezzo_effetto.c.cosa == "toglie"))
        with _Ricostruita(conn, EFFETTO) as b:
            b.drop_constraint(b.f("ck_pezzo_effetto_toglie"), type_="check")
            b.drop_constraint(b.f("ck_pezzo_effetto_cosa"), type_="check")
            _cose(b, COSE)
            b.drop_index(b.f("ix_pezzo_effetto_status_id"))
            b.drop_constraint(b.f("fk_pezzo_effetto_status_id_status"), type_="foreignkey")
            b.drop_column("status_id")
