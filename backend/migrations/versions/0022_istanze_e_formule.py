"""Più istanze della stessa abilità, potenza dei miracoli per grado, ricariche lunghe (docs/migrazione/archivio/D61_D73.md;
D61, D62, D63, D64, D67, D73).

Revisione 0022 (precedente: 0021).
- **Espandi**:
  - `pg_abilita` perde i due vincoli di unicità su portatore e abilità (D62): chiuso un ciclo l'istanza resta al
    grado X e si riapprende con un'istanza nuova, quindi un personaggio può averne più d'una;
  - `abilita.potenza_c` (D67): quanto il grado moltiplica la potenza di un miracolo,
    `(1 + c × (grado − 1)) × (a + b × Fede)`. Solo dei miracoli, mai negativo;
  - `ricarica` (D73): la ricarica in corso di un'istanza, in secondi di tempo di gioco, con una foreign key vera
    verso l'istanza. Sostituisce le ricariche scritte nel JSON della plancia.
- **Trasforma** (idempotente):
  - ogni miracolo che ha già la potenza (`a` o `b`) riceve `c = 1`, il valore che l'editor propone (D67);
  - nasce «Cura», miracolo di Luxor (D61), con `a = 50`, `b = 0,1`, `c = 1`: solo se il dio c'è (lo si trova dalla
    sua chiave stabile, `dio.chiave`) e se un miracolo con quel nome non esiste già;
  - l'attiva «All In» riceve la ricarica di un giorno di tempo di gioco (D73), se non ne ha ancora una;
  - le ricariche a turni delle abilità del catalogo scritte sulla plancia dei PG (`characters.combat.cooldowns` con
    `istanza_id`) diventano righe di `ricarica`. Le ricariche «reali» di prima (`characters.combat.ricariche`:
    nome dell'abilità → ora del mondo reale) si tolgono: erano per nome e sull'ora reale, non si possono convertire.
- **Niente da trasformare per D63 e D64**: il grado nella sfera è una grandezza nuova delle formule (nessuna
  meccanica esistente la cita) e la sostituibilità è una regola di lettura.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.

**Tornando indietro si perde** (il programma di prima non lo sa esprimere):
- le istanze in più di una stessa abilità: per ogni portatore e abilità resta la più vecchia, che raccoglie cicli
  chiusi e usi di tutte, le loro particolarità, i rami, lo storico d'uso e i nodi dei tiri; il grado e la percentuale
  restano quelli dell'istanza più recente (quella che il personaggio stava riapprendendo);
- `potenza_c` e, con lui, l'effetto del grado sulla potenza;
- le ricariche lunghe (tornano sulla plancia come ricariche a turni, con i turni che mancano) e quelle dei PNG; fra
  le ricariche di più istanze unite resta la più lunga;
- la ricarica di «All In» torna a zero. «Cura» resta nel catalogo: è un miracolo come gli altri.
"""
import logging
import math
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TURNO_SECONDI = 6
POTENZA_C = 1.0
CHIAVE_DIO_CURA = "luxor"
# «Cura» (D16, D61, D67): gli stessi valori di app/abilita.py `SEED_MIRACOLI` (un test confronta le due copie).
SEED_CURA = {"nome": "Cura", "descrizione": "Il dio chiude le ferite di un alleato.",
             "potenza_a": 50.0, "potenza_b": 0.1, "potenza_c": 1.0}
# «All In» (D73): gli stessi valori di app/titoli.py `SEED_RICARICA_ALL_IN`.
NOME_ALL_IN = "All In"
RICARICA_ALL_IN = {"valore": 1, "unita": "giorni"}
UQ_PG = "uq_pg_abilita_pg_id_abilita_id"
UQ_NPC = "uq_pg_abilita_npc_id_abilita_id"
CK_POTENZA = "sottotipo = 'miracolo' OR (potenza_a IS NULL AND potenza_b IS NULL AND potenza_c IS NULL)"
CK_POTENZA_PRIMA = "sottotipo = 'miracolo' OR (potenza_a IS NULL AND potenza_b IS NULL)"


