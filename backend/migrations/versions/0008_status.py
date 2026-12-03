"""Status: tabelle `status` e `status_combinazione` (passo 6a, docs/migrazione/SCHEMA.md §3.6; D4, D12).

Revisione 0008 (precedente: 0007). «Espandi» e «trasforma»: crea le due tabelle e scrive nel catalogo gli status di
partenza, cioè l'elenco che il programma teneva in status_catalog.py (STATUS), copiato com'era. Nessun dato dei
personaggi cambia: nei dati non c'è nessuno status salvato (gli status vivono nello stato degli scontri; gli scontri
chiusi sono istantanee e non si toccano).
- Ogni status è una voce (nome; la descrizione è il testo mostrato nell'editor delle meccaniche) con polarità, stack
  massimi, soglia e status in cui si trasforma, tipo di danno predefinito.
- I modificatori (`mod`) diventano flag della voce (`voce_flag`); «negativo» diventa il flag `valore_negativo`.
- Ciò che il motore riconosceva dal nome diventa un dato: Invisibile riceve il flag `invisibilita` (non si applica a
  chi è rivelato) e Forma la categoria `forma` (una trasformazione toglie la precedente).
- Nessuno status ha una durata suggerita: l'elenco di oggi non ne ha. `mech` resta vuoto.
- `status_combinazione` nasce vuota (D12): le regole le crea il Master.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None

STATUS = {
    # Danno nel tempo e cure nel tempo
    "Veleno": {"polarita": "cattivo", "stack_max": 10, "mod": {"tick_danno": True}, "tipo": "Veleno",
               "desc": "Danno a inizio turno per ogni stack."},
    "Bruciatura": {"polarita": "cattivo", "stack_max": 5, "mod": {"tick_danno": True}, "tipo": "Ignis",
                   "desc": "Danno da fuoco a inizio turno."},
    "Sanguinamento": {"polarita": "cattivo", "stack_max": 10, "mod": {"tick_danno": True}, "tipo": "fisico",
                      "desc": "Danno fisico a inizio turno."},
    "Rigenerazione": {"polarita": "buono", "stack_max": 5, "mod": {"tick_cura": True},
                      "desc": "Cura a inizio turno."},
    # Stack a soglia
    "Gelo": {"polarita": "cattivo", "stack_max": 3, "soglia": 3, "diventa": "Congelato", "desc": "A 3 stack: Congelato."},
    "Congelato": {"polarita": "cattivo", "mod": {"salta_turno": True}, "desc": "Salta il turno."},
    # Controllo
    "Stordito": {"polarita": "cattivo", "mod": {"salta_turno": True}, "desc": "Salta il turno."},
    "Sonno": {"polarita": "cattivo", "mod": {"salta_turno": True, "si_rompe_colpito": True},
              "desc": "Salta il turno; si sveglia se colpito."},
    "Immobilizzato": {"polarita": "cattivo", "mod": {"immobilizzato": True},
                      "desc": "Non si muove e non schiva, ma può agire."},
    "Silenzio": {"polarita": "cattivo", "mod": {"silenzio": True}, "desc": "Niente incantesimi né miracoli."},
    "Disarmato": {"polarita": "cattivo", "mod": {"disarmo": True}, "desc": "Niente attacchi con le armi."},
    "Provocato": {"polarita": "cattivo", "mod": {"provocazione": True}, "desc": "Deve colpire chi l'ha provocato."},
    "Charme": {"polarita": "cattivo", "mod": {"charme": True}, "desc": "Attacca i propri alleati."},
    "Confuso": {"polarita": "cattivo", "mod": {"confuso": True}, "desc": "Bersagli a caso."},
    "Invisibile": {"polarita": "buono", "mod": {"non_bersagliabile": True, "si_rompe_agisce": True},
                   "desc": "Non bersagliabile finché non agisce."},
    "Inafferrabile": {"polarita": "buono", "mod": {"non_bersagliabile": True}, "desc": "Non bersagliabile."},
    "Rivelato": {"polarita": "cattivo", "mod": {"rivelato": True}, "desc": "Non può diventare invisibile."},
    "Invulnerabile": {"polarita": "buono", "mod": {"invulnerabile": True}, "desc": "Nessun danno."},
    "Neutrale": {"polarita": "buono", "mod": {"non_ostile": True}, "desc": "Non attacca per primo."},
    # Modificatori del danno
    "Marchio": {"polarita": "cattivo", "mod": {"marchio": True}, "desc": "+valore% danni subiti."},
    "Vulnerabile": {"polarita": "cattivo", "mod": {"vulnerabilita": True}, "desc": "+valore% danni del tipo."},
    "Resistente": {"polarita": "buono", "mod": {"resistenza": True}, "desc": "−valore% danni del tipo."},
    "Ferita grave": {"polarita": "cattivo", "mod": {"anti_cura": True}, "desc": "Cure ricevute −valore%."},
    "Potenziato": {"polarita": "buono", "mod": {"danno_bonus": True}, "desc": "+valore% danni inflitti."},
    "Indebolito": {"polarita": "cattivo", "mod": {"danno_bonus": True}, "negativo": True,
                   "desc": "−valore% danni inflitti."},
    "Furto di vita": {"polarita": "buono", "mod": {"furto_vita": True}, "desc": "Cura del valore% del danno inflitto."},
    "Spine": {"polarita": "buono", "mod": {"riflesso": True}, "desc": "Restituisce il valore% del danno subito."},
    "Scudo": {"polarita": "buono", "mod": {"scudo": True}, "desc": "Assorbe danni."},
    "Salvavita": {"polarita": "buono", "mod": {"salvavita": True}, "desc": "Resta a 1 HP invece di morire."},
    "Legame": {"polarita": "buono", "mod": {"legame": True}, "desc": "Parte del danno passa a chi l'ha creato."},
    # Economia delle azioni
    "Azione extra": {"polarita": "buono", "mod": {"azioni_extra": True}, "desc": "+valore azioni principali."},
    "Reazione extra": {"polarita": "buono", "mod": {"reazioni_extra": True}, "desc": "+valore reazioni."},
    "Lancio doppio": {"polarita": "buono", "mod": {"lanci_doppi": True}, "desc": "Due incantesimi con un'azione."},
    # Generici
    "Modifica": {"polarita": "buono", "mod": {"stat_mod": True}, "desc": "Statistica modificata."},
    "Forma": {"polarita": "buono", "mod": {}, "desc": "Trasformazione o postura."},
}
AGGIUNTE = {"Invisibile": {"flags": ["invisibilita"]}, "Forma": {"categoria": "forma"}}

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table(
    "status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
    sa.Column("categoria", sa.String), sa.Column("polarita", sa.String), sa.Column("durata_suggerita_s", sa.Integer),
    sa.Column("stack_max", sa.Integer), sa.Column("soglia", sa.Integer), sa.Column("diventa_id", sa.Integer),
    sa.Column("mech", sa.JSON), sa.Column("dispellabile", sa.Boolean), sa.Column("tipo_danno", sa.String))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _voce(conn, nome: str, ora: str, descrizione=None) -> int:
    """Id della voce di tipo status con quel nome; se manca la crea, già «definita»."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "", voce.c.nome_norm == n))
    if vid is None:
        vid = conn.execute(sa.insert(voce).values(
            tipo="status", sottotipo="", nome=nome, nome_norm=n, descrizione=descrizione, stato="definita",
            created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    return vid


def _flag(conn, vid: int, flag: str) -> int:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag)) is None:
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))
        return 1
    return 0


