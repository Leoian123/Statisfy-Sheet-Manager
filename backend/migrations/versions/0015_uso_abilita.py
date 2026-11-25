"""L'uso delle abilità: `uso_abilita`, `uso_nodo`, `roll_nodo`; origine di uno status per foreign key; livello di
lancio degli incantesimi; meccaniche del catalogo con soli riferimenti
(passo 7c, docs/migrazione/SCHEMA.md §4.6, §4.7, §4.7b e §7; D2, D10, D30, D41, D55, D59).

Revisione 0015 (precedente: 0014).
- `uso_abilita`: lo storico d'uso di un'istanza (D2): quando, in quale scontro e round, su chi, insieme a cosa, con
  che esito; in più il grado usato, il livello di lancio e l'overcast calcolato al lancio (D30), che il Master può
  togliere dopo (`overcast`) senza perdere ciò che il programma aveva calcolato (`overcast_calcolato`).
- `uso_nodo`: il paradigma scelto all'uso (D10), un nodo per riga, con foreign key vere.
- `roll_nodo`: i nodi allegati a un tiro, con il bonus e la nota di ciascuno.
- `status_istanza`: sparisce `origine_abilita` (il nome dell'abilità, provvisorio dal passo 6c-3) e nasce
  `origine_pg_abilita_id`, foreign key verso l'istanza che ha causato lo status (SET NULL se l'istanza viene tolta).
  I nomi scritti finora erano di abilità delle schede, che non sono istanze (D59): non c'è nulla a cui collegarli.
- `abilita.livello_lancio`: il livello di lancio di un incantesimo (da 1 a 10, vuoto = non stimato). Serve
  all'overcast, che si calcola al lancio sul nodo scelto e non più quando l'incantesimo si assegna.
- `abilita.efficacia`: l'efficacia della definizione (il moltiplicatore delle formule «× efficacia»), che finora
  stava solo nella copia scritta sulla scheda. Vuota = vale il grado con cui l'abilità viene usata, come prima.
- Le meccaniche già salvate nel catalogo (`abilita.mech`, `particolarita.mech`) passano ai riferimenti anche per ciò
  che il passo 7a aveva lasciato per nome: la risorsa di un costo e dell'azione «risorsa», le etichette che sono una
  sfera, le abilità citate (dopo quale abilità, combo, fusione), la statistica del catalogo a cui un effetto si
  riferisce, la specie di un'evocazione (una voce del bestiario: se non c'è nasce come abbozzo, com'è per le creature
  di un incontro). Ciò che non si trova nel catalogo resta com'è e viene segnalato nel registro della migrazione:
  l'editor lo rifiuta al primo salvataggio.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente (un riferimento già scritto non si tocca); nessun SQL testuale.
"""
import copy
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_ABILITA = ('incantesimo', 'miracolo', 'skill', 'passiva', 'attiva')
CK_VEICOLO = "veicolo IS NULL OR veicolo IN ('mano', 'abilita', 'sistema')"
CK_LIVELLO = "livello_lancio IS NULL OR (sottotipo = 'incantesimo' AND livello_lancio >= 1 AND livello_lancio <= 10)"
CK_EFFICACIA = "efficacia IS NULL OR efficacia >= 1"
COSTI_SPECIALI = ("stack", "cariche")
PREFISSO = "voce:"
ATTACCO = "attacco"  # l'attacco base: non è un'abilità del catalogo, è vocabolario del motore

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("stato", sa.String),
    sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
