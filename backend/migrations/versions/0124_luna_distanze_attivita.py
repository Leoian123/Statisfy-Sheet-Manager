"""Il tempo, la luna e le strade (D510; tavolo simulato del 7 dicembre, risposte dell'8 dicembre: «fasi della luna nel
calendario, distanze fra possedimenti, attività di veglia e di viaggio. Questi dati saranno anche contratti della
mappa: non vanno resi vincolanti, devono restare aperti a un incapsulamento futuro»).

Revisione 0124 (precedente: 0123).
- **Nuova** `calendario_luna`: le lune di un calendario, facoltative (nessuna di partenza). Il ciclo in giorni del
  calendario, la fase all'ora zero dell'orologio (frazione del ciclo: 0 nuova, 0,5 piena), i nomi delle fasi (vuoto:
  quelli di partenza dell'app).
- **Nuova** `mezzo_viaggio`: i mezzi di viaggio, dati del mondo. Di partenza «A piedi» e «A cavallo».
- **Nuova** `distanza`: fra due possedimenti, in ore per un mezzo. Nessuna velocità nelle regole.
- **Le attività «Veglia» e «Viaggio»** (contesti del catalogo, come il Riposo): di partenza ricevono le stesse regole
  di rigenerazione del contesto «Fuori combattimento» di quel DB (riconosciuto dall'altro nome `fuori` o dal nome),
  copiate con le loro formule; se quel contesto non c'è nascono senza regole. Un DB appena creato (nessun utente)
  le riceve dal seed dell'app, per ultime. Il Master le cambia (D510, «Da
  confermare»). `semina_attivita` la usa anche l'app su un DB nuovo (app/risorse.py `assicura_attivita`).

Idempotente: le tabelle solo se mancano, i mezzi e le attività solo se non c'è già una voce o una riga con quel nome.
All'indietro le tre tabelle si tolgono; le due attività restano nel catalogo (sono contesti validi anche prima).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0124'
down_revision = '0123'
branch_labels = None
depends_on = None

MEZZI = ("A piedi", "A cavallo")
# D510: le attività nuove e il contesto da cui copiano le regole di partenza
ATTIVITA = (
    ("Veglia", "Svegli fuori dagli scontri: di guardia, di veglia. Di partenza rigenera come «Fuori combattimento» "
               "(D510): le regole le cambia il Master."),
    ("Viaggio", "In cammino da un luogo all'altro. Di partenza rigenera come «Fuori combattimento» (D510): le regole "
                "le cambia il Master."),
)
FUORI = ("fuori", "fuori combattimento")  # l'altro nome e il nome del contesto «Fuori combattimento», normalizzati
FONTE = "Come «Fuori combattimento» (D510)"

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
contesto = sa.Table("contesto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
formula = sa.Table("formula", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base", sa.Float),
                   sa.Column("fonte", sa.String))
formula_termine = sa.Table(
    "formula_termine", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("formula_id", sa.Integer),
    sa.Column("statistica_id", sa.Integer), sa.Column("risorsa_max_id", sa.Integer),
    sa.Column("moltiplicatore", sa.Float), sa.Column("divisore", sa.Float))
regen = sa.Table(
    "risorsa_rigenerazione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("risorsa_id", sa.Integer),
    sa.Column("contesto_id", sa.Integer), sa.Column("formula_id", sa.Integer), sa.Column("ogni_secondi", sa.Integer),
    sa.Column("chiave", sa.String), sa.Column("etichetta", sa.String), sa.Column("unita", sa.String))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
mezzo = sa.Table("mezzo_viaggio", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _contesto_fuori(conn) -> int | None:
    """Il contesto «Fuori combattimento»: quello con l'altro nome `fuori`, altrimenti quello con il nome."""
    vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                      .join(contesto, contesto.c.voce_id == voce.c.id)
                      .where(voce.c.tipo == "contesto", voce_alias.c.testo_norm == FUORI[0]).order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(contesto, contesto.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "contesto", voce.c.nome_norm == FUORI[1]).order_by(voce.c.id).limit(1))
    return vid


def _copia_regole(conn, da: int, verso: list[int]) -> int:
    """Le regole di rigenerazione del contesto `da` copiate nei contesti `verso`, ognuna con una formula nuova (mai
    condivisa) e senza chiave (non compaiono fra i valori derivati della scheda). Per risorsa e poi per contesto, come
    le scrive l'import del file del seme (D467, che segue l'ordine dei nomi): così un DB nuovo dal file e uno dal codice hanno gli stessi id.
    Ritorna quante."""
    n = 0
    # nell'ordine del file del seme: le risorse per nome (normalizzato), e in ognuna i contesti per nome
    for g in conn.execute(sa.select(regen).join(voce, voce.c.id == regen.c.risorsa_id).where(regen.c.contesto_id == da)
                          .order_by(voce.c.nome_norm, regen.c.id)).all():
        f = conn.execute(sa.select(formula).where(formula.c.id == g.formula_id)).first()
        termini = conn.execute(sa.select(formula_termine).where(formula_termine.c.formula_id == g.formula_id)
                               .order_by(formula_termine.c.id)).all()
        for cid in verso:
            fid = conn.execute(formula.insert().values(base=f.base if f else 0, fonte=FONTE)).inserted_primary_key[0]
            for t in termini:
                conn.execute(formula_termine.insert().values(formula_id=fid, statistica_id=t.statistica_id,
                                                             risorsa_max_id=t.risorsa_max_id,
                                                             moltiplicatore=t.moltiplicatore, divisore=t.divisore))
            conn.execute(regen.insert().values(risorsa_id=g.risorsa_id, contesto_id=cid, formula_id=fid,
                                               ogni_secondi=g.ogni_secondi, chiave=None, etichetta=None,
                                               unita=g.unita or ""))
            n += 1
    return n