def mech_cura() -> dict:
    """La meccanica di «Cura» com'è salvata dal catalogo delle abilità (la forma completa di app/mech.py `dump`): cura
    un alleato del 100% della potenza, senza tiro per colpire. Un test la confronta con quella che scrive il seed."""
    return {"v": 1, "tipo": "miracolo", "costi": [], "cooldown": {"valore": 0, "unita": "turni"}, "usi": None,
            "timing": "mio_turno", "azione": "principale",
            "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True}, "tiro_colpire": False, "rischio": 0.0,
            "etichette": [],
            "effetti": [{"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
                         "bersaglio": {"lato": "alleato", "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0,
                                       "portata": "distanza"},
                         "azione": {"op": "cura", "status": "", "stack": 1, "turni": 0, "stat": "", "valore": 0.0,
                                    "pct": 0.0, "risorsa": "", "modo": "", "nome": "", "hp": 0.0, "eccesso_scudo": False,
                                    "polarita": "", "testo": ""},
                         "formula": {"base": "potenza", "min": 0.0, "max": 0.0, "dadi": "", "pct": 100.0, "di": "bersaglio",
                                     "quale": "max", "molt": "nessuno", "tipo": "magico", "penetrazione": 0.0, "sfera": ""},
                         "condizioni": [], "scaling": [], "probabilita": 100.0, "critico": 0.0, "ritardo": 0, "figli": []}],
            "interazioni": [], "rider": [], "fusione": []}


md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("x_ciclo", sa.Integer), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
                sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("dio_id", sa.Integer), sa.Column("potenza_a", sa.Float), sa.Column("potenza_b", sa.Float),
                   sa.Column("potenza_c", sa.Float), sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer),
                      sa.Column("parent_id", sa.Integer), sa.Column("grado", sa.Integer), sa.Column("pct", sa.Float),
                      sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("istanza_id", sa.Integer))
uso_abilita = sa.Table("uso_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("istanza_id", sa.Integer))
uso_nodo = sa.Table("uso_nodo", md, sa.Column("uso_id", sa.Integer, primary_key=True),
                    sa.Column("istanza_id", sa.Integer, primary_key=True))
roll_nodo = sa.Table("roll_nodo", md, sa.Column("roll_id", sa.Integer, primary_key=True),
                     sa.Column("istanza_id", sa.Integer, primary_key=True))
ricarica = sa.Table("ricarica", md, sa.Column("istanza_id", sa.Integer, primary_key=True), sa.Column("secondi", sa.Float),
                    sa.Column("lunga", sa.Boolean))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("combat", sa.JSON))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("origine_pg_abilita_id", sa.Integer))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _abilita_per_nome(conn, sottotipo: str, nome: str) -> int | None:
    """L'abilità di quel tipo con quel nome (o quell'altro nome): l'id della voce."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "abilita", voce.c.sottotipo == sottotipo,
                                                 voce.c.nome_norm == n))
    if vid is None:
        vid = conn.scalar(sa.select(voce_alias.c.voce_id).join(voce, voce.c.id == voce_alias.c.voce_id)
                          .where(voce.c.tipo == "abilita", voce.c.sottotipo == sottotipo, voce_alias.c.testo_norm == n))
    return vid


# ---------------------------------------------------------------- i dati

def potenza_per_grado(conn) -> int:
    """D67: ogni miracolo con la potenza definita e senza `c` riceve 1, ciò che l'editor propone. Ritorna quanti."""
    return conn.execute(sa.update(abilita).where(
        abilita.c.sottotipo == "miracolo", abilita.c.potenza_c.is_(None),
        sa.or_(abilita.c.potenza_a.is_not(None), abilita.c.potenza_b.is_not(None))).values(potenza_c=POTENZA_C)).rowcount


