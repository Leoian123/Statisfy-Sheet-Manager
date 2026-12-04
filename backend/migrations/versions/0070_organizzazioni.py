"""Le organizzazioni: regni, associazioni, casati e party sono una sola entità (D329–D332; scelte tecniche 4200–4219).

Revisione 0070 (precedente: 0069).
- **Il tipo** (D329): `voce.tipo` ammette `tipo_organizzazione`, una voce del catalogo con i suoi flag (`voce_flag`):
  `esclusiva` (si sta in una sola organizzazione di quel tipo, D331), `viaggiano_insieme` (i membri sono «insieme»
  fuori dagli scontri, D126: il party), `cittadinanza` (dà la cittadinanza, D298: il regno), `incassa_chi_chiude`
  (D310, D320: la missione la incassa chi la chiude, ciò che concede va a chi la fa). Il seme (`semina_tipi`, che usa
  anche l'app su un DB nuovo): Regno, Party, Associazione, Gilda di giocatori, Casato.
- **L'organizzazione è la riga di `regno`** (scelta 4200: ogni pezzo la indica già per `regno_id`), con `tipo_id`
  (i regni che ci sono diventano del tipo Regno), `max_membri` ed `esclusiva` (D331).
- **Membri, ranghi, requisiti** (D330, D331): le tabelle nuove `appartenenza` (un PG, un PNG o un esemplare, con il
  rango; `esclusiva_tipo_id` tiene l'esclusiva per tipo nel database), `rango` (il capo, D251: al più uno, tenuto da
  uno solo; un rango può essere un seggio) e `requisito_ingresso` (cittadinanza, razza, livello, titolo, classe; di
  un'organizzazione o di un tipo).
- **Il gruppo diventa un'organizzazione di tipo Party** (D332): ogni `gruppo` diventa una voce `regno` con il suo
  nome (se c'è già un'organizzazione con quel nome: «nome (gruppo N)») e la riga di `regno`; i suoi membri entrano
  con l'esclusiva del tipo; il capogruppo riceve il rango «Capogruppo» (capo). Le colonne che indicavano un gruppo
  passano all'organizzazione: `missione_partecipazione.gruppo_id` e `missione_offerta.a_gruppo_id` nelle colonne del
  regno che c'erano già (`regno_id`, `a_regno_id`), `missione_conoscenza.gruppo_id` in `regno_id`,
  `seggio_elettore.gruppo_id` in `elettore_regno_id`. Poi `gruppo` e `gruppo_membro` si tolgono.

Idempotente: ogni passo si fa solo se serve (una colonna che c'è già, un gruppo già convertito non si rifanno).

Tornando indietro: le organizzazioni dei tipi che fanno viaggiare insieme tornano gruppi (un portatore in un solo
gruppo: chi era in più party resta nel primo; il capo torna capogruppo); quelle dei tipi che danno la cittadinanza
restano regni; le altre (associazioni, gilde, casati) si perdono, con ciò che le indicava. Ogni perdita va nel
registro.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0070'
down_revision = '0069'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "tipo_organizzazione"
NOME_CAPO = "Capogruppo"  # come app/gruppi.NOME_CAPO
REGNO, PARTY = "Regno", "Party"
# Il seme dei tipi (D329): nome, descrizione, flag. Lo legge anche l'app su un DB nuovo (scelta 4002)
TIPI = (
    (REGNO, "Un regno: dà la cittadinanza ai suoi PG; una missione del regno la incassa chi la chiude.",
     ("cittadinanza", "incassa_chi_chiude")),
    (PARTY, "Chi viaggia insieme: un portatore sta in un solo party, e i membri sono «insieme» fuori dagli scontri.",
     ("esclusiva", "viaggiano_insieme")),
    ("Associazione", "Un'associazione: una torre, un ordine, una compagnia. Si può stare in più d'una.", ()),
    ("Gilda di giocatori", "La gilda dei giocatori: se ne ha una sola alla volta.", ("esclusiva",)),
    ("Casato", "Una famiglia nobile o un lignaggio.", ()),
)

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
regno = sa.Table("regno", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("tipo_id", sa.Integer),
                 sa.Column("opportunita", sa.Text), sa.Column("baratto", sa.Boolean),
                 sa.Column("esclusiva", sa.Boolean))
gruppo = sa.Table("gruppo", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String),
                  sa.Column("creato_at", sa.String))
gruppo_membro = sa.Table("gruppo_membro", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("gruppo_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                         sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                         sa.Column("entrato_at", sa.String), sa.Column("capogruppo", sa.Boolean))
rango = sa.Table("rango", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                 sa.Column("nome", sa.String), sa.Column("ordine", sa.Integer), sa.Column("max_membri", sa.Integer),
                 sa.Column("capo", sa.Boolean))
appartenenza = sa.Table("appartenenza", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("regno_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                        sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                        sa.Column("rango_id", sa.Integer), sa.Column("esclusiva_tipo_id", sa.Integer),
                        sa.Column("entrato_at", sa.String))
partecipazione = sa.Table("missione_partecipazione", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("pg_id", sa.Integer), sa.Column("gruppo_id", sa.Integer),
                          sa.Column("regno_id", sa.Integer), sa.Column("stato", sa.String),
                          sa.Column("chiusa_at", sa.String))
conoscenza = sa.Table("missione_conoscenza", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("gruppo_id", sa.Integer), sa.Column("regno_id", sa.Integer))
offerta = sa.Table("missione_offerta", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("a_gruppo_id", sa.Integer), sa.Column("a_regno_id", sa.Integer))
elettore = sa.Table("seggio_elettore", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("gruppo_id", sa.Integer), sa.Column("elettore_regno_id", sa.Integer))

TITOLARE = ("(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR "
            "(stato = 'chiusa' AND pg_id IS NULL AND regno_id IS NULL)")
TITOLARE_PRIMA = ("(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR "
                  "(stato = 'chiusa' AND pg_id IS NULL AND gruppo_id IS NULL AND regno_id IS NULL)")
DESTINATARIO = "(a_pg_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1"
DESTINATARIO_PRIMA = "(a_pg_id IS NOT NULL) + (a_gruppo_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1"
UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"
ELEMENTI = ("missione_id", "obiettivo_id", "finale_id")


def _revisione(file: str):
    """Un'altra revisione, da file: la 0067 (`_voce`, `norm`, `_tipi_voce`), la 0068 (`_Ricostruita`)."""
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0070", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R68 = _revisione("0068_regni_risposte.py")


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _tipi_voce_ora(conn) -> list[str]:
    return re.findall(r"'([^']+)'", R67._tipi_ammessi(conn))


