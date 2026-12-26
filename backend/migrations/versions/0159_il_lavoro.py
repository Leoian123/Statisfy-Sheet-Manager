"""Il lavoro dell'artigiano: pezzi, progetti, lavori e i loro tiri (D643–D671; docs/migrazione/SPEC_CRAFTING_DATI.md).

Revisione 0159 (precedente: 0158). Solo aggiunte:
- **Espandi** `voce`: il CHECK `tipo` conta anche `pezzo` e `progetto`.
- **Dieci tabelle dei pezzi, dei progetti e dei lavori**, più `abilita_compatibilita`. Nascono vuote.
- **`movimento`**: la causa `lavoro`, il lavoro a cui la riga appartiene e quanto è costata una copia (D656).
- **`opera`**: da quale progetto e da quale lavoro è uscita.
- **Ciò che il lavoro usa del catalogo**: il contesto «Lavoro» (che rigenera come «Veglia»), lo status «Stanchezza», le
  derivate «Malus di stanchezza» e «Rischio di difetto». In un DB nuovo vengono dal file del seme; **un DB che ha già un
  catalogo le riceve qui**. Se il Master ha già una voce con quel nome, resta la sua e riceve solo il flag.

Idempotente: ciò che c'è già non si tocca. All'indietro tabelle, colonne e derivate si tolgono; il contesto e lo status
restano nel catalogo, senza il flag; i movimenti di un lavoro diventano rettifiche: le copie tornano lo stesso (D609).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0159'
down_revision = '0158'
branch_labels = None
depends_on = None

NUOVI = ('pezzo', 'progetto')
TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto', 'regno',
              'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano',
              'tipo_organizzazione', 'scala_reputazione', 'etichetta', 'calendario', 'preset', 'spunto',
              'tipo_legame', 'dotazione', 'rarita', 'slot', 'ambiente', 'categoria_bottino', 'modo_acquisizione',
              'rapporto_razze', 'voce_guadagno', 'qualita')
CAUSE_PRIMA = ('master', 'giocatore', 'offerta', 'ricompensa', 'missione', 'concessione', 'uso', 'richiesta', 'forgia',
               'scambio', 'rettifica')
CK = "ck_voce_tipo"
CK_CAUSA = "ck_movimento_causa"
CK_COSTO = "ck_movimento_costo"
# le tabelle nuove, da togliere all'indietro prima quelle che indicano le altre
TABELLE = ('passaggio', 'lavoro_pezzo', 'lavoro', 'materiale_richiesto', 'progetto_requisito', 'progetto_pezzo', 'progetto',
           'pezzo_effetto', 'pezzo_ausiliaria', 'pezzo', 'abilita_compatibilita')
# chiave, nome, ordine, valore di partenza, coda, nota
DERIVATE = (
    ("malus_stanchezza", "Malus di stanchezza", 21, 10, "",
     "Quanto toglie al tiro di un lavoro ogni punto di fatica oltre la giornata (D646)."),
    ("rischio_difetto", "Rischio di difetto", 22, 100, "%",
     "La possibilità di un difetto per un pezzo sceso sotto zero mentre si lavora (D647)."))
STANCHEZZA = "La fatica di una giornata di lavoro. Oltre ciò che si regge, ogni passaggio ha un malus. Un riposo la toglie."
LAVORO = "Al banco, a un'opera. Di partenza rigenera come «Veglia»: le regole le cambia il Master."

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.DateTime),
                sa.Column("updated_at", sa.DateTime))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String),
                     sa.Column("valore", sa.JSON(none_as_null=True)))
contesto = sa.Table("contesto", md, sa.Column("voce_id", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("dispellabile", sa.Boolean))
formula = sa.Table("formula", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base", sa.Float),
                   sa.Column("fonte", sa.String))
termine = sa.Table("formula_termine", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("formula_id", sa.Integer),
                   sa.Column("statistica_id", sa.Integer), sa.Column("risorsa_max_id", sa.Integer),
                   sa.Column("moltiplicatore", sa.Float), sa.Column("divisore", sa.Float))
rigenera = sa.Table("risorsa_rigenerazione", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("risorsa_id", sa.Integer), sa.Column("contesto_id", sa.Integer),
                    sa.Column("formula_id", sa.Integer), sa.Column("ogni_secondi", sa.Integer),
                    sa.Column("etichetta", sa.String), sa.Column("unita", sa.String))
derivata = sa.Table("derivata", md, sa.Column("chiave", sa.String), sa.Column("nome", sa.String),
                    sa.Column("formato", sa.String), sa.Column("fonte", sa.String), sa.Column("ordine", sa.Integer),
                    sa.Column("prima_delle_rigenerazioni", sa.Boolean), sa.Column("parametri", sa.JSON),
                    sa.Column("formula", sa.JSON), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))
movimento = sa.Table("movimento", md, sa.Column("causa", sa.String))
# le righe che una voce può avere, per toglierla all'indietro
DELLA_VOCE = tuple(sa.Table(t, md, sa.Column("voce_id", sa.Integer)) for t in ("voce_alias", "voce_etichetta"))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0148."""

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