def cura(conn) -> int | None:
    """D61: «Cura», miracolo di Luxor. Il dio si trova dalla chiave stabile; se manca (un DB senza dei) non nasce
    nulla: lo crea il seed del programma. Un miracolo «Cura» che esiste già si lascia com'è. Ritorna l'id se è nato."""
    dio_id = conn.scalar(sa.select(dio.c.voce_id).where(dio.c.chiave == CHIAVE_DIO_CURA))
    if dio_id is None or _abilita_per_nome(conn, "miracolo", SEED_CURA["nome"]) is not None:
        return None
    ora = _ora()
    vid = conn.execute(voce.insert().values(
        tipo="abilita", sottotipo="miracolo", nome=SEED_CURA["nome"], nome_norm=norm(SEED_CURA["nome"]),
        descrizione=SEED_CURA["descrizione"], stato="definita", created_at=ora, updated_at=ora,
        version=1)).inserted_primary_key[0]
    conn.execute(abilita.insert().values(
        voce_id=vid, sottotipo="miracolo", dio_id=dio_id, potenza_a=SEED_CURA["potenza_a"],
        potenza_b=SEED_CURA["potenza_b"], potenza_c=SEED_CURA["potenza_c"], mech=mech_cura(), mech_versione=1))
    return vid


def all_in(conn, ricarica_nuova: dict, ricarica_attesa: dict) -> bool:
    """D73: la ricarica dell'attiva «All In» passa da `ricarica_attesa` a `ricarica_nuova`. Se è già diversa da quella
    attesa (il Master l'ha cambiata) non si tocca. Ritorna True se è cambiata."""
    vid = _abilita_per_nome(conn, "attiva", NOME_ALL_IN)
    if vid is None:
        return False
    m = conn.scalar(sa.select(abilita.c.mech).where(abilita.c.voce_id == vid))
    if not isinstance(m, dict):
        return False
    adesso = m.get("cooldown") or {"valore": 0, "unita": "turni"}
    if int(adesso.get("valore") or 0) != int(ricarica_attesa["valore"]) or \
            (int(ricarica_attesa["valore"]) and adesso.get("unita") != ricarica_attesa["unita"]):
        return False
    conn.execute(sa.update(abilita).where(abilita.c.voce_id == vid).values(mech={**m, "cooldown": dict(ricarica_nuova)}))
    return True


def ricariche_dalla_plancia(conn) -> tuple[int, int]:
    """Le ricariche delle abilità del catalogo scritte sulla plancia di un PG (`cooldowns` con `istanza_id`) diventano
    righe di `ricarica`; le ricariche «reali» per nome (`ricariche`) si tolgono. Ritorna (righe nate, PG toccati)."""
    nate = toccati = 0
    sue = {}
    for iid, pg in conn.execute(sa.select(pg_abilita.c.id, pg_abilita.c.pg_id)).all():
        sue[iid] = pg
    gia = set(conn.scalars(sa.select(ricarica.c.istanza_id)))
    for cid, combat in conn.execute(sa.select(characters.c.id, characters.c.combat)).all():
        if not isinstance(combat, dict):
            continue
        restano, cambiato = [], "ricariche" in combat
        for x in combat.get("cooldowns") or []:
            iid = x.get("istanza_id") if isinstance(x, dict) else None
            if not isinstance(iid, int) or isinstance(iid, bool):
                restano.append(x)
                continue
            cambiato = True
            secondi = x.get("secondi") if isinstance(x.get("secondi"), (int, float)) else None
            if secondi is None:
                secondi = (x.get("turns") if isinstance(x.get("turns"), (int, float)) else 0) * TURNO_SECONDI
            if sue.get(iid) == cid and iid not in gia and secondi > 0:
                conn.execute(ricarica.insert().values(istanza_id=iid, secondi=float(secondi), lunga=False))
                gia.add(iid)
                nate += 1
        if cambiato:
            nuovo = {k: v for k, v in combat.items() if k != "ricariche"}
            nuovo["cooldowns"] = restano
            conn.execute(sa.update(characters).where(characters.c.id == cid).values(combat=nuovo))
            toccati += 1
    return nate, toccati


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if {UQ_PG, UQ_NPC} & {u["name"] for u in insp.get_unique_constraints('pg_abilita')}:
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)  # l'id di un'istanza non si riusa mai
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.drop_constraint(batch_op.f(UQ_PG), type_='unique')
            batch_op.drop_constraint(batch_op.f(UQ_NPC), type_='unique')
    if 'potenza_c' not in {c["name"] for c in insp.get_columns('abilita')}:
        with op.batch_alter_table('abilita', schema=None, copy_from=_riflessa(conn, 'abilita'), recreate='always') as batch_op:
            batch_op.add_column(sa.Column('potenza_c', sa.Float(), nullable=True))
            batch_op.drop_constraint(batch_op.f('ck_abilita_potenza'), type_='check')
            batch_op.create_check_constraint(batch_op.f('ck_abilita_potenza'), CK_POTENZA)
            batch_op.create_check_constraint(batch_op.f('ck_abilita_potenza_c'), 'potenza_c IS NULL OR potenza_c >= 0')
    if 'ricarica' not in set(insp.get_table_names()):
        op.create_table(
            'ricarica',
            sa.Column('istanza_id', sa.Integer(), nullable=False),
            sa.Column('secondi', sa.Float(), nullable=False),
            sa.Column('lunga', sa.Boolean(), server_default='0', nullable=False),
            sa.CheckConstraint('secondi > 0', name=op.f('ck_ricarica_secondi')),
            sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_ricarica_istanza_id_pg_abilita'),
                                    ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('istanza_id', name=op.f('pk_ricarica')))

    n = potenza_per_grado(conn)
    if n:
        log.info("Miracoli: %s con il coefficiente del grado c = 1 (D67).", n)
    vid = cura(conn)
    if vid is not None:
        log.info("Catalogo delle abilità: «Cura» (id %s), miracolo di Luxor (D61).", vid)
    if all_in(conn, RICARICA_ALL_IN, {"valore": 0, "unita": "turni"}):
        log.info("«All In»: ricarica di un giorno di tempo di gioco (D73).")
    nate, toccati = ricariche_dalla_plancia(conn)
    if toccati:
        log.info("Ricariche: %s passate dalla plancia alla tabella, %s plance riscritte (D73).", nate, toccati)