def _ck(b, tabella: str, nome: str, testo: str | None, togli: bool = True) -> None:
    if togli:
        b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
    if testo is not None:
        b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), testo)


# ---------------------------------------------------------------- il seme dei tipi

def semina_tipi(conn) -> dict[str, int]:
    """**I tipi di partenza** (D329): quelli che mancano nascono con i loro flag; quelli che ci sono (anche
    rinominati dal Master si riconoscono per nome) restano come sono. Ritorna {nome: id}."""
    ora = _ora()
    out = {}
    for nome, descr, flag in TIPI:
        vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == TIPO, voce.c.sottotipo == "",
                                                     voce.c.nome_norm == R67.norm(nome)))
        if vid is None:
            vid = R67._voce(conn, TIPO, nome, descr, ora)
            for f in flag:
                conn.execute(voce_flag.insert().values(voce_id=vid, flag=f, valore=None))
        out[nome] = vid
    return out


def _con_flag(conn, flag: str) -> list[int]:
    return list(conn.scalars(sa.select(voce_flag.c.voce_id).join(voce, voce.c.id == voce_flag.c.voce_id)
                             .where(voce.c.tipo == TIPO, voce_flag.c.flag == flag)))


# ---------------------------------------------------------------- le tabelle nuove

def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    fk, pk, uq, ck = R67._fk, R67._pk, R67._uq, R67._ck
    if "rango" not in t:
        n = "rango"
        op.create_table(n, R67._id(), sa.Column("regno_id", sa.Integer(), nullable=False),
                        sa.Column("nome", sa.String(length=80), nullable=False),
                        sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                        sa.Column("max_membri", sa.Integer(), nullable=True),
                        sa.Column("capo", sa.Boolean(), nullable=True),
                        sa.Column("seggio_id", sa.Integer(), nullable=True),
                        ck(n, "capo", "capo IS NULL OR capo = 1"), ck(n, "capo_uno", "capo IS NULL OR max_membri = 1"),
                        ck(n, "max_membri", "max_membri IS NULL OR max_membri >= 1"),
                        fk(n, "regno_id", "regno", "voce_id", "CASCADE"),
                        fk(n, "seggio_id", "seggio", ondelete="SET NULL"), pk(n),
                        uq(n, "regno_id", "nome"), uq(n, "regno_id", "capo"), sqlite_autoincrement=True)
        R67._indici(n, "regno_id", "seggio_id")
    if "appartenenza" not in t:
        n = "appartenenza"
        op.create_table(n, R67._id(), sa.Column("regno_id", sa.Integer(), nullable=False),
                        sa.Column("pg_id", sa.Integer(), nullable=True), sa.Column("npc_id", sa.Integer(), nullable=True),
                        sa.Column("creatura_id", sa.Integer(), nullable=True),
                        sa.Column("rango_id", sa.Integer(), nullable=True),
                        sa.Column("esclusiva_tipo_id", sa.Integer(), nullable=True),
                        sa.Column("entrato_at", sa.String(length=40), server_default="", nullable=False),
                        ck(n, "portatore", UN_PORTATORE),
                        fk(n, "regno_id", "regno", "voce_id", "CASCADE"),
                        fk(n, "pg_id", "characters", ondelete="CASCADE"), fk(n, "npc_id", "npcs", ondelete="CASCADE"),
                        fk(n, "creatura_id", "creatura_istanza", ondelete="CASCADE"),
                        fk(n, "rango_id", "rango", ondelete="SET NULL"), fk(n, "esclusiva_tipo_id", "voce"), pk(n),
                        uq(n, "regno_id", "pg_id"), uq(n, "regno_id", "npc_id"), uq(n, "regno_id", "creatura_id"),
                        uq(n, "pg_id", "esclusiva_tipo_id"), uq(n, "npc_id", "esclusiva_tipo_id"),
                        uq(n, "creatura_id", "esclusiva_tipo_id"), sqlite_autoincrement=True)
        R67._indici(n, "regno_id", "pg_id", "npc_id", "creatura_id", "rango_id")
    if "requisito_ingresso" not in t:
        n = "requisito_ingresso"
        op.create_table(n, R67._id(), sa.Column("regno_id", sa.Integer(), nullable=True),
                        sa.Column("tipo_id", sa.Integer(), nullable=True),
                        sa.Column("genere", sa.String(length=20), nullable=False),
                        sa.Column("voce_id", sa.Integer(), nullable=True),
                        sa.Column("livello", sa.Integer(), nullable=True),
                        ck(n, "proprietario", "(regno_id IS NOT NULL) + (tipo_id IS NOT NULL) = 1"),
                        ck(n, "genere", "genere IN ('cittadinanza', 'razza', 'livello', 'titolo', 'classe')"),
                        ck(n, "livello", "(genere = 'livello') = (livello IS NOT NULL)"),
                        ck(n, "voce", "(genere = 'livello') = (voce_id IS NULL)"),
                        ck(n, "livello_min", "livello IS NULL OR livello >= 1"),
                        fk(n, "regno_id", "regno", "voce_id", "CASCADE"), fk(n, "tipo_id", "voce", ondelete="CASCADE"),
                        fk(n, "voce_id", "voce", ondelete="CASCADE"), pk(n), sqlite_autoincrement=True)
        R67._indici(n, "regno_id", "tipo_id")