def _controllo(conn, tabella: str, nome: str) -> str:
    return next((ck.get("sqltext") or "" for ck in sa.inspect(conn).get_check_constraints(tabella)
                 if ck.get("name") == nome), "")


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _elenco(b, nome: str, colonna: str, valori) -> None:
    b.drop_constraint(b.f(nome), type_="check")
    b.create_check_constraint(b.f(nome), f"{colonna} IN ({', '.join(repr(v) for v in valori)})")


def _voce(conn, tipo: str, nome: str, descrizione: str, flags) -> tuple[int, bool]:
    """L'id della voce con quel nome (o già con quel flag), e se è nata qui."""
    vid = conn.scalar(sa.select(voce.c.id).join(voce_flag, voce_flag.c.voce_id == voce.c.id)
                      .where(voce.c.tipo == tipo, voce_flag.c.flag == flags[0]))
    if vid is not None:
        return vid, False
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.nome_norm == nome.lower()))
    nata = vid is None
    if nata:
        ora = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        vid = conn.execute(sa.insert(voce).values(
            tipo=tipo, sottotipo="", nome=nome, nome_norm=nome.lower(), descrizione=descrizione, stato="definita",
            created_at=ora, updated_at=ora)).inserted_primary_key[0]
    ha = set(conn.scalars(sa.select(voce_flag.c.flag).where(voce_flag.c.voce_id == vid)))
    for f in (flags if nata else flags[:1]):
        if f not in ha:
            conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=f, valore=None))
    return vid, nata


def _rigenera_come(conn, nuovo: int, da: int) -> None:
    for r in conn.execute(sa.select(rigenera).where(rigenera.c.contesto_id == da)).mappings().all():
        f = conn.execute(sa.select(formula).where(formula.c.id == r["formula_id"])).mappings().one()
        fid = conn.execute(sa.insert(formula).values(base=f["base"], fonte=f["fonte"])).inserted_primary_key[0]
        for t in conn.execute(sa.select(termine).where(termine.c.formula_id == r["formula_id"])).mappings().all():
            conn.execute(sa.insert(termine).values(**{**{k: t[k] for k in t if k != "id"}, "formula_id": fid}))
        conn.execute(sa.insert(rigenera).values(risorsa_id=r["risorsa_id"], contesto_id=nuovo, formula_id=fid,
                                                ogni_secondi=r["ogni_secondi"], etichetta=r["etichetta"], unita=r["unita"]))