def _nomi_abilita(conn) -> dict:
    return dict(conn.execute(sa.select(pg_abilita.c.id, voce.c.nome).join(voce, voce.c.id == pg_abilita.c.abilita_id)).all())


def ricariche_sulla_plancia(conn) -> None:
    """Indietro: le ricariche dei PG tornano nel JSON della plancia, com'erano prima (nome letto adesso dal catalogo,
    turni per eccesso, `istanza_id`). Quelle lunghe diventano turni; quelle dei PNG si perdono."""
    nomi = _nomi_abilita(conn)
    per_pg: dict[int, list[dict]] = {}
    righe = conn.execute(sa.select(ricarica.c.istanza_id, ricarica.c.secondi, pg_abilita.c.pg_id)
                         .join(pg_abilita, pg_abilita.c.id == ricarica.c.istanza_id).order_by(ricarica.c.istanza_id)).all()
    for iid, secondi, pg in righe:
        if pg is None:
            continue
        turni = int(math.ceil(float(secondi) / TURNO_SECONDI))
        voce_cd = {"name": nomi.get(iid, ""), "turns": turni, "istanza_id": iid}
        if float(secondi) != turni * TURNO_SECONDI:
            voce_cd["secondi"] = float(secondi)
        per_pg.setdefault(pg, []).append(voce_cd)
    for cid, combat in conn.execute(sa.select(characters.c.id, characters.c.combat)
                                    .where(characters.c.id.in_(list(per_pg)))).all():
        combat = dict(combat) if isinstance(combat, dict) else {}
        combat["cooldowns"] = [*(combat.get("cooldowns") or []), *per_pg[cid]]
        conn.execute(sa.update(characters).where(characters.c.id == cid).values(combat=combat))


