"""D127, D128: nessun danno senza tipo (docs/migrazione/D127_D130.md).

Revisione 0044 (precedente: 0042; all'unione: '0043'). Nessuna tabella nuova, nessuna colonna nuova: il tipo di un
danno a turno o di un danno riflesso sta dove stava già (`status.tipo_danno_*` per uno status, `abilita_dato` per una
passiva, D121).
- **Valore di partenza** (D128): lo status di base del danno riflesso, cioè la prima definizione senza genitore che
  ha il flag `riflesso` (quella che il motore applica da solo per l'operazione «Danno riflesso»; sui dati veri
  «Spine», id 63), se non dichiara un tipo di danno né suo né ereditato, riceve il tipo di partenza `fisico`, lo stesso
  che il seed dell'app scrive in un DB nuovo (`status.SEED_AGGIUNTE`). Riconosciuto dal flag, mai dal nome. Il Master
  lo cambia dall'editor.
- **Elenca** (D127, come D121 «Migrazione»): gli altri status che infliggono danno (danno a turno, danno riflesso,
  propri o ereditati) senza un tipo, e le abilità passive con quei comportamenti senza il loro dato. Non si completano:
  il registro li nomina, e da questa revisione il programma non li fa agire. Sui dati veri: nessuno.

Idempotente: il valore di partenza si scrive solo dove il tipo manca. Tornando indietro il tipo di partenza si toglie
solo se è ancora quello scritto qui (il programma di prima toglieva vita senza tipo); l'elenco non cambia nulla.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0044'
down_revision = '0042'  # all'unione: '0043'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# I comportamenti che infliggono danno (app.tipi_danno.FLAG_DANNO): contratto provato da un test
FLAG_DANNO = ("tick_danno", "riflesso")
FLAG_BASE = "riflesso"
TIPO_DI_PARTENZA = "fisico"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("tipo_danno_sistema", sa.String), sa.Column("tipo_danno_voce_id", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _status(conn) -> tuple[dict, dict, dict, dict]:
    """(righe per id, genitori per id, flag propri per id, nomi per id) degli status."""
    righe = {r.voce_id: r for r in conn.execute(sa.select(status.c.voce_id, status.c.parent_id,
                                                          status.c.tipo_danno_sistema, status.c.tipo_danno_voce_id))}
    genitori = {i: ([r.parent_id] if r.parent_id is not None else []) for i, r in righe.items()}
    if "status_genitore" in _tabelle(conn):  # D122: i genitori in più
        sg = sa.Table("status_genitore", sa.MetaData(), sa.Column("status_id", sa.Integer),
                      sa.Column("genitore_id", sa.Integer))
        for s, g in conn.execute(sa.select(sg.c.status_id, sg.c.genitore_id).order_by(sg.c.status_id)):
            if s in genitori and g not in genitori[s]:
                genitori[s].append(g)
    flags: dict[int, set] = {}
    for i, f in conn.execute(sa.select(voce_flag.c.voce_id, voce_flag.c.flag)
                             .where(voce_flag.c.voce_id.in_(list(righe) or [-1]))):
        flags.setdefault(i, set()).add(f)
    nomi = dict(conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.id.in_(list(righe) or [-1]))).all())
    return righe, genitori, flags, nomi


def _antenati(genitori: dict, sid: int) -> list[int]:
    """Lo status e i suoi antenati, il più vicino prima (in ampiezza, ognuno una volta)."""
    out, coda = [], [sid]
    while coda:
        x = coda.pop(0)
        if x in out or x not in genitori:
            continue
        out.append(x)
        coda += genitori[x]
    return out


def _con_tipo(righe: dict, catena: list[int]) -> bool:
    return any(righe[i].tipo_danno_sistema is not None or righe[i].tipo_danno_voce_id is not None for i in catena)


def di_base(conn) -> int | None:
    """Lo status di base del danno riflesso: la prima definizione senza genitore con il flag `riflesso`."""
    righe, genitori, flags, _ = _status(conn)
    return next((i for i in sorted(righe) if not genitori[i] and FLAG_BASE in flags.get(i, ())), None)


def elenca(conn) -> list[tuple[str, int, str, str]]:
    """Ciò che infligge danno senza un tipo: [(«status» o «abilità», id, nome, comportamento)]."""
    righe, genitori, flags, nomi = _status(conn)
    out = []
    for i in sorted(righe):
        catena = _antenati(genitori, i)
        if _con_tipo(righe, catena):
            continue
        for f in FLAG_DANNO:
            if any(f in flags.get(a, ()) for a in catena):
                out.append(("status", i, nomi.get(i, ""), f))
    passive = conn.execute(sa.select(voce.c.id, voce.c.nome, voce_flag.c.flag)
                           .join(voce_flag, voce_flag.c.voce_id == voce.c.id)
                           .join(abilita, abilita.c.voce_id == voce.c.id)
                           .where(voce_flag.c.flag.in_(FLAG_DANNO)).order_by(voce.c.id, voce_flag.c.flag)).all()
    if passive:
        dato = sa.Table("abilita_dato", sa.MetaData(), sa.Column("abilita_id", sa.Integer),
                        sa.Column("comportamento", sa.String))
        con = set(conn.execute(sa.select(dato.c.abilita_id, dato.c.comportamento)).all()) \
            if "abilita_dato" in _tabelle(conn) else set()
        out += [("abilità", i, n, f) for i, n, f in passive if (i, f) not in con]
    return out


def upgrade() -> None:
    conn = op.get_bind()
    base = di_base(conn)
    if base is not None:
        righe, genitori, _, nomi = _status(conn)
        if not _con_tipo(righe, _antenati(genitori, base)):
            conn.execute(status.update().where(status.c.voce_id == base).values(tipo_danno_sistema=TIPO_DI_PARTENZA))
            log.warning("Danno riflesso (D128): «%s» (id %s), lo status di base, ha ora il tipo di partenza «%s». "
                        "Si cambia dall'editor degli status.", nomi.get(base, ""), base, TIPO_DI_PARTENZA)
    senza = elenca(conn)
    if senza:
        log.warning("Danni senza tipo (D127): %s. Non agiscono finché non scegli il tipo dall'editor:", len(senza))
        for dove, i, n, f in senza:
            log.warning(" - %s «%s» (id %s): %s", dove, n, i, f)


def downgrade() -> None:
    conn = op.get_bind()
    base = di_base(conn)
    if base is not None:
        conn.execute(status.update().where(status.c.voce_id == base, status.c.tipo_danno_sistema == TIPO_DI_PARTENZA,
                                           status.c.tipo_danno_voce_id.is_(None)).values(tipo_danno_sistema=None))
