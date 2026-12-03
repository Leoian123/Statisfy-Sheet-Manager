"""Risorse, formule, contesti e tempo: `contesto`, `formula`, `formula_termine`, `risorsa`, `risorsa_rigenerazione`,
`pg_risorsa` (passo 4, docs/migrazione/SCHEMA.md §3.2 e §4.2; D9, D15, D26, D28).

Revisione 0006 (precedente: 0005). «Espandi» e «trasforma»: crea le tabelle, vi scrive i valori di partenza del
catalogo e vi porta le risorse attuali dei personaggi dalla colonna JSON `characters.resources`, che resta dov'è
(si contrae più avanti, solo dopo conferma) ma non è più letta né scritta dall'app.
- Contesti: Combattimento (flag `turno_scontro`), Fuori combattimento (alias «fuori»), Meditazione.
- Risorse e formule (seed provvisori, D26: sono le regole che il programma applicava finora):
    HP = 100 + VIT×15           rigenera VIT/10 ogni 60 s fuori combattimento
    MP = 50 + INT×10            rigenera il 15% del massimo di MP ogni 6 s in combattimento
    SP = 50 + STR×5 + DEX×5     rigenera il 25% del massimo di SP ogni 6 s in combattimento
    KI = 100 + KI×8             rigenera VIT/30 ogni 6 s in combattimento, VIT/15 ogni 60 s fuori, VIT/5 ogni 60 s
                                in meditazione. Ha il flag `segue_statistica`: la possiede chi ha la statistica KI.
- Ogni personaggio riceve la riga di HP, MP e SP; quella del KI solo chi ha la statistica KI. `attuale` è il valore
  che aveva nel JSON; se mancava resta vuoto, che significa «al massimo» (come faceva `seed.migrate` per il KI).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
import math
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None

TURNO = 6
# (nome, flag, alias)
CONTESTI = [("Combattimento", "turno_scontro", None), ("Fuori combattimento", None, "fuori"), ("Meditazione", None, None)]
# Termini: (riferimento, moltiplicatore, divisore); «X max» = massimo della risorsa X, altrimenti codice di statistica.
# Rigenerazioni: (indice del contesto, ogni secondi, base, termini, chiave sulla scheda, etichetta, unità mostrata).
RISORSE = [
    {"codice": "HP", "nome": "Vita", "di_sistema": True, "colore": "var(--hp)", "fonte": "Regole",
     "base": 100, "termini": [("VIT", 15, 1)], "descrizione": None, "segue": False,
     "regen": [(1, 60, 0, [("VIT", 1, 10)], "regen", "Regen HP", "HP/min")]},
    {"codice": "MP", "nome": "Mana", "di_sistema": True, "colore": "var(--mp)", "fonte": "Regole",
     "base": 50, "termini": [("INT", 10, 1)], "descrizione": None, "segue": False,
     "regen": [(0, TURNO, 0, [("MP max", 15, 100)], None, None, "")]},
    {"codice": "SP", "nome": "Stamina", "di_sistema": True, "colore": "var(--sp)",
     "fonte": "Regole (confermata il 19/11/2026)",
     "base": 50, "termini": [("STR", 5, 1), ("DEX", 5, 1)], "descrizione": None, "segue": False,
     "regen": [(0, TURNO, 0, [("SP max", 25, 100)], None, None, "")]},
    {"codice": "KI", "nome": "KI", "di_sistema": False, "colore": "var(--ki)", "fonte": "Regole",
     "base": 100, "termini": [("KI", 8, 1)], "segue": True,
     "descrizione": "Risorsa come Vita e Mana: si spende in combattimento e rigenera a fine turno.",
     "regen": [(0, TURNO, 0, [("VIT", 1, 30)], "kiCombat", "Regen KI in combattimento", "a turno"),
               (1, 60, 0, [("VIT", 1, 15)], "kiFuori", "Regen KI fuori combattimento", "al minuto"),
               (2, 60, 0, [("VIT", 1, 5)], "kiMeditazione", "Regen KI in meditazione", "al minuto")]},
]

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("resources", sa.JSON))
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                      sa.Column("di_sistema", sa.Boolean))
pg_statistica = sa.Table("pg_statistica", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                         sa.Column("statistica_id", sa.Integer))
contesto = sa.Table("contesto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
formula = sa.Table("formula", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base", sa.Float),
                   sa.Column("fonte", sa.String))
formula_termine = sa.Table(
    "formula_termine", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("formula_id", sa.Integer),
    sa.Column("statistica_id", sa.Integer), sa.Column("risorsa_max_id", sa.Integer),
    sa.Column("moltiplicatore", sa.Float), sa.Column("divisore", sa.Float))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                   sa.Column("di_sistema", sa.Boolean), sa.Column("colore", sa.String), sa.Column("formula_max_id", sa.Integer))
risorsa_rigenerazione = sa.Table(
    "risorsa_rigenerazione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("risorsa_id", sa.Integer),
    sa.Column("contesto_id", sa.Integer), sa.Column("formula_id", sa.Integer), sa.Column("ogni_secondi", sa.Integer),
    sa.Column("chiave", sa.String), sa.Column("etichetta", sa.String), sa.Column("unita", sa.String))
pg_risorsa = sa.Table("pg_risorsa", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("risorsa_id", sa.Integer), sa.Column("attuale", sa.Float))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def num(v):
    """Numero finito oppure None."""
    if isinstance(v, bool) or v is None:
        return None
    try:
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if math.isfinite(n) else None


def _voce(conn, tipo: str, nome: str, ora: str, descrizione=None) -> int:
    """Id della voce di quel tipo con quel nome (anche come alias); se manca la crea, già «definita»."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == "", voce.c.nome_norm == n))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == tipo, voce.c.sottotipo == "", voce_alias.c.testo_norm == n))
    if vid is None:
        vid = conn.execute(sa.insert(voce).values(
            tipo=tipo, sottotipo="", nome=nome, nome_norm=n, descrizione=descrizione, stato="definita",
            created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    return vid


def _alias(conn, vid: int, testo: str) -> None:
    n = norm(testo)
    if conn.scalar(sa.select(voce.c.nome_norm).where(voce.c.id == vid)) == n:
        return
    if conn.scalar(sa.select(voce_alias.c.id).where(voce_alias.c.voce_id == vid, voce_alias.c.testo_norm == n)) is None:
        conn.execute(sa.insert(voce_alias).values(voce_id=vid, testo=testo, testo_norm=n))


def _flag(conn, vid: int, flag: str) -> None:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag)) is None:
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))