def semina_attivita(conn) -> dict:
    """**Le attività «Veglia» e «Viaggio»** (D510) e i mezzi di partenza, se mancano. Un contesto che c'è già con quel
    nome non si tocca (il Master può averlo cambiato). Ritorna {attivita, regole, mezzi}: quante righe sono nate."""
    fatte = {"attivita": 0, "regole": 0, "mezzi": 0}
    tab = _tabelle(conn)
    # un DB appena creato (nessun utente): le attività le scrive il seed dell'app, dopo il catalogo del seme, perché
    # le voci nate qui prenderebbero gli id che il file del seme dà ad altre
    if {"contesto", "users"} <= tab and conn.scalar(sa.select(users.c.id).limit(1)) is not None:
        ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        fuori = _contesto_fuori(conn)
        nate = []
        for nome, descr in ATTIVITA:
            if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "contesto", voce.c.sottotipo == "",
                                                      voce.c.nome_norm == norm(nome))) is not None:
                continue
            vid = conn.execute(voce.insert().values(tipo="contesto", sottotipo="", nome=nome, nome_norm=norm(nome),
                                                    descrizione=descr, stato="definita", created_at=ora,
                                                    updated_at=ora, version=1)).inserted_primary_key[0]
            conn.execute(contesto.insert().values(voce_id=vid))
            fatte["attivita"] += 1
            nate.append(vid)
        if fuori is not None and nate:
            fatte["regole"] += _copia_regole(conn, fuori, nate)
    if "mezzo_viaggio" in tab:
        for nome in MEZZI:
            if conn.scalar(sa.select(mezzo.c.id).where(mezzo.c.nome == nome)) is None:
                conn.execute(mezzo.insert().values(nome=nome))
                fatte["mezzi"] += 1
    return fatte


def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    if "calendario_luna" not in t and "calendario" in t:
        n = "calendario_luna"
        op.create_table(
            n,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("calendario_id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=40), nullable=False),
            sa.Column("ciclo_giorni", sa.Float(), nullable=False),
            sa.Column("fase_zero", sa.Float(), server_default="0", nullable=False),
            sa.Column("fasi", sa.JSON(), nullable=True),
            sa.CheckConstraint("ciclo_giorni > 0", name=op.f("ck_calendario_luna_ciclo")),
            sa.CheckConstraint("fase_zero >= 0 AND fase_zero < 1", name=op.f("ck_calendario_luna_fase_zero")),
            sa.ForeignKeyConstraint(["calendario_id"], ["calendario.voce_id"],
                                    name=op.f("fk_calendario_luna_calendario_id_calendario"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_calendario_luna")),
            sa.UniqueConstraint("calendario_id", "nome", name=op.f("uq_calendario_luna_calendario_id_nome")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_calendario_luna_calendario_id"), n, ["calendario_id"], unique=False)
    if "mezzo_viaggio" not in t:
        op.create_table(
            "mezzo_viaggio",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=60), nullable=False),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_mezzo_viaggio")),
            sa.UniqueConstraint("nome", name=op.f("uq_mezzo_viaggio_nome")),
            sqlite_autoincrement=True)
    if "distanza" not in t and "possedimento" in t:
        n = "distanza"
        op.create_table(
            n,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("da_id", sa.Integer(), nullable=False),
            sa.Column("a_id", sa.Integer(), nullable=False),
            sa.Column("mezzo_id", sa.Integer(), nullable=False),
            sa.Column("ore", sa.Float(), nullable=False),
            sa.Column("nota", sa.String(length=200), server_default="", nullable=False),
            sa.CheckConstraint("da_id <> a_id", name=op.f("ck_distanza_luoghi")),
            sa.CheckConstraint("ore > 0", name=op.f("ck_distanza_ore")),
            sa.ForeignKeyConstraint(["da_id"], ["possedimento.id"], name=op.f("fk_distanza_da_id_possedimento"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["a_id"], ["possedimento.id"], name=op.f("fk_distanza_a_id_possedimento"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["mezzo_id"], ["mezzo_viaggio.id"], name=op.f("fk_distanza_mezzo_id_mezzo_viaggio"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_distanza")),
            sa.UniqueConstraint("da_id", "a_id", "mezzo_id", name=op.f("uq_distanza_da_id_a_id_mezzo_id")),
            sqlite_autoincrement=True)
        for c in ("da_id", "a_id", "mezzo_id"):
            op.create_index(op.f(f"ix_distanza_{c}"), n, [c], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    if "voce" not in _tabelle(conn):
        return
    _crea_tabelle(conn)
    semina_attivita(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    for n in ("distanza", "mezzo_viaggio", "calendario_luna"):
        if n in t:
            op.drop_table(n)