creatura = sa.Table("creatura", md, sa.Column("voce_id", sa.Integer, primary_key=True))
STAT_COMBATTIMENTO = ("precisione", "evasione", "critico", "blocco", "difesa", "difesaMag", "moltFis", "moltMag", "iniziativa")
TIPI_DANNO_SISTEMA = ("fisico", "magico", "puro")
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("abilita_id", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("origine_abilita", sa.String), sa.Column("origine_pg_abilita_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


# ---------------------------------------------------------------- le tabelle ricostruite, prima e dopo

def _status_istanza(dopo: bool) -> sa.Table:
    """`status_istanza` com'è prima (`dopo` falso) e dopo questa revisione: la ricostruzione parte da qui e non da ciò
    che SQLite sa dire di lei, così vincoli e indici conservano il loro nome."""
    m = sa.MetaData()
    for nome, pk in (('voce', 'id'), ('users', 'id'), ('characters', 'id'), ('npcs', 'id'), ('creatura_istanza', 'id'),
                     ('statistica', 'voce_id'), ('status', 'voce_id'), ('pg_abilita', 'id')):
        sa.Table(nome, m, sa.Column(pk, sa.Integer, primary_key=True))
    t = sa.Table(
        'status_istanza', m,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('status_id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('creatura_id', sa.Integer(), nullable=True),
        sa.Column('durata_s', sa.Integer(), nullable=True),
        sa.Column('stack', sa.Integer(), server_default='1', nullable=False),
        sa.Column('valore', sa.Float(), server_default='0', nullable=False),
        sa.Column('statistica_id', sa.Integer(), nullable=True),
        sa.Column('origine_voce_id', sa.Integer(), nullable=True),
        sa.Column('applicata_da', sa.Integer(), nullable=True),
        sa.Column('applicata_at', sa.String(length=40), server_default='', nullable=False),
        sa.Column('etichetta', sa.String(length=120), nullable=True),
        sa.Column('chiave', sa.String(length=40), nullable=True),
        sa.Column('polarita', sa.String(length=8), nullable=True),
        sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
        sa.Column('visibile_al_giocatore', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('scatto_s', sa.Integer(), server_default='0', nullable=False),
        sa.Column('veicolo', sa.String(length=8), nullable=True),
        *([sa.Column('usata_da_pg_id', sa.Integer(), nullable=True),
           sa.Column('origine_pg_abilita_id', sa.Integer(), nullable=True),
           sa.ForeignKeyConstraint(['origine_pg_abilita_id'], ['pg_abilita.id'],
                                   name='fk_status_istanza_origine_pg_abilita_id_pg_abilita', ondelete='SET NULL')]
          if dopo else
          [sa.Column('origine_abilita', sa.String(length=120), nullable=True),
           sa.Column('usata_da_pg_id', sa.Integer(), nullable=True)]),
        sa.CheckConstraint(CK_VEICOLO, name='ck_status_istanza_veicolo'),
        sa.ForeignKeyConstraint(['usata_da_pg_id'], ['characters.id'],
                                name='fk_status_istanza_usata_da_pg_id_characters', ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name='fk_status_istanza_tipo_danno_voce_id_voce'),
        sa.CheckConstraint("polarita IS NULL OR polarita IN ('buono', 'cattivo')", name='ck_status_istanza_polarita'),
        sa.CheckConstraint('(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1',
                           name='ck_status_istanza_portatore'),
        sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name='ck_status_istanza_durata'),
        sa.CheckConstraint('stack >= 1', name='ck_status_istanza_stack'),
        sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name='fk_status_istanza_applicata_da_users', ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['creatura_id'], ['creatura_istanza.id'], name='fk_status_istanza_creatura_id_creatura_istanza', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name='fk_status_istanza_npc_id_npcs', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['origine_voce_id'], ['voce.id'], name='fk_status_istanza_origine_voce_id_voce'),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name='fk_status_istanza_pg_id_characters', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name='fk_status_istanza_statistica_id_statistica'),
        sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name='fk_status_istanza_status_id_status'),
        sa.PrimaryKeyConstraint('id', name='pk_status_istanza'),
        sqlite_autoincrement=True)
    for col in ('creatura_id', 'npc_id', 'pg_id', 'status_id', *(['origine_pg_abilita_id'] if dopo else [])):
        sa.Index(f'ix_status_istanza_{col}', t.c[col])
    return t