def _statistica(conn, codice: str, ora: str) -> int:
    """Id della statistica con quel codice. Le quattro di sistema ci sono dalla revisione 0005; una emergente che
    nessuna scheda ha ancora (il KI su un DB senza monaci) nasce qui, con il codice come nome."""
    sid = conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.codice == codice))
    if sid is None:
        sid = _voce(conn, "statistica", codice, ora)
        if conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.voce_id == sid)) is not None:
            raise RuntimeError(f"Il nome «{codice}» è già di una statistica con un altro codice.")
        conn.execute(sa.insert(statistica).values(voce_id=sid, codice=codice, di_sistema=False))
    return sid


def _formula(conn, base, termini, fonte: str, ora: str, proprio_id=None) -> int:
    fid = conn.execute(sa.insert(formula).values(base=base, fonte=fonte)).inserted_primary_key[0]
    for ref, molt, div in termini:
        if ref.endswith(" max"):
            rid = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == ref[:-4]))
            rid = proprio_id if rid is None else rid
            if rid is None:
                raise RuntimeError(f"Formula: la risorsa {ref[:-4]} non esiste ancora.")
            conn.execute(sa.insert(formula_termine).values(formula_id=fid, statistica_id=None, risorsa_max_id=rid,
                                                           moltiplicatore=molt, divisore=div))
        else:
            conn.execute(sa.insert(formula_termine).values(formula_id=fid, statistica_id=_statistica(conn, ref, ora),
                                                           risorsa_max_id=None, moltiplicatore=molt, divisore=div))
    return fid