# ---------------------------------------------------------------- avanti

def _colonne_regno(conn, tipo_regno: int) -> None:
    colonne = _colonne(conn, "regno")
    if "tipo_id" in colonne:
        return
    with R68._Ricostruita(conn, "regno", autoincremento=False) as b:
        b.add_column(sa.Column("tipo_id", sa.Integer(), nullable=True))
        b.add_column(sa.Column("max_membri", sa.Integer(), nullable=True))
        b.add_column(sa.Column("esclusiva", sa.Boolean(), server_default="0", nullable=False))
    conn.execute(sa.update(regno).where(regno.c.tipo_id.is_(None)).values(tipo_id=tipo_regno))
    with R68._Ricostruita(conn, "regno", autoincremento=False) as b:
        b.alter_column("tipo_id", existing_type=sa.Integer(), nullable=False)
        b.create_foreign_key(b.f("fk_regno_tipo_id_voce"), "voce", ["tipo_id"], ["id"])
        b.create_index(b.f("ix_regno_tipo_id"), ["tipo_id"], unique=False)


def _nome_libero(conn, nome: str, gid: int) -> str:
    preso = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "regno", voce.c.sottotipo == "",
                                                   voce.c.nome_norm == R67.norm(nome)))
    return nome if preso is None else f"{nome} (gruppo {gid})"[:120]