def _abilita(dopo: bool) -> sa.Table:
    """`abilita` com'è prima e dopo questa revisione (vedi `_status_istanza`)."""
    m = sa.MetaData()
    sa.Table('voce', m, sa.Column('id', sa.Integer, primary_key=True), sa.Column('sottotipo', sa.String(20)),
             sa.UniqueConstraint('id', 'sottotipo'))
    for nome in ('dio', 'sfera', 'categoria_skill'):
        sa.Table(nome, m, sa.Column('voce_id', sa.Integer, primary_key=True))
    t = sa.Table(
        'abilita', m,
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('sottotipo', sa.String(length=20), nullable=False),
        sa.Column('dio_id', sa.Integer(), nullable=True),
        sa.Column('potenza_a', sa.Float(), nullable=True),
        sa.Column('potenza_b', sa.Float(), nullable=True),
        sa.Column('mech', sa.JSON(), nullable=True),
        sa.Column('mech_versione', sa.Integer(), server_default='1', nullable=False),
        sa.Column('sfera_id', sa.Integer(), nullable=True),
        sa.Column('deriva_da_id', sa.Integer(), nullable=True),
        sa.Column('categoria_id', sa.Integer(), nullable=True),
        *([sa.Column('livello_lancio', sa.Integer(), nullable=True),
           sa.Column('efficacia', sa.Integer(), nullable=True),
           sa.CheckConstraint(CK_LIVELLO, name='ck_abilita_livello_lancio'),
           sa.CheckConstraint(CK_EFFICACIA, name='ck_abilita_efficacia')] if dopo else []),
        sa.CheckConstraint(_in('sottotipo', TIPI_ABILITA), name='ck_abilita_sottotipo'),
        sa.CheckConstraint("(sottotipo = 'miracolo') = (dio_id IS NOT NULL)", name='ck_abilita_dio'),
        sa.CheckConstraint("sottotipo = 'miracolo' OR (potenza_a IS NULL AND potenza_b IS NULL)", name='ck_abilita_potenza'),
        sa.CheckConstraint("sottotipo = 'skill' OR (sfera_id IS NULL AND categoria_id IS NULL AND deriva_da_id IS NULL)",
                           name='ck_abilita_solo_skill'),
        sa.CheckConstraint('deriva_da_id IS NULL OR deriva_da_id <> voce_id', name='ck_abilita_deriva'),
        sa.CheckConstraint('mech_versione >= 1', name='ck_abilita_mech_versione'),
        sa.ForeignKeyConstraint(['voce_id', 'sottotipo'], ['voce.id', 'voce.sottotipo'], name='fk_abilita_voce_id_voce'),
        sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name='fk_abilita_dio_id_dio'),
        sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name='fk_abilita_sfera_id_sfera'),
        sa.ForeignKeyConstraint(['deriva_da_id'], ['abilita.voce_id'], name='fk_abilita_deriva_da_id_abilita'),
        sa.ForeignKeyConstraint(['categoria_id'], ['categoria_skill.voce_id'], name='fk_abilita_categoria_id_categoria_skill'),
        sa.PrimaryKeyConstraint('voce_id', name='pk_abilita'),
        sa.UniqueConstraint('sfera_id', name='uq_abilita_sfera_id'))
    for col in ('categoria_id', 'deriva_da_id', 'dio_id'):
        sa.Index(f'ix_abilita_{col}', t.c[col])
    return t


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT; None se non ne ha ancora dati o se non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione di una tabella il contatore torna a quello di prima: un id già usato e poi cancellato non
    viene mai dato a un'altra riga (scelte tecniche 114 e 145)."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


# ---------------------------------------------------------------- meccaniche: nomi → riferimenti (e ritorno)

def _rif(vid: int) -> str:
    return f"{PREFISSO}{int(vid)}"


def _id(testo) -> int | None:
    t = str(testo or "")
    return int(t[len(PREFISSO):]) if t.startswith(PREFISSO) and t[len(PREFISSO):].isdigit() else None


def _effetti(m: dict):
    def giu(effs):
        for e in effs or []:
            if isinstance(e, dict):
                yield e
                yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if isinstance(i, dict)])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if isinstance(r, dict)])


def _tabelle(conn) -> dict:
    """Ciò che serve a tradurre: risorse per codice, sfere per codice e per nome, abilità per nome e alias."""
    ris = {str(c).upper(): v for v, c in conn.execute(sa.select(risorsa.c.voce_id, risorsa.c.codice))}
    sf: dict[str, int] = {}
    for v, c, n in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice, voce.c.nome_norm)
                                .join(voce, voce.c.id == sfera.c.voce_id)):
        sf.setdefault(norm(c), v)
        sf.setdefault(n, v)
    ab: dict[str, set] = {}
    for v, n in conn.execute(sa.select(voce.c.id, voce.c.nome_norm).where(voce.c.tipo == "abilita")):
        ab.setdefault(n, set()).add(v)
    for v, n in conn.execute(sa.select(voce.c.id, voce_alias.c.testo_norm).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                             .where(voce.c.tipo == "abilita")):
        ab.setdefault(n, set()).add(v)
    st = {str(c).upper(): v for v, c in conn.execute(sa.select(statistica.c.voce_id, statistica.c.codice))}
    cr = {n: v for v, n in conn.execute(sa.select(voce.c.id, voce.c.nome_norm).join(creatura, creatura.c.voce_id == voce.c.id))}
    return {"risorse": ris, "sfere": sf, "abilita": {n: next(iter(ids)) for n, ids in ab.items() if len(ids) == 1},
            "statistiche": st, "codici_statistiche": {v: c for c, v in st.items()}, "creature": cr, "conn": conn,
            "nomi_creature": {v: n for v, n in conn.execute(
                sa.select(voce.c.id, voce.c.nome).join(creatura, creatura.c.voce_id == voce.c.id))},
            "codici_risorse": {v: c for c, v in ris.items()},
            "codici_sfere": {v: c for v, c in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice))},
            "nomi_abilita": {v: n for v, n in conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.tipo == "abilita"))}}