def trasforma(conn) -> dict:
    """Scrive contesti, risorse e formule di partenza e riempie `pg_risorsa` da `characters.resources`.
    Idempotente: rieseguirla non aggiunge né cambia nulla. Ritorna {contesti, risorse, righe} creati."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"contesti": 0, "risorse": 0, "righe": 0}
    ctx = []
    for nome, flag, alias in CONTESTI:
        vid = _voce(conn, "contesto", nome, ora)
        if conn.scalar(sa.select(contesto.c.voce_id).where(contesto.c.voce_id == vid)) is None:
            conn.execute(sa.insert(contesto).values(voce_id=vid))
            fatte["contesti"] += 1
            if flag:
                _flag(conn, vid, flag)
            if alias:
                _alias(conn, vid, alias)
        ctx.append(vid)
    ids: dict[str, int] = {}
    for r in RISORSE:
        rid = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == r["codice"]))
        if rid is None:
            rid = _voce(conn, "risorsa", r["nome"], ora, r["descrizione"])
            if conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.voce_id == rid)) is not None:
                raise RuntimeError(f"Il nome «{r['nome']}» è già di una risorsa con un altro codice.")
            fid = _formula(conn, r["base"], r["termini"], r["fonte"], ora)
            conn.execute(sa.insert(risorsa).values(voce_id=rid, codice=r["codice"], di_sistema=r["di_sistema"],
                                                   colore=r["colore"], formula_max_id=fid))
            if r["segue"]:
                _flag(conn, rid, "segue_statistica")
            for i, ogni, base, termini, chiave, etichetta, unita in r["regen"]:
                conn.execute(sa.insert(risorsa_rigenerazione).values(
                    risorsa_id=rid, contesto_id=ctx[i], formula_id=_formula(conn, base, termini, "Regole", ora, rid),
                    ogni_secondi=ogni, chiave=chiave, etichetta=etichetta, unita=unita))
            fatte["risorse"] += 1
        ids[r["codice"]] = rid
    # Chi possiede cosa: le risorse di sistema tutti; quelle che seguono una statistica chi ha quella statistica
    segue: dict[str, set[int]] = {}
    for r in RISORSE:
        if r["segue"]:
            stat = [conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.codice == ref,
                                                                      statistica.c.di_sistema.is_(False)))
                    for ref, _, _ in r["termini"] if not ref.endswith(" max")]
            segue[r["codice"]] = set(conn.scalars(sa.select(pg_statistica.c.pg_id).where(
                pg_statistica.c.pg_id.is_not(None), pg_statistica.c.statistica_id.in_([s for s in stat if s is not None]))))
    for pg_id, res in conn.execute(sa.select(characters.c.id, characters.c.resources).order_by(characters.c.id)).all():
        res = res if isinstance(res, dict) else {}
        for r in RISORSE:
            if not (r["di_sistema"] or pg_id in segue.get(r["codice"], ())):
                continue
            rid = ids[r["codice"]]
            if conn.scalar(sa.select(pg_risorsa.c.id).where(pg_risorsa.c.pg_id == pg_id, pg_risorsa.c.risorsa_id == rid)) is None:
                conn.execute(sa.insert(pg_risorsa).values(pg_id=pg_id, npc_id=None, risorsa_id=rid,
                                                          attuale=num(res.get(r["codice"].lower()))))
                fatte["righe"] += 1
    return fatte


def ripristina(conn) -> None:
    """Contrario di `trasforma`, per tornare alla revisione 0005: riscrive `characters.resources` dalle righe.
    Una risorsa mai toccata (attuale vuoto) resta fuori dal JSON: il programma di prima la legge come «al massimo»."""
    def n(v):
        v = round(float(v), 10)
        return int(v) if float(v).is_integer() else v
    q = (sa.select(pg_risorsa.c.pg_id, risorsa.c.codice, pg_risorsa.c.attuale)
         .join(risorsa, risorsa.c.voce_id == pg_risorsa.c.risorsa_id)
         .where(pg_risorsa.c.pg_id.is_not(None)).order_by(pg_risorsa.c.pg_id, pg_risorsa.c.risorsa_id))
    per_pg: dict[int, dict] = {}
    for pg_id, codice, attuale in conn.execute(q).all():
        per_pg.setdefault(pg_id, {})
        if attuale is not None:
            per_pg[pg_id][codice.lower()] = n(attuale)
    for pg_id, res in per_pg.items():
        conn.execute(sa.update(characters).where(characters.c.id == pg_id).values(resources=res))


def upgrade() -> None:
    op.create_table('formula',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('base', sa.Float(), server_default='0', nullable=False),
    sa.Column('fonte', sa.String(length=80), server_default='Regole', nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_formula'))
    )
    op.create_table('contesto',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_contesto_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_contesto'))
    )
    op.create_table('risorsa',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=10), nullable=False),
    sa.Column('di_sistema', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('colore', sa.String(length=20), server_default='', nullable=False),
    sa.Column('formula_max_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['formula_max_id'], ['formula.id'], name=op.f('fk_risorsa_formula_max_id_formula')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_risorsa_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_risorsa')),
    sa.UniqueConstraint('codice', name=op.f('uq_risorsa_codice'))
    )
    op.create_table('formula_termine',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('formula_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('risorsa_max_id', sa.Integer(), nullable=True),
    sa.Column('moltiplicatore', sa.Float(), server_default='1', nullable=False),
    sa.Column('divisore', sa.Float(), server_default='1', nullable=False),
    sa.CheckConstraint('(statistica_id IS NULL) <> (risorsa_max_id IS NULL)', name=op.f('ck_formula_termine_riferimento')),
    sa.CheckConstraint('divisore <> 0', name=op.f('ck_formula_termine_divisore')),
    sa.ForeignKeyConstraint(['formula_id'], ['formula.id'], name=op.f('fk_formula_termine_formula_id_formula'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['risorsa_max_id'], ['risorsa.voce_id'], name=op.f('fk_formula_termine_risorsa_max_id_risorsa')),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_formula_termine_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_formula_termine'))
    )
    with op.batch_alter_table('formula_termine', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_formula_termine_formula_id'), ['formula_id'], unique=False)

    op.create_table('pg_risorsa',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('risorsa_id', sa.Integer(), nullable=False),
    sa.Column('attuale', sa.Float(), nullable=True),
    sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_pg_risorsa_portatore')),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_pg_risorsa_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_risorsa_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_pg_risorsa_risorsa_id_risorsa')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_risorsa')),
    sa.UniqueConstraint('npc_id', 'risorsa_id', name=op.f('uq_pg_risorsa_npc_id_risorsa_id')),
    sa.UniqueConstraint('pg_id', 'risorsa_id', name=op.f('uq_pg_risorsa_pg_id_risorsa_id'))
    )
    with op.batch_alter_table('pg_risorsa', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_risorsa_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_risorsa_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_risorsa_risorsa_id'), ['risorsa_id'], unique=False)

    op.create_table('risorsa_rigenerazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('risorsa_id', sa.Integer(), nullable=False),
    sa.Column('contesto_id', sa.Integer(), nullable=False),
    sa.Column('formula_id', sa.Integer(), nullable=False),
    sa.Column('ogni_secondi', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=True),
    sa.Column('etichetta', sa.String(length=120), nullable=True),
    sa.Column('unita', sa.String(length=40), server_default='', nullable=False),
    sa.CheckConstraint('ogni_secondi > 0', name=op.f('ck_risorsa_rigenerazione_ogni_secondi')),
    sa.ForeignKeyConstraint(['contesto_id'], ['contesto.voce_id'], name=op.f('fk_risorsa_rigenerazione_contesto_id_contesto')),
    sa.ForeignKeyConstraint(['formula_id'], ['formula.id'], name=op.f('fk_risorsa_rigenerazione_formula_id_formula')),
    sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_risorsa_rigenerazione_risorsa_id_risorsa')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_risorsa_rigenerazione')),
    sa.UniqueConstraint('chiave', name=op.f('uq_risorsa_rigenerazione_chiave')),
    sa.UniqueConstraint('risorsa_id', 'contesto_id', name=op.f('uq_risorsa_rigenerazione_risorsa_id_contesto_id'))
    )
    with op.batch_alter_table('risorsa_rigenerazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_risorsa_rigenerazione_contesto_id'), ['contesto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_risorsa_rigenerazione_risorsa_id'), ['risorsa_id'], unique=False)

    trasforma(op.get_bind())


def downgrade() -> None:
    ripristina(op.get_bind())
    with op.batch_alter_table('risorsa_rigenerazione', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_risorsa_rigenerazione_risorsa_id'))
        batch_op.drop_index(batch_op.f('ix_risorsa_rigenerazione_contesto_id'))

    op.drop_table('risorsa_rigenerazione')
    with op.batch_alter_table('pg_risorsa', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_risorsa_risorsa_id'))
        batch_op.drop_index(batch_op.f('ix_pg_risorsa_pg_id'))
        batch_op.drop_index(batch_op.f('ix_pg_risorsa_npc_id'))

    op.drop_table('pg_risorsa')
    with op.batch_alter_table('formula_termine', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_formula_termine_formula_id'))

    op.drop_table('formula_termine')
    op.drop_table('risorsa')
    op.drop_table('contesto')
    op.drop_table('formula')
    # Le voci del catalogo create da questa revisione (contesti, risorse, la statistica KI) restano: non si
    # cancellano mai (scelta tecnica 2). Rieseguendo la revisione vengono riusate.