def _gruppi_in_party(conn, party: int) -> dict[int, int]:
    """Ogni gruppo diventa un'organizzazione del tipo Party: {gruppo.id: voce.id}."""
    mappa = {}
    esclusivo = party in _con_flag(conn, "esclusiva")
    for g in conn.execute(sa.select(gruppo).order_by(gruppo.c.id)).all():
        ora = g.creato_at or _ora()
        nome = _nome_libero(conn, g.nome, g.id)
        vid = conn.execute(voce.insert().values(tipo="regno", sottotipo="", nome=nome, nome_norm=R67.norm(nome),
                                                descrizione=None, stato="definita", created_at=ora, updated_at=ora,
                                                version=1)).inserted_primary_key[0]
        conn.execute(regno.insert().values(voce_id=vid, tipo_id=party, opportunita="", baratto=False,
                                           esclusiva=False))
        mappa[g.id] = vid
        membri = conn.execute(sa.select(gruppo_membro).where(gruppo_membro.c.gruppo_id == g.id)
                              .order_by(gruppo_membro.c.id)).all()
        capo = None
        if any(m.capogruppo for m in membri):
            capo = conn.execute(rango.insert().values(regno_id=vid, nome=NOME_CAPO, ordine=100, max_membri=1,
                                                      capo=True)).inserted_primary_key[0]
        for m in membri:
            conn.execute(appartenenza.insert().values(regno_id=vid, pg_id=m.pg_id, npc_id=m.npc_id,
                                                      creatura_id=m.creatura_id,
                                                      rango_id=capo if m.capogruppo else None,
                                                      esclusiva_tipo_id=party if esclusivo else None,
                                                      entrato_at=m.entrato_at or ora))
        log.info("Gruppo «%s» (%s) diventato il party «%s» (%s), con %s membri.", g.nome, g.id, nome, vid, len(membri))
    return mappa


def _partecipazioni(conn, mappa: dict[int, int]) -> None:
    tab = "missione_partecipazione"
    if "gruppo_id" not in _colonne(conn, tab):
        return
    for gid, vid in mappa.items():  # in un colpo solo: il vincolo «un titolare» resta vero riga per riga
        conn.execute(sa.update(partecipazione).where(partecipazione.c.gruppo_id == gid)
                     .values(regno_id=vid, gruppo_id=None))
    with R68._Ricostruita(conn, tab) as b:
        _ck(b, tab, "titolare", TITOLARE)
        b.drop_index(b.f("ix_missione_partecipazione_gruppo_id"))
        b.drop_constraint(b.f("fk_missione_partecipazione_gruppo_id_gruppo"), type_="foreignkey")
        b.drop_column("gruppo_id")


def _offerte(conn, mappa: dict[int, int]) -> None:
    tab = "missione_offerta"
    if "a_gruppo_id" not in _colonne(conn, tab):
        return
    for gid, vid in mappa.items():
        conn.execute(sa.update(offerta).where(offerta.c.a_gruppo_id == gid).values(a_regno_id=vid, a_gruppo_id=None))
    with R68._Ricostruita(conn, tab) as b:
        _ck(b, tab, "destinatario", DESTINATARIO)
        b.drop_index(b.f("ix_missione_offerta_a_gruppo_id"))
        b.drop_constraint(b.f("fk_missione_offerta_a_gruppo_id_gruppo"), type_="foreignkey")
        b.drop_column("a_gruppo_id")