def _avanti(m: dict, tab: dict, resti: list[str]) -> dict:
    """La meccanica con i riferimenti al posto dei nomi. Ciò che non si trova resta com'è e finisce in `resti`."""
    out = copy.deepcopy(m)

    def risorsa_rif(testo, vuoto_e_mp: bool = False):
        t = str(testo or "")
        if _id(t) is not None or t in COSTI_SPECIALI:
            return t
        if not t and not vuoto_e_mp:
            return t
        vid = tab["risorse"].get((t or "MP").upper())
        if vid is None:
            resti.append(f"risorsa «{t}»")
            return t
        return _rif(vid)

    def etichetta(testo):
        t = str(testo or "").lstrip("#").strip()
        vid = tab["sfere"].get(norm(t)) if _id(t) is None else None
        return _rif(vid) if vid is not None else t

    def citata(testo):
        t = str(testo or "").strip()
        if not t or _id(t) is not None or t == ATTACCO:
            return t
        if t.startswith("#"):
            return "#" + etichetta(t)
        if norm(t) == ATTACCO:
            return ATTACCO
        vid = tab["abilita"].get(norm(t))
        if vid is None:
            resti.append(f"abilità «{t}»")
            return t
        return _rif(vid)
    def stat(testo):
        t = str(testo or "").strip()
        if not t or _id(t) is not None or t in STAT_COMBATTIMENTO or t in TIPI_DANNO_SISTEMA:
            return t
        vid = tab["statistiche"].get(t.upper()) or tab["sfere"].get(norm(t))  # una statistica, o il danno di una sfera
        if vid is None:
            resti.append(f"statistica o tipo di danno «{t}»")
            return t
        return _rif(vid)

    def evocata(testo):
        t = re.sub(r"\s+", " ", str(testo or "")).strip()
        if not t or _id(t) is not None:
            return t
        vid = tab["creature"].get(norm(t))
        if vid is None:  # la specie nasce nel bestiario come abbozzo, con il solo nome (D6)
            conn = tab["conn"]
            ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
            vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "creatura", voce.c.nome_norm == norm(t)))
            if vid is None:
                vid = conn.execute(sa.insert(voce).values(tipo="creatura", sottotipo="", nome=t[:120], nome_norm=norm(t)[:120],
                                                          stato="abbozzo", created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
            conn.execute(sa.insert(creatura).values(voce_id=vid))
            tab["creature"][norm(t)] = vid
        return _rif(vid)
    for c in out.get("costi") or []:
        if isinstance(c, dict):
            c["risorsa"] = risorsa_rif(c.get("risorsa") or "MP")
    for e in _effetti(out):
        az = e.get("azione") or {}
        if az.get("op") == "risorsa":
            az["risorsa"] = risorsa_rif(az.get("risorsa"), vuoto_e_mp=True)
        if az.get("stat"):
            az["stat"] = stat(az["stat"])
        if az.get("op") == "evoca" and az.get("nome"):
            az["nome"] = evocata(az["nome"])
        tr = e.get("trigger") or {}
        if tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            tr["abilita"] = citata(tr["abilita"])
    if out.get("etichette"):
        out["etichette"] = list(dict.fromkeys(etichetta(x) for x in out["etichette"]))
    for r in out.get("rider") or []:
        if isinstance(r, dict) and r.get("etichetta"):
            r["etichetta"] = etichetta(r["etichetta"])
    for i in out.get("interazioni") or []:
        if isinstance(i, dict) and i.get("dopo"):
            i["dopo"] = citata(i["dopo"])
    if out.get("fusione"):
        out["fusione"] = [citata(x) for x in out["fusione"]]
    return out


def _indietro(m: dict, tab: dict) -> dict:
    """Il percorso inverso, per il programma di prima: codici delle risorse e nomi al posto dei riferimenti."""
    out = copy.deepcopy(m)

    def risorsa_codice(testo, minuscolo: bool = False):
        vid = _id(testo)
        c = tab["codici_risorse"].get(vid) if vid is not None else None
        return (c.lower() if minuscolo else c) if c else testo

    def etichetta(testo):
        vid = _id(testo)
        return tab["codici_sfere"].get(vid, testo) if vid is not None else testo

    def citata(testo):
        t = str(testo or "")
        if t.startswith("#"):
            return "#" + etichetta(t[1:])
        if t == ATTACCO:
            return "Attacco"
        vid = _id(t)
        return tab["nomi_abilita"].get(vid, t) if vid is not None else t
    for c in out.get("costi") or []:
        if isinstance(c, dict) and c.get("risorsa"):
            c["risorsa"] = risorsa_codice(c["risorsa"])
    for e in _effetti(out):
        az = e.get("azione") or {}
        if az.get("op") == "risorsa" and az.get("risorsa"):
            az["risorsa"] = risorsa_codice(az["risorsa"], minuscolo=True)
        if _id(az.get("stat")) is not None:
            az["stat"] = tab["codici_statistiche"].get(_id(az["stat"])) or tab["codici_sfere"].get(_id(az["stat"]), az["stat"])
        if az.get("op") == "evoca" and _id(az.get("nome")) is not None:
            az["nome"] = tab["nomi_creature"].get(_id(az["nome"]), az["nome"])
        tr = e.get("trigger") or {}
        if tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            tr["abilita"] = citata(tr["abilita"])
    if out.get("etichette"):
        out["etichette"] = [etichetta(x) for x in out["etichette"]]
    for r in out.get("rider") or []:
        if isinstance(r, dict) and r.get("etichetta"):
            r["etichetta"] = etichetta(r["etichetta"])
    for i in out.get("interazioni") or []:
        if isinstance(i, dict) and i.get("dopo"):
            i["dopo"] = citata(i["dopo"])
    if out.get("fusione"):
        out["fusione"] = [citata(x) for x in out["fusione"]]
    return out


def traduci_meccaniche(conn, avanti: bool = True) -> dict:
    """Riscrive le meccaniche del catalogo e delle particolarità. Idempotente. Ritorna {cambiate, resti}."""
    tab = _tabelle(conn)
    fatte = {"cambiate": 0, "resti": []}
    for tabella, pk in ((abilita, abilita.c.voce_id), (particolarita, particolarita.c.id)):
        for rid, m in conn.execute(sa.select(pk, tabella.c.mech)).all():
            if not isinstance(m, dict):
                continue
            resti: list[str] = []
            nuova = _avanti(m, tab, resti) if avanti else _indietro(m, tab)
            if resti:
                fatte["resti"].append(f"{tabella.name} {rid}: " + ", ".join(dict.fromkeys(resti)))
            if nuova != m:
                conn.execute(sa.update(tabella).where(pk == rid).values(mech=nuova))
                fatte["cambiate"] += 1
    return fatte


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    ha = sa.inspect(conn).has_table

    if not ha('uso_abilita'):
        op.create_table(
            'uso_abilita',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('istanza_id', sa.Integer(), nullable=False),
            sa.Column('scontro_id', sa.Integer(), nullable=True),
            sa.Column('turno', sa.Integer(), nullable=True),
            sa.Column('bersagli', sa.JSON(), nullable=False),
            sa.Column('insieme_a', sa.JSON(), nullable=False),
            sa.Column('esito', sa.Text(), nullable=True),
            sa.Column('at', sa.String(length=40), server_default='', nullable=False),
            sa.Column('grado', sa.Integer(), server_default='1', nullable=False),
            sa.Column('livello_lancio', sa.Integer(), nullable=True),
            sa.Column('overcast', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('overcast_calcolato', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('usata_da', sa.Integer(), nullable=True),
            sa.CheckConstraint('grado >= 0', name=op.f('ck_uso_abilita_grado')),
            sa.CheckConstraint('turno IS NULL OR turno >= 0', name=op.f('ck_uso_abilita_turno')),
            sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_uso_abilita_istanza_id_pg_abilita'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_uso_abilita_scontro_id_scontri'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['usata_da'], ['users.id'], name=op.f('fk_uso_abilita_usata_da_users'), ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_uso_abilita')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('uso_abilita', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_uso_abilita_istanza_id'), ['istanza_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_uso_abilita_scontro_id'), ['scontro_id'], unique=False)
    if not ha('uso_nodo'):
        op.create_table(
            'uso_nodo',
            sa.Column('uso_id', sa.Integer(), nullable=False),
            sa.Column('istanza_id', sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_uso_nodo_uso_id_uso_abilita'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_uso_nodo_istanza_id_pg_abilita'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('uso_id', 'istanza_id', name=op.f('pk_uso_nodo')))
        with op.batch_alter_table('uso_nodo', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_uso_nodo_istanza_id'), ['istanza_id'], unique=False)
    if not ha('roll_nodo'):
        op.create_table(
            'roll_nodo',
            sa.Column('roll_id', sa.Integer(), nullable=False),
            sa.Column('istanza_id', sa.Integer(), nullable=False),
            sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
            sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
            sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_nodo_roll_id_rolls'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_roll_nodo_istanza_id_pg_abilita'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('roll_id', 'istanza_id', name=op.f('pk_roll_nodo')))
        with op.batch_alter_table('roll_nodo', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_roll_nodo_istanza_id'), ['istanza_id'], unique=False)

    colonne = {c["name"] for c in sa.inspect(conn).get_columns('status_istanza')}
    if 'origine_pg_abilita_id' not in colonne:
        ultimo = _ultimo_id(conn, 'status_istanza')
        with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(False), recreate='always') as batch_op:
            batch_op.drop_column('origine_abilita')
            batch_op.add_column(sa.Column('origine_pg_abilita_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f('fk_status_istanza_origine_pg_abilita_id_pg_abilita'), 'pg_abilita',
                                        ['origine_pg_abilita_id'], ['id'], ondelete='SET NULL')
            batch_op.create_index(batch_op.f('ix_status_istanza_origine_pg_abilita_id'), ['origine_pg_abilita_id'], unique=False)
        _ripristina_ultimo_id(conn, 'status_istanza', ultimo)

    colonne = {c["name"] for c in sa.inspect(conn).get_columns('abilita')}
    if 'livello_lancio' not in colonne:
        with op.batch_alter_table('abilita', schema=None, copy_from=_abilita(False), recreate='always') as batch_op:
            batch_op.add_column(sa.Column('livello_lancio', sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column('efficacia', sa.Integer(), nullable=True))
            batch_op.create_check_constraint(batch_op.f('ck_abilita_livello_lancio'), CK_LIVELLO)
            batch_op.create_check_constraint(batch_op.f('ck_abilita_efficacia'), CK_EFFICACIA)

    fatte = traduci_meccaniche(conn, avanti=True)
    if fatte["cambiate"]:
        log.info("Meccaniche del catalogo: %s passate ai riferimenti (risorse, etichette, abilità citate).", fatte["cambiate"])
    for r in fatte["resti"]:
        log.warning("Meccanica con un nome che non è nel catalogo, lasciato com'è (%s).", r)


def downgrade() -> None:
    conn = op.get_bind()
    # Il programma di prima legge i codici e i nomi: le meccaniche tornano com'erano
    traduci_meccaniche(conn, avanti=False)
    with op.batch_alter_table('abilita', schema=None, copy_from=_abilita(True), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_abilita_efficacia'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_abilita_livello_lancio'), type_='check')
        batch_op.drop_column('efficacia')
        batch_op.drop_column('livello_lancio')
    # L'origine torna un testo: il nome dell'abilità dell'istanza che aveva causato lo status
    nomi = {i: n for i, n in conn.execute(
        sa.select(pg_abilita.c.id, voce.c.nome).join(voce, voce.c.id == pg_abilita.c.abilita_id))}
    righe = conn.execute(sa.select(status_istanza.c.id, status_istanza.c.origine_pg_abilita_id)
                         .where(status_istanza.c.origine_pg_abilita_id.is_not(None))).all()
    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(True), recreate='always') as batch_op:
        batch_op.drop_index(batch_op.f('ix_status_istanza_origine_pg_abilita_id'))
        batch_op.drop_constraint(batch_op.f('fk_status_istanza_origine_pg_abilita_id_pg_abilita'), type_='foreignkey')
        batch_op.drop_column('origine_pg_abilita_id')
        batch_op.add_column(sa.Column('origine_abilita', sa.String(length=120), nullable=True))
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
    for rid, ist in righe:
        if nomi.get(ist):
            conn.execute(sa.update(status_istanza).where(status_istanza.c.id == rid).values(origine_abilita=nomi[ist][:120]))
    # Lo storico d'uso e i nodi dei tiri si perdono: il programma di prima non li conosce
    op.drop_table('roll_nodo')
    op.drop_table('uso_nodo')
    op.drop_table('uso_abilita')