def _semina(conn) -> None:
    """Il contesto, lo status e le due derivate, solo in un DB che ha già un catalogo: uno nuovo li riceve dal seme."""
    if conn.scalar(sa.select(voce.c.id).limit(1)) is None:
        return
    cid, nato = _voce(conn, "contesto", "Lavoro", LAVORO, ("lavoro",))
    if nato:
        conn.execute(sa.insert(contesto).values(voce_id=cid))
        veglia = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "contesto", voce.c.nome_norm == "veglia"))
        if veglia is not None:
            _rigenera_come(conn, cid, veglia)
    sid, nato = _voce(conn, "status", "Stanchezza", STANCHEZZA, ("stanchezza", "rimosso_dal_riposo"))
    if nato:
        conn.execute(sa.insert(status).values(voce_id=sid, polarita="cattivo", durata_suggerita_s=86400, dispellabile=False))
    scritte = set(conn.scalars(sa.select(derivata.c.chiave)))
    for chiave, nome, ordine, base, coda, nota in DERIVATE:
        if scritte and chiave not in scritte:
            conn.execute(sa.insert(derivata).values(
                chiave=chiave, nome=nome, formato="int", fonte="Regole (D646, D647)", ordine=ordine,
                prima_delle_rigenerazioni=False, parametri={"base": base}, formula={"parametro": "base"},
                coda_formula=coda, coda_spiegazione=coda, nota=nota))