def _conoscenze(conn, mappa: dict[int, int]) -> None:
    tab = "missione_conoscenza"
    if not sa.inspect(conn).has_table(tab):  # rieseguita dopo la 0083 (D373: chi conosce sta nella visione)
        return
    colonne = _colonne(conn, tab)
    if "gruppo_id" not in colonne:
        return
    if "regno_id" not in colonne:
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "soggetto", None)
            b.add_column(sa.Column("regno_id", sa.Integer(), nullable=True))
    for gid, vid in mappa.items():
        conn.execute(sa.update(conoscenza).where(conoscenza.c.gruppo_id == gid).values(regno_id=vid, gruppo_id=None))
    with R68._Ricostruita(conn, tab) as b:
        for e in ELEMENTI:
            b.drop_constraint(b.f(f"uq_missione_conoscenza_gruppo_id_{e}"), type_="unique")
        b.drop_index(b.f("ix_missione_conoscenza_gruppo_id"))
        b.drop_constraint(b.f("fk_missione_conoscenza_gruppo_id_gruppo"), type_="foreignkey")
        b.drop_column("gruppo_id")
        _ck(b, tab, "soggetto", "(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1", togli=False)
        b.create_foreign_key(b.f("fk_missione_conoscenza_regno_id_regno"), "regno", ["regno_id"], ["voce_id"],
                             ondelete="CASCADE")
        b.create_index(b.f("ix_missione_conoscenza_regno_id"), ["regno_id"], unique=False)
        for e in ELEMENTI:
            b.create_unique_constraint(b.f(f"uq_missione_conoscenza_regno_id_{e}"), ["regno_id", e])


def _elettori(conn, mappa: dict[int, int]) -> None:
    tab = "seggio_elettore"
    colonne = _colonne(conn, tab)
    if "gruppo_id" not in colonne:
        return
    if "elettore_regno_id" not in colonne:
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "elettore", None)
            b.add_column(sa.Column("elettore_regno_id", sa.Integer(), nullable=True))
    for gid, vid in mappa.items():
        conn.execute(sa.update(elettore).where(elettore.c.gruppo_id == gid)
                     .values(elettore_regno_id=vid, gruppo_id=None))
    with R68._Ricostruita(conn, tab) as b:
        b.drop_constraint(b.f("uq_seggio_elettore_seggio_id_gruppo_id"), type_="unique")
        b.drop_index(b.f("ix_seggio_elettore_gruppo_id"))
        b.drop_constraint(b.f("fk_seggio_elettore_gruppo_id_gruppo"), type_="foreignkey")
        b.drop_column("gruppo_id")
        _ck(b, tab, "elettore", "(elettore_seggio_id IS NOT NULL) + (elettore_regno_id IS NOT NULL) = 1",
            togli=False)
        b.create_foreign_key(b.f("fk_seggio_elettore_elettore_regno_id_regno"), "regno", ["elettore_regno_id"],
                             ["voce_id"], ondelete="CASCADE")
        b.create_index(b.f("ix_seggio_elettore_elettore_regno_id"), ["elettore_regno_id"], unique=False)
        b.create_unique_constraint(b.f("uq_seggio_elettore_seggio_id_elettore_regno_id"),
                                   ["seggio_id", "elettore_regno_id"])


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "regno" not in t:
        return
    tipi = _tipi_voce_ora(conn)
    if TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    semi = semina_tipi(conn)
    _colonne_regno(conn, semi[REGNO])
    _crea_tabelle(conn)
    mappa = _gruppi_in_party(conn, semi[PARTY]) if "gruppo" in t else {}
    _partecipazioni(conn, mappa)
    _offerte(conn, mappa)
    _conoscenze(conn, mappa)
    _elettori(conn, mappa)
    if "gruppo_membro" in t:
        op.drop_index(op.f("ix_gruppo_membro_gruppo_id"), table_name="gruppo_membro")
        op.drop_table("gruppo_membro")
    if "gruppo" in t:
        op.drop_table("gruppo")