def una_istanza_per_abilita(conn) -> int:
    """Indietro: per ogni portatore e abilità resta l'istanza più vecchia, che raccoglie ciò che le altre avevano
    (vedi in testa che cosa si perde). Ritorna quante istanze sono state unite alla più vecchia."""
    gruppi: dict[tuple, list] = {}
    for r in conn.execute(sa.select(pg_abilita).order_by(pg_abilita.c.id)).mappings().all():
        gruppi.setdefault((r["pg_id"], r["npc_id"], r["abilita_id"]), []).append(r)
    unite = 0
    for righe in gruppi.values():
        if len(righe) < 2:
            continue
        tiene, altre, ultima = righe[0], righe[1:], righe[-1]
        ids = [x["id"] for x in altre]
        conn.execute(sa.update(particolarita).where(particolarita.c.istanza_id.in_(ids)).values(istanza_id=tiene["id"]))
        conn.execute(sa.update(pg_abilita).where(pg_abilita.c.parent_id.in_(ids)).values(parent_id=tiene["id"]))
        conn.execute(sa.update(uso_abilita).where(uso_abilita.c.istanza_id.in_(ids)).values(istanza_id=tiene["id"]))
        conn.execute(sa.update(status_istanza).where(status_istanza.c.origine_pg_abilita_id.in_(ids))
                     .values(origine_pg_abilita_id=tiene["id"]))
        # la ricarica più lunga fra quelle delle istanze unite resta alla più vecchia (una riga per istanza)
        in_corso = conn.execute(sa.select(ricarica.c.secondi, ricarica.c.lunga)
                                .where(ricarica.c.istanza_id.in_([tiene["id"], *ids])).order_by(ricarica.c.secondi.desc())).first()
        conn.execute(ricarica.delete().where(ricarica.c.istanza_id.in_([tiene["id"], *ids])))
        if in_corso is not None:
            conn.execute(ricarica.insert().values(istanza_id=tiene["id"], secondi=in_corso[0], lunga=in_corso[1]))
        for tab, chiave in ((uso_nodo, uso_nodo.c.uso_id), (roll_nodo, roll_nodo.c.roll_id)):
            gia = set(conn.scalars(sa.select(chiave).where(tab.c.istanza_id == tiene["id"])))
            for k, iid in conn.execute(sa.select(chiave, tab.c.istanza_id).where(tab.c.istanza_id.in_(ids))
                                       .order_by(chiave, tab.c.istanza_id)).all():
                if k in gia:  # lo stesso uso (o tiro) aveva già la più vecchia fra i nodi: la riga in più sparisce
                    conn.execute(tab.delete().where(chiave == k, tab.c.istanza_id == iid))
                else:
                    conn.execute(sa.update(tab).where(chiave == k, tab.c.istanza_id == iid).values(istanza_id=tiene["id"]))
                    gia.add(k)
        conn.execute(sa.update(pg_abilita).where(pg_abilita.c.id == tiene["id"]).values(
            grado=ultima["grado"], pct=ultima["pct"], cicli_chiusi=sum(int(x["cicli_chiusi"] or 0) for x in righe),
            usi=sum(int(x["usi"] or 0) for x in righe)))
        conn.execute(pg_abilita.delete().where(pg_abilita.c.id.in_(ids)))
        unite += len(ids)
    return unite


def downgrade() -> None:
    conn = op.get_bind()
    all_in(conn, {"valore": 0, "unita": "turni"}, RICARICA_ALL_IN)
    # prima si uniscono le istanze in più (le foreign key sono spente durante la revisione: nulla sparisce a cascata,
    # ogni riga che le indica si sposta qui), poi le ricariche tornano sulla plancia con l'id dell'istanza rimasta
    unite = una_istanza_per_abilita(conn)
    if unite:
        log.warning("Abilità dei personaggi: %s istanze in più unite alla più vecchia della stessa abilità (il programma "
                    "di prima ne ammette una sola).", unite)
    ricariche_sulla_plancia(conn)
    op.drop_table('ricarica')
    with op.batch_alter_table('abilita', schema=None, copy_from=_riflessa(conn, 'abilita'), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_abilita_potenza_c'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_abilita_potenza'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_abilita_potenza'), CK_POTENZA_PRIMA)
        batch_op.drop_column('potenza_c')
    prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)
    with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
        batch_op.create_unique_constraint(batch_op.f(UQ_PG), ['pg_id', 'abilita_id'])
        batch_op.create_unique_constraint(batch_op.f(UQ_NPC), ['npc_id', 'abilita_id'])