def trasforma(conn) -> dict:
    """Scrive gli status di partenza con i loro flag. Idempotente: uno status che c'è già (una voce di tipo status
    con quel nome e la sua riga) non si tocca, e rieseguirla non aggiunge né cambia nulla.
    Ritorna {status, flag}: quante righe ha creato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"status": 0, "flag": 0}
    nati: dict[str, int] = {}
    for nome, d in STATUS.items():
        extra = AGGIUNTE.get(nome, {})
        vid = _voce(conn, nome, ora, d["desc"])
        if conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == vid)) is not None:
            continue
        conn.execute(sa.insert(status).values(
            voce_id=vid, parent_id=None, categoria=extra.get("categoria"), polarita=d["polarita"],
            durata_suggerita_s=None, stack_max=d.get("stack_max"), soglia=d.get("soglia"), diventa_id=None, mech=None,
            dispellabile=bool(d.get("dispellabile", True)), tipo_danno=d.get("tipo")))
        for flag in list(d.get("mod") or {}) + (["valore_negativo"] if d.get("negativo") else []) + list(extra.get("flags", ())):
            fatte["flag"] += _flag(conn, vid, flag)
        nati[nome] = vid
        fatte["status"] += 1
    for nome, vid in nati.items():  # la trasformazione a soglia, solo per gli status nati adesso
        diventa = STATUS[nome].get("diventa")
        if diventa:
            altro = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                           voce.c.nome_norm == norm(diventa)))
            if altro is not None and conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == altro)) is not None:
                conn.execute(sa.update(status).where(status.c.voce_id == vid).values(diventa_id=altro))
    return fatte


def upgrade() -> None:
    op.create_table('status',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('parent_id', sa.Integer(), nullable=True),
    sa.Column('categoria', sa.String(length=40), nullable=True),
    sa.Column('polarita', sa.String(length=8), server_default='cattivo', nullable=False),
    sa.Column('durata_suggerita_s', sa.Integer(), nullable=True),
    sa.Column('stack_max', sa.Integer(), nullable=True),
    sa.Column('soglia', sa.Integer(), nullable=True),
    sa.Column('diventa_id', sa.Integer(), nullable=True),
    sa.Column('mech', sa.JSON(), nullable=True),
    sa.Column('dispellabile', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('tipo_danno', sa.String(length=40), nullable=True),
    sa.CheckConstraint("polarita IN ('buono', 'cattivo')", name=op.f('ck_status_polarita')),
    sa.CheckConstraint('diventa_id IS NULL OR diventa_id <> voce_id', name=op.f('ck_status_diventa')),
    sa.CheckConstraint('diventa_id IS NULL OR soglia IS NOT NULL', name=op.f('ck_status_diventa_soglia')),
    sa.CheckConstraint('durata_suggerita_s IS NULL OR durata_suggerita_s >= 1', name=op.f('ck_status_durata')),
    sa.CheckConstraint('parent_id IS NULL OR parent_id <> voce_id', name=op.f('ck_status_genitore')),
    sa.CheckConstraint('soglia IS NULL OR soglia >= 1', name=op.f('ck_status_soglia')),
    sa.CheckConstraint('stack_max IS NULL OR stack_max >= 1', name=op.f('ck_status_stack_max')),
    sa.ForeignKeyConstraint(['diventa_id'], ['status.voce_id'], name=op.f('fk_status_diventa_id_status')),
    sa.ForeignKeyConstraint(['parent_id'], ['status.voce_id'], name=op.f('fk_status_parent_id_status')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_status_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_status'))
    )
    with op.batch_alter_table('status', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_parent_id'), ['parent_id'], unique=False)

    op.create_table('status_combinazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status_a_id', sa.Integer(), nullable=False),
    sa.Column('status_b_id', sa.Integer(), nullable=False),
    sa.Column('risultato_id', sa.Integer(), nullable=False),
    sa.Column('creata_da', sa.Integer(), nullable=True),
    sa.CheckConstraint('status_a_id < status_b_id', name=op.f('ck_status_combinazione_ordine')),
    sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name=op.f('fk_status_combinazione_creata_da_users')),
    sa.ForeignKeyConstraint(['risultato_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_risultato_id_status')),
    sa.ForeignKeyConstraint(['status_a_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_status_a_id_status')),
    sa.ForeignKeyConstraint(['status_b_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_status_b_id_status')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_combinazione')),
    sa.UniqueConstraint('status_a_id', 'status_b_id', 'risultato_id', name=op.f('uq_status_combinazione_status_a_id_status_b_id_risultato_id'))
    )
    with op.batch_alter_table('status_combinazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_combinazione_status_a_id'), ['status_a_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_combinazione_status_b_id'), ['status_b_id'], unique=False)

    trasforma(op.get_bind())


def downgrade() -> None:
    with op.batch_alter_table('status_combinazione', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_status_combinazione_status_b_id'))
        batch_op.drop_index(batch_op.f('ix_status_combinazione_status_a_id'))

    op.drop_table('status_combinazione')
    with op.batch_alter_table('status', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_status_parent_id'))

    op.drop_table('status')
    # Nessun dato da riportare indietro: il programma di prima ha il suo elenco di status.
    # Le voci del catalogo create da questa revisione (gli status, con i loro flag) restano: non si cancellano mai
    # (scelta tecnica 2). Rieseguendo la revisione vengono riusate.