def _tabelle(conn) -> None:
    if not sa.inspect(conn).has_table("abilita_compatibilita"):
        op.create_table('abilita_compatibilita',
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('altra_id', sa.Integer(), nullable=False),
            sa.Column('legame', sa.String(length=12), nullable=False),
            sa.CheckConstraint("legame IN ('gemelle', 'compatibili', 'diverse')",
                    name=op.f('ck_abilita_compatibilita_legame')),
            sa.CheckConstraint('abilita_id <> altra_id', name=op.f('ck_abilita_compatibilita_due_abilita')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'],
                    name=op.f('fk_abilita_compatibilita_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['altra_id'], ['abilita.voce_id'],
                    name=op.f('fk_abilita_compatibilita_altra_id_abilita')),
            sa.PrimaryKeyConstraint('abilita_id', 'altra_id', name=op.f('pk_abilita_compatibilita')),
        )
        with op.batch_alter_table('abilita_compatibilita', schema=None) as b:
            b.create_index(b.f('ix_abilita_compatibilita_altra_id'), ['altra_id'], unique=False)
    if not sa.inspect(conn).has_table("pezzo"):
        op.create_table('pezzo',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('statistica_id', sa.Integer(), nullable=False),
            sa.Column('difficolta', sa.Float(), nullable=True),
            sa.Column('difetto_id', sa.Integer(), nullable=True),
            sa.Column('deriva_da_id', sa.Integer(), nullable=True),
            sa.CheckConstraint('deriva_da_id IS NULL OR deriva_da_id <> voce_id', name=op.f('ck_pezzo_deriva')),
            sa.CheckConstraint('difficolta IS NULL OR difficolta >= 0', name=op.f('ck_pezzo_difficolta')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_pezzo_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['deriva_da_id'], ['pezzo.voce_id'], name=op.f('fk_pezzo_deriva_da_id_pezzo')),
            sa.ForeignKeyConstraint(['difetto_id'], ['abilita.voce_id'], name=op.f('fk_pezzo_difetto_id_abilita')),
            sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'],
                    name=op.f('fk_pezzo_statistica_id_statistica')),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_pezzo_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_pezzo')),
        )
        with op.batch_alter_table('pezzo', schema=None) as b:
            b.create_index(b.f('ix_pezzo_abilita_id'), ['abilita_id'], unique=False)
            b.create_index(b.f('ix_pezzo_deriva_da_id'), ['deriva_da_id'], unique=False)
            b.create_index(b.f('ix_pezzo_difetto_id'), ['difetto_id'], unique=False)
            b.create_index(b.f('ix_pezzo_statistica_id'), ['statistica_id'], unique=False)
    if not sa.inspect(conn).has_table("pezzo_ausiliaria"):
        op.create_table('pezzo_ausiliaria',
            sa.Column('pezzo_id', sa.Integer(), nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
            sa.CheckConstraint('ordine >= 0', name=op.f('ck_pezzo_ausiliaria_ordine')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'],
                    name=op.f('fk_pezzo_ausiliaria_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'],
                    name=op.f('fk_pezzo_ausiliaria_pezzo_id_pezzo'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('pezzo_id', 'abilita_id', name=op.f('pk_pezzo_ausiliaria')),
        )
        with op.batch_alter_table('pezzo_ausiliaria', schema=None) as b:
            b.create_index(b.f('ix_pezzo_ausiliaria_abilita_id'), ['abilita_id'], unique=False)
    if not sa.inspect(conn).has_table("pezzo_effetto"):
        op.create_table('pezzo_effetto',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pezzo_id', sa.Integer(), nullable=False),
            sa.Column('cosa', sa.String(length=12), nullable=False),
            sa.Column('statistica_id', sa.Integer(), nullable=True),
            sa.Column('abilita_id', sa.Integer(), nullable=True),
            sa.Column('valore', sa.Float(), nullable=True),
            sa.CheckConstraint("(cosa = 'abilita') = (abilita_id IS NOT NULL)",
                    name=op.f('ck_pezzo_effetto_abilita')),
            sa.CheckConstraint("(cosa IN ('statistica', 'requisito')) = (statistica_id IS NOT NULL)",
                    name=op.f('ck_pezzo_effetto_statistica')),
            sa.CheckConstraint("cosa <> 'requisito' OR valore IS NOT NULL", name=op.f('ck_pezzo_effetto_requisito')),
            sa.CheckConstraint("cosa IN ('danno', 'durabilita', 'statistica', 'abilita', 'requisito')",
                    name=op.f('ck_pezzo_effetto_cosa')),
            sa.CheckConstraint('valore IS NULL OR valore > 0', name=op.f('ck_pezzo_effetto_valore')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'],
                    name=op.f('fk_pezzo_effetto_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'],
                    name=op.f('fk_pezzo_effetto_pezzo_id_pezzo'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'],
                    name=op.f('fk_pezzo_effetto_statistica_id_statistica')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_pezzo_effetto')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('pezzo_effetto', schema=None) as b:
            b.create_index(b.f('ix_pezzo_effetto_abilita_id'), ['abilita_id'], unique=False)
            b.create_index(b.f('ix_pezzo_effetto_pezzo_id'), ['pezzo_id'], unique=False)
            b.create_index(b.f('ix_pezzo_effetto_statistica_id'), ['statistica_id'], unique=False)
    if not sa.inspect(conn).has_table("progetto"):
        op.create_table('progetto',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.Column('oggetto_id', sa.Integer(), nullable=True),
            sa.Column('rarita_id', sa.Integer(), nullable=False),
            sa.Column('livello_richiesto', sa.Integer(), nullable=True),
            sa.Column('quanti', sa.Integer(), server_default='1', nullable=False),
            sa.Column('deriva_da_id', sa.Integer(), nullable=True),
            sa.CheckConstraint('deriva_da_id IS NULL OR deriva_da_id <> voce_id', name=op.f('ck_progetto_deriva')),
            sa.CheckConstraint('livello_richiesto IS NULL OR livello_richiesto >= 1',
                    name=op.f('ck_progetto_livello_richiesto')),
            sa.CheckConstraint('quanti >= 1', name=op.f('ck_progetto_quanti')),
            sa.ForeignKeyConstraint(['deriva_da_id'], ['progetto.voce_id'],
                    name=op.f('fk_progetto_deriva_da_id_progetto')),
            sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_progetto_oggetto_id_oggetto')),
            sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_progetto_rarita_id_rarita')),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_progetto_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_progetto')),
        )
        with op.batch_alter_table('progetto', schema=None) as b:
            b.create_index(b.f('ix_progetto_deriva_da_id'), ['deriva_da_id'], unique=False)
            b.create_index(b.f('ix_progetto_oggetto_id'), ['oggetto_id'], unique=False)
            b.create_index(b.f('ix_progetto_rarita_id'), ['rarita_id'], unique=False)
    if not sa.inspect(conn).has_table("lavoro"):
        op.create_table('lavoro',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('portatore_id', sa.Integer(), nullable=False),
            sa.Column('progetto_id', sa.Integer(), nullable=False),
            sa.Column('istanza_id', sa.Integer(), nullable=True),
            sa.Column('rielabora', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('stato', sa.String(length=14), server_default='in_corso', nullable=False),
            sa.Column('inizio_ora', sa.Integer(), nullable=True),
            sa.Column('fine_ora', sa.Integer(), nullable=True),
            sa.Column('pagato', sa.Float(), server_default='0', nullable=False),
            sa.Column('creato_da', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.CheckConstraint("stato IN ('in_corso', 'da_confermare', 'concluso', 'perso', 'annullato')",
                    name=op.f('ck_lavoro_stato')),
            sa.CheckConstraint('pagato >= 0', name=op.f('ck_lavoro_pagato')),
            sa.ForeignKeyConstraint(['creato_da'], ['users.id'],
                    name=op.f('fk_lavoro_creato_da_users'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['istanza_id'], ['oggetto_istanza.id'],
                    name=op.f('fk_lavoro_istanza_id_oggetto_istanza'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'],
                    name=op.f('fk_lavoro_portatore_id_portatore'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['progetto_id'], ['progetto.voce_id'],
                    name=op.f('fk_lavoro_progetto_id_progetto')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_lavoro')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('lavoro', schema=None) as b:
            b.create_index(b.f('ix_lavoro_istanza_id'), ['istanza_id'], unique=False)
            b.create_index(b.f('ix_lavoro_portatore_id'), ['portatore_id'], unique=False)
            b.create_index(b.f('ix_lavoro_progetto_id'), ['progetto_id'], unique=False)
    if not sa.inspect(conn).has_table("materiale_richiesto"):
        op.create_table('materiale_richiesto',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pezzo_id', sa.Integer(), nullable=True),
            sa.Column('progetto_id', sa.Integer(), nullable=True),
            sa.Column('oggetto_id', sa.Integer(), nullable=False),
            sa.Column('quantita', sa.Integer(), server_default='1', nullable=False),
            sa.CheckConstraint('(pezzo_id IS NULL) <> (progetto_id IS NULL)',
                    name=op.f('ck_materiale_richiesto_di_chi')),
            sa.CheckConstraint('quantita >= 1', name=op.f('ck_materiale_richiesto_quantita')),
            sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'],
                    name=op.f('fk_materiale_richiesto_oggetto_id_oggetto')),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'],
                    name=op.f('fk_materiale_richiesto_pezzo_id_pezzo'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['progetto_id'], ['progetto.voce_id'],
                    name=op.f('fk_materiale_richiesto_progetto_id_progetto'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_materiale_richiesto')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('materiale_richiesto', schema=None) as b:
            b.create_index(b.f('ix_materiale_richiesto_oggetto_id'), ['oggetto_id'], unique=False)
            b.create_index(b.f('ix_materiale_richiesto_pezzo_id'), ['pezzo_id'], unique=False)
            b.create_index(b.f('ix_materiale_richiesto_progetto_id'), ['progetto_id'], unique=False)
    if not sa.inspect(conn).has_table("progetto_pezzo"):
        op.create_table('progetto_pezzo',
            sa.Column('progetto_id', sa.Integer(), nullable=False),
            sa.Column('pezzo_id', sa.Integer(), nullable=False),
            sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
            sa.CheckConstraint('ordine >= 0', name=op.f('ck_progetto_pezzo_ordine')),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'], name=op.f('fk_progetto_pezzo_pezzo_id_pezzo')),
            sa.ForeignKeyConstraint(['progetto_id'], ['progetto.voce_id'],
                    name=op.f('fk_progetto_pezzo_progetto_id_progetto'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('progetto_id', 'pezzo_id', name=op.f('pk_progetto_pezzo')),
        )
        with op.batch_alter_table('progetto_pezzo', schema=None) as b:
            b.create_index(b.f('ix_progetto_pezzo_pezzo_id'), ['pezzo_id'], unique=False)
    if not sa.inspect(conn).has_table("progetto_requisito"):
        op.create_table('progetto_requisito',
            sa.Column('progetto_id', sa.Integer(), nullable=False),
            sa.Column('statistica_id', sa.Integer(), nullable=False),
            sa.Column('valore', sa.Float(), nullable=False),
            sa.CheckConstraint('valore > 0', name=op.f('ck_progetto_requisito_valore')),
            sa.ForeignKeyConstraint(['progetto_id'], ['progetto.voce_id'],
                    name=op.f('fk_progetto_requisito_progetto_id_progetto'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'],
                    name=op.f('fk_progetto_requisito_statistica_id_statistica')),
            sa.PrimaryKeyConstraint('progetto_id', 'statistica_id', name=op.f('pk_progetto_requisito')),
        )
        with op.batch_alter_table('progetto_requisito', schema=None) as b:
            b.create_index(b.f('ix_progetto_requisito_statistica_id'), ['statistica_id'], unique=False)
    if not sa.inspect(conn).has_table("lavoro_pezzo"):
        op.create_table('lavoro_pezzo',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('lavoro_id', sa.Integer(), nullable=False),
            sa.Column('pezzo_id', sa.Integer(), nullable=False),
            sa.Column('portatore_id', sa.Integer(), nullable=True),
            sa.Column('tentativo', sa.Integer(), server_default='1', nullable=False),
            sa.Column('punti', sa.Integer(), server_default='0', nullable=False),
            sa.Column('sotto_zero', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('stop', sa.Integer(), nullable=True),
            sa.Column('stato', sa.String(length=10), server_default='in_corso', nullable=False),
            sa.Column('rischio_difetto', sa.Float(), nullable=True),
            sa.Column('tiro_difetto', sa.Float(), nullable=True),
            sa.CheckConstraint("stato IN ('in_corso', 'perso')", name=op.f('ck_lavoro_pezzo_stato')),
            sa.CheckConstraint('tentativo >= 1', name=op.f('ck_lavoro_pezzo_tentativo')),
            sa.ForeignKeyConstraint(['lavoro_id'], ['lavoro.id'],
                    name=op.f('fk_lavoro_pezzo_lavoro_id_lavoro'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'], name=op.f('fk_lavoro_pezzo_pezzo_id_pezzo')),
            sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'],
                    name=op.f('fk_lavoro_pezzo_portatore_id_portatore'), ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_lavoro_pezzo')),
            sa.UniqueConstraint('lavoro_id', 'pezzo_id', 'tentativo',
                    name=op.f('uq_lavoro_pezzo_lavoro_id_pezzo_id_tentativo')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('lavoro_pezzo', schema=None) as b:
            b.create_index(b.f('ix_lavoro_pezzo_lavoro_id'), ['lavoro_id'], unique=False)
            b.create_index(b.f('ix_lavoro_pezzo_pezzo_id'), ['pezzo_id'], unique=False)
            b.create_index(b.f('ix_lavoro_pezzo_portatore_id'), ['portatore_id'], unique=False)
    if not sa.inspect(conn).has_table("passaggio"):
        op.create_table('passaggio',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('lavoro_pezzo_id', sa.Integer(), nullable=False),
            sa.Column('maestria', sa.Float(), nullable=False),
            sa.Column('dado', sa.Float(), nullable=False),
            sa.Column('malus', sa.Float(), server_default='0', nullable=False),
            sa.Column('risultato', sa.Float(), nullable=False),
            sa.Column('difficolta', sa.Float(), nullable=False),
            sa.Column('punti', sa.Integer(), nullable=False),
            sa.Column('critico', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('secondi', sa.Integer(), nullable=False),
            sa.Column('ora_gioco', sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(['lavoro_pezzo_id'], ['lavoro_pezzo.id'],
                    name=op.f('fk_passaggio_lavoro_pezzo_id_lavoro_pezzo'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_passaggio')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('passaggio', schema=None) as b:
            b.create_index(b.f('ix_passaggio_lavoro_pezzo_id'), ['lavoro_pezzo_id'], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    if repr(NUOVI[0]) not in _controllo(conn, "voce", CK):
        with _Ricostruita(conn, "voce") as b:
            _elenco(b, CK, "tipo", TIPI_PRIMA + NUOVI)
    _tabelle(conn)
    if "lavoro_id" not in _colonne(conn, "movimento"):
        with _Ricostruita(conn, "movimento") as b:
            _elenco(b, CK_CAUSA, "causa", CAUSE_PRIMA + ("lavoro",))
            b.add_column(sa.Column("lavoro_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("costo", sa.Float(), nullable=True))
            b.create_check_constraint(b.f(CK_COSTO), "costo IS NULL OR costo >= 0")
            b.create_foreign_key(b.f("fk_movimento_lavoro_id_lavoro"), "lavoro", ["lavoro_id"], ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_movimento_lavoro_id"), ["lavoro_id"], unique=False)
    if "lavoro_id" not in _colonne(conn, "opera"):
        with op.batch_alter_table("opera", schema=None) as b:
            b.add_column(sa.Column("progetto_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("lavoro_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_opera_progetto_id_progetto"), "progetto", ["progetto_id"], ["voce_id"])
            b.create_foreign_key(b.f("fk_opera_lavoro_id_lavoro"), "lavoro", ["lavoro_id"], ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_opera_progetto_id"), ["progetto_id"], unique=False)
            b.create_index(b.f("ix_opera_lavoro_id"), ["lavoro_id"], unique=False)
    _semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "lavoro_id" in _colonne(conn, "opera"):
        with op.batch_alter_table("opera", schema=None) as b:
            for c, verso in (("progetto_id", "progetto"), ("lavoro_id", "lavoro")):
                b.drop_constraint(b.f(f"fk_opera_{c}_{verso}"), type_="foreignkey")
                b.drop_index(b.f(f"ix_opera_{c}"))
                b.drop_column(c)
    if "lavoro_id" in _colonne(conn, "movimento"):
        conn.execute(sa.update(movimento).where(movimento.c.causa == "lavoro").values(causa="rettifica"))
        with _Ricostruita(conn, "movimento") as b:
            b.drop_constraint(b.f("fk_movimento_lavoro_id_lavoro"), type_="foreignkey")
            b.drop_index(b.f("ix_movimento_lavoro_id"))
            b.drop_constraint(b.f(CK_COSTO), type_="check")
            _elenco(b, CK_CAUSA, "causa", CAUSE_PRIMA)
            b.drop_column("costo")
            b.drop_column("lavoro_id")
    for t in TABELLE:
        if sa.inspect(conn).has_table(t):
            op.drop_table(t)
    conn.execute(sa.delete(derivata).where(derivata.c.chiave.in_([d[0] for d in DERIVATE])))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag.in_(("lavoro", "stanchezza"))))
    if repr(NUOVI[0]) in _controllo(conn, "voce", CK):
        ids = sa.select(voce.c.id).where(voce.c.tipo.in_(NUOVI))
        for t in (*DELLA_VOCE, voce_flag):
            conn.execute(sa.delete(t).where(t.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.tipo.in_(NUOVI)))
        with _Ricostruita(conn, "voce") as b:
            _elenco(b, CK, "tipo", TIPI_PRIMA)