# ---------------------------------------------------------------- indietro

def _riferimenti(conn, verso: str, colonna: str):
    """[(tabella, colonna, nullable, ondelete)] di ogni foreign key che indica `verso.colonna`."""
    out = []
    insp = sa.inspect(conn)
    for tab in insp.get_table_names():
        nulli = {c["name"]: c["nullable"] for c in insp.get_columns(tab)}
        for f in insp.get_foreign_keys(tab):
            if f["referred_table"] == verso and f["referred_columns"] == [colonna]:
                out.append((tab, f["constrained_columns"][0], nulli[f["constrained_columns"][0]],
                            (f.get("options") or {}).get("ondelete")))
    return out


def _togli_voci(conn, ids: list[int], cosa: str) -> None:
    """Le voci e le righe di regno di queste organizzazioni (o tipi) se ne vanno, con ciò che le indicava: le chiavi
    esterne sono spente durante la migrazione, quindi si fa qui ciò che farebbe il database (SET NULL o via)."""
    if not ids:
        return
    md2 = sa.MetaData()
    for verso, col in (("regno", "voce_id"), ("voce", "id")):
        for tab, c, nullable, ondelete in _riferimenti(conn, verso, col):
            if (tab, c) in (("regno", "voce_id"),):
                continue
            t = sa.Table(tab, md2, autoload_with=conn, extend_existing=True)
            q = t.c[c].in_(ids)
            if nullable and (ondelete or "").upper() == "SET NULL":
                n = conn.execute(sa.update(t).where(q).values({c: None})).rowcount
            else:
                n = conn.execute(sa.delete(t).where(q)).rowcount
            if n:
                log.warning("Revisione 0070 indietro: %s righe di %s.%s su %s tolte o svuotate.", n, tab, c, cosa)
    conn.execute(sa.delete(regno).where(regno.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "regno" not in t or "tipo_id" not in _colonne(conn, "regno"):
        return
    insieme, citt = set(_con_flag(conn, "viaggiano_insieme")), set(_con_flag(conn, "cittadinanza"))
    orgs = conn.execute(sa.select(regno.c.voce_id, regno.c.tipo_id, voce.c.nome, voce.c.created_at)
                        .join(voce, voce.c.id == regno.c.voce_id).order_by(regno.c.voce_id)).all()
    party = [o for o in orgs if o.tipo_id in insieme and o.tipo_id not in citt]
    altre = [o.voce_id for o in orgs if o.tipo_id not in insieme and o.tipo_id not in citt]
    # i gruppi tornano
    if "gruppo" not in t:
        n = "gruppo"
        op.create_table(n, sa.Column("id", sa.Integer(), nullable=False),
                        sa.Column("nome", sa.String(length=80), nullable=False),
                        sa.Column("creato_at", sa.String(length=40), server_default="", nullable=False),
                        sa.PrimaryKeyConstraint("id"), sqlite_autoincrement=True)
        n = "gruppo_membro"
        op.create_table(n, sa.Column("id", sa.Integer(), nullable=False),
                        sa.Column("gruppo_id", sa.Integer(), nullable=False),
                        sa.Column("pg_id", sa.Integer(), nullable=True), sa.Column("npc_id", sa.Integer(), nullable=True),
                        sa.Column("creatura_id", sa.Integer(), nullable=True),
                        sa.Column("entrato_at", sa.String(length=40), server_default="", nullable=False),
                        sa.Column("capogruppo", sa.Boolean(), nullable=True),
                        R67._ck(n, "portatore", UN_PORTATORE),
                        R67._ck(n, "capogruppo", "capogruppo IS NULL OR capogruppo = 1"),
                        R67._fk(n, "gruppo_id", "gruppo", ondelete="CASCADE"),
                        R67._fk(n, "pg_id", "characters", ondelete="CASCADE"),
                        R67._fk(n, "npc_id", "npcs", ondelete="CASCADE"),
                        R67._fk(n, "creatura_id", "creatura_istanza", ondelete="CASCADE"),
                        sa.PrimaryKeyConstraint("id"),
                        R67._uq(n, "pg_id"), R67._uq(n, "npc_id"), R67._uq(n, "creatura_id"),
                        R67._uq(n, "gruppo_id", "capogruppo"), sqlite_autoincrement=True)
        op.create_index(op.f("ix_gruppo_membro_gruppo_id"), n, ["gruppo_id"], unique=False)
    mappa: dict[int, int] = {}
    visti: set[tuple] = set()
    capi = {r.id for r in conn.execute(sa.select(rango.c.id).where(rango.c.capo.is_(True)))}
    for o in party:
        gid = conn.execute(gruppo.insert().values(nome=o.nome[:80], creato_at=o.created_at or "")
                           ).inserted_primary_key[0]
        mappa[o.voce_id] = gid
        for a in conn.execute(sa.select(appartenenza).where(appartenenza.c.regno_id == o.voce_id)
                              .order_by(appartenenza.c.id)).all():
            k = (a.pg_id, a.npc_id, a.creatura_id)
            if k in visti:
                log.warning("Revisione 0070 indietro: %s era in più party; resta nel primo, non in «%s».", k, o.nome)
                continue
            visti.add(k)
            conn.execute(gruppo_membro.insert().values(gruppo_id=gid, pg_id=a.pg_id, npc_id=a.npc_id,
                                                       creatura_id=a.creatura_id, entrato_at=a.entrato_at,
                                                       capogruppo=True if a.rango_id in capi else None))
    regni_veri = {o.voce_id for o in orgs if o.tipo_id in citt}
    # le partecipazioni: i party tornano nella colonna del gruppo; le altre organizzazioni si perdono
    tab = "missione_partecipazione"
    if "gruppo_id" not in _colonne(conn, tab):
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "titolare", None)
            b.add_column(sa.Column("gruppo_id", sa.Integer(), nullable=True))
        for vid, gid in mappa.items():
            conn.execute(sa.update(partecipazione).where(partecipazione.c.regno_id == vid)
                         .values(gruppo_id=gid, regno_id=None))
        persi = [r for r in conn.execute(sa.select(partecipazione.c.id, partecipazione.c.stato)
                                         .where(partecipazione.c.regno_id.is_not(None),
                                                partecipazione.c.regno_id.not_in(regni_veri or [-1]))).all()]
        if persi:
            log.warning("Revisione 0070 indietro: %s partecipazioni di organizzazioni che non sono né regni né "
                        "party restano senza titolare (le aperte si chiudono).", len(persi))
            conn.execute(sa.update(partecipazione).where(partecipazione.c.id.in_([r.id for r in persi]))
                         .values(regno_id=None, stato="chiusa"))
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "titolare", TITOLARE_PRIMA, togli=False)
            b.create_foreign_key(b.f("fk_missione_partecipazione_gruppo_id_gruppo"), "gruppo", ["gruppo_id"],
                                 ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_missione_partecipazione_gruppo_id"), ["gruppo_id"], unique=False)
    tab = "missione_offerta"
    if "a_gruppo_id" not in _colonne(conn, tab):
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "destinatario", None)
            b.add_column(sa.Column("a_gruppo_id", sa.Integer(), nullable=True))
        for vid, gid in mappa.items():
            conn.execute(sa.update(offerta).where(offerta.c.a_regno_id == vid).values(a_gruppo_id=gid, a_regno_id=None))
        n = conn.execute(sa.delete(offerta).where(offerta.c.a_regno_id.is_not(None),
                                                  offerta.c.a_regno_id.not_in(regni_veri or [-1]))).rowcount
        if n:
            log.warning("Revisione 0070 indietro: %s offerte ad associazioni tolte.", n)
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "destinatario", DESTINATARIO_PRIMA, togli=False)
            b.create_foreign_key(b.f("fk_missione_offerta_a_gruppo_id_gruppo"), "gruppo", ["a_gruppo_id"], ["id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_missione_offerta_a_gruppo_id"), ["a_gruppo_id"], unique=False)
    tab = "missione_conoscenza"
    if "regno_id" in _colonne(conn, tab):
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "soggetto", None)
            b.add_column(sa.Column("gruppo_id", sa.Integer(), nullable=True))
        for vid, gid in mappa.items():
            conn.execute(sa.update(conoscenza).where(conoscenza.c.regno_id == vid).values(gruppo_id=gid, regno_id=None))
        n = conn.execute(sa.delete(conoscenza).where(conoscenza.c.regno_id.is_not(None))).rowcount
        if n:
            log.warning("Revisione 0070 indietro: %s righe di conoscenza di regni o associazioni tolte.", n)
        with R68._Ricostruita(conn, tab) as b:
            for e in ELEMENTI:
                b.drop_constraint(b.f(f"uq_missione_conoscenza_regno_id_{e}"), type_="unique")
            b.drop_index(b.f("ix_missione_conoscenza_regno_id"))
            b.drop_constraint(b.f("fk_missione_conoscenza_regno_id_regno"), type_="foreignkey")
            b.drop_column("regno_id")
            _ck(b, tab, "soggetto", "(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1", togli=False)
            b.create_foreign_key(b.f("fk_missione_conoscenza_gruppo_id_gruppo"), "gruppo", ["gruppo_id"], ["id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_missione_conoscenza_gruppo_id"), ["gruppo_id"], unique=False)
            for e in ELEMENTI:
                b.create_unique_constraint(b.f(f"uq_missione_conoscenza_gruppo_id_{e}"), ["gruppo_id", e])
    tab = "seggio_elettore"
    if "elettore_regno_id" in _colonne(conn, tab):
        with R68._Ricostruita(conn, tab) as b:
            _ck(b, tab, "elettore", None)
            b.add_column(sa.Column("gruppo_id", sa.Integer(), nullable=True))
        for vid, gid in mappa.items():
            conn.execute(sa.update(elettore).where(elettore.c.elettore_regno_id == vid)
                         .values(gruppo_id=gid, elettore_regno_id=None))
        n = conn.execute(sa.delete(elettore).where(elettore.c.elettore_regno_id.is_not(None))).rowcount
        if n:
            log.warning("Revisione 0070 indietro: %s elettori che erano regni o associazioni tolti.", n)
        with R68._Ricostruita(conn, tab) as b:
            b.drop_constraint(b.f("uq_seggio_elettore_seggio_id_elettore_regno_id"), type_="unique")
            b.drop_index(b.f("ix_seggio_elettore_elettore_regno_id"))
            b.drop_constraint(b.f("fk_seggio_elettore_elettore_regno_id_regno"), type_="foreignkey")
            b.drop_column("elettore_regno_id")
            _ck(b, tab, "elettore", "(elettore_seggio_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1", togli=False)
            b.create_foreign_key(b.f("fk_seggio_elettore_gruppo_id_gruppo"), "gruppo", ["gruppo_id"], ["id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_seggio_elettore_gruppo_id"), ["gruppo_id"], unique=False)
            b.create_unique_constraint(b.f("uq_seggio_elettore_seggio_id_gruppo_id"), ["seggio_id", "gruppo_id"])
    # membri, ranghi e requisiti se ne vanno; poi le organizzazioni che non sono regni, poi i tipi
    for n, indici in (("requisito_ingresso", ("regno_id", "tipo_id")),
                      ("appartenenza", ("regno_id", "pg_id", "npc_id", "creatura_id", "rango_id")),
                      ("rango", ("regno_id", "seggio_id"))):
        if n in _tabelle(conn):
            for c in indici:
                op.drop_index(op.f(f"ix_{n}_{c}"), table_name=n)
            op.drop_table(n)
    if altre:
        log.warning("Revisione 0070 indietro: %s organizzazioni che non sono né regni né party tolte.", len(altre))
    _togli_voci(conn, altre + list(mappa), "organizzazioni tornate gruppi o tolte")
    with R68._Ricostruita(conn, "regno", autoincremento=False) as b:
        b.drop_index(b.f("ix_regno_tipo_id"))
        b.drop_constraint(b.f("fk_regno_tipo_id_voce"), type_="foreignkey")
        b.drop_column("tipo_id")
        b.drop_column("max_membri")
        b.drop_column("esclusiva")
    tipi_org = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO)))
    if tipi_org:
        conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(tipi_org)))
        _togli_voci(conn, tipi_org, "tipi di organizzazione")
    tipi = _tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
