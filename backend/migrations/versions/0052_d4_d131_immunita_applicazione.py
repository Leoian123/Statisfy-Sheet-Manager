"""Pacchetto A del motore: l'immunità a uno status (D4, D41) e una sola forma di applicazione (D4, D131).

Revisione 0052 (precedente: 0051).
- **Espandi** (D4, D41, D121): `abilita_dato.status_id`, il dato del comportamento «immunità» di un'abilità passiva:
  uno status del catalogo per id (foreign key verso `status`). Il CHECK `un_dato` conta anche lui: esattamente uno
  dei sei.
- **Converti** (D131): nelle meccaniche salvate (`abilita.mech`, `particolarita.mech`) ogni effetto «applica status»
  scritto nella forma di prima (status, stack, turni, «finché lo mantiene», intensità sull'azione, probabilità
  sull'effetto) diventa la forma comune di ogni applicazione: `azione.applicazione` = {status_id, durata_s, perenne,
  finche_origine, stack, valore, probabilita}. Lo status `voce:<id>` diventa l'id. Turni N → `durata_s` = N × 6;
  turni 0 (finché non viene rimosso) → `perenne`; la probabilità dell'effetto passa nell'applicazione e l'effetto
  resta al 100%. Il comportamento resta lo stesso.

Idempotente: la colonna si aggiunge solo se manca; un effetto già nella forma comune non si tocca.

Tornando indietro: le applicazioni tornano nella forma di prima (una durata in secondi diventa i turni, per eccesso;
«perenne» e la durata vuota diventano 0 turni, cioè finché non viene rimosso: il registro dice quante applicazioni
avevano la durata vuota, che il programma di prima non conosce). Le righe di `abilita_dato` con uno status e il
flag `immunita` delle abilità si tolgono, con il registro (il programma di prima non conosce l'immunità), poi la
colonna.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import copy
import logging
import math

from alembic import op
import sqlalchemy as sa


revision = '0052'
down_revision = '0051'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TURNO_SECONDI = 6  # app/rules.py: un turno vale 6 secondi (D15)
UN_DATO_PRIMA = ("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
                 "+ (statistica_id IS NOT NULL) + (derivata IS NOT NULL) = 1")
UN_DATO = UN_DATO_PRIMA[:-4] + " + (status_id IS NOT NULL) = 1"
PREFISSO = "voce:"
IMMUNITA = "immunita"  # app/catalogo.py: il comportamento «immunità» di un'abilità passiva
# le tabelle con una meccanica salvata (JSON)
CON_MECH = (("abilita", "voce_id"), ("particolarita", "id"))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ricrea(conn, tabella: str, fai) -> None:
    prima = sa.Table(tabella, sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table(tabella, schema=None, copy_from=prima, recreate="always") as batch_op:
        fai(batch_op)


def _effetti(m: dict):
    """Ogni effetto di una meccanica (dict), figli, interazioni e rider compresi."""
    def giu(effs):
        for e in effs or []:
            if isinstance(e, dict):
                yield e
                yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if isinstance(i, dict) and i.get("effetto")])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if isinstance(r, dict) and r.get("effetto")])


def _id_status(rif):
    t = str(rif or "")
    return int(t[len(PREFISSO):]) if t.startswith(PREFISSO) and t[len(PREFISSO):].isdigit() else (rif or "")


def avanti(m: dict) -> tuple[dict, int]:
    """La meccanica con ogni «applica status» nella forma comune (D131), e quanti effetti ha convertito."""
    m = copy.deepcopy(m)
    n = 0
    for e in _effetti(m):
        az = e.get("azione")
        if not isinstance(az, dict) or az.get("op") != "status_applica" or "applicazione" in az:
            continue
        turni = az.get("turni") or 0
        ap = {"durata_s": None, "perenne": False, "stack": int(az.get("stack") or 1),
              "valore": float(az.get("valore") or 0), "status_id": _id_status(az.get("status")),
              "finche_origine": False, "probabilita": 100.0}
        if az.get("finche_origine"):
            ap["finche_origine"] = True
        elif turni > 0:
            ap["durata_s"] = int(turni) * TURNO_SECONDI
        else:
            ap["perenne"] = True
        p = e.get("probabilita")
        if isinstance(p, (int, float)) and 0 < p < 100:
            ap["probabilita"] = float(p)
            e["probabilita"] = 100.0
        for k, vuoto in (("status", ""), ("stack", 1), ("turni", 0), ("valore", 0.0)):
            if k in az:
                az[k] = vuoto
        az.pop("finche_origine", None)
        az["applicazione"] = ap
        n += 1
    return m, n


def indietro(m: dict) -> tuple[dict, int, int]:
    """La meccanica con ogni applicazione nella forma di prima; (meccanica, convertiti, con la durata vuota)."""
    m = copy.deepcopy(m)
    n = vuote = 0
    for e in _effetti(m):
        az = e.get("azione")
        if not isinstance(az, dict) or not isinstance(az.get("applicazione"), dict):
            continue
        ap = az.pop("applicazione")
        sid = ap.get("status_id")
        az["status"] = f"{PREFISSO}{sid}" if isinstance(sid, int) and not isinstance(sid, bool) else str(sid or "")
        az["stack"] = int(ap.get("stack") or 1)
        az["valore"] = float(ap.get("valore") or 0)
        if ap.get("finche_origine"):
            az["finche_origine"] = True
            az["turni"] = 0
        elif ap.get("durata_s"):
            az["turni"] = min(99, max(1, math.ceil(int(ap["durata_s"]) / TURNO_SECONDI)))
        else:
            az["turni"] = 0
            vuote += 0 if ap.get("perenne") else 1
        p = ap.get("probabilita")
        if isinstance(p, (int, float)) and p < 100:
            e["probabilita"] = float(p)
        n += 1
    return m, n, vuote


def _converti(conn, verso) -> tuple[int, int]:
    """Applica `verso` alle meccaniche salvate; ritorna (effetti convertiti, applicazioni con la durata vuota)."""
    tot = vuote = 0
    for tabella, chiave in CON_MECH:
        if tabella not in _tabelle(conn) or "mech" not in _colonne(conn, tabella):
            continue
        t = sa.Table(tabella, sa.MetaData(), sa.Column(chiave, sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
        for pk, mech in conn.execute(sa.select(t.c[chiave], t.c.mech)).all():
            if not isinstance(mech, dict):
                continue
            nuovo, n, *v = verso(mech)
            if n:
                conn.execute(sa.update(t).where(t.c[chiave] == pk).values(mech=nuovo))
                tot += n
                vuote += v[0] if v else 0
    return tot, vuote


def upgrade() -> None:
    conn = op.get_bind()
    if "abilita_dato" in _tabelle(conn) and "status_id" not in _colonne(conn, "abilita_dato"):
        def fai(b):
            b.add_column(sa.Column("status_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_abilita_dato_status_id_status"), "status", ["status_id"], ["voce_id"])
            b.drop_constraint(b.f("ck_abilita_dato_un_dato"), type_="check")
            b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO)
        _ricrea(conn, "abilita_dato", fai)
    n, _ = _converti(conn, avanti)
    if n:
        log.info("D131 (0052): %s effetti «applica status» nella forma comune di ogni applicazione.", n)


def downgrade() -> None:
    conn = op.get_bind()
    n, vuote = _converti(conn, indietro)
    if n:
        log.info("D131 (0052): %s applicazioni tornano nella forma di prima.", n)
    if vuote:
        log.warning("D131 (0052): %s applicazioni avevano la durata vuota (quella suggerita dallo status): nel "
                    "programma di prima durano finché non vengono rimosse.", vuote)
    if "abilita_dato" in _tabelle(conn) and "status_id" in _colonne(conn, "abilita_dato"):
        t = sa.Table("abilita_dato", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                     sa.Column("status_id", sa.Integer))
        righe = conn.scalar(sa.select(sa.func.count()).select_from(t).where(t.c.status_id.is_not(None))) or 0
        if righe:
            log.warning("D4, D41 (0052): %s righe del dato «immunità» tolte (il programma di prima non conosce "
                        "l'immunità a uno status).", righe)
            conn.execute(sa.delete(t).where(t.c.status_id.is_not(None)))
        flag = sa.Table("voce_flag", sa.MetaData(), sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String))
        con = conn.scalar(sa.select(sa.func.count()).select_from(flag).where(flag.c.flag == IMMUNITA)) or 0
        if con:
            log.warning("D4, D41 (0052): %s abilità perdono il comportamento «immunità».", con)
            conn.execute(sa.delete(flag).where(flag.c.flag == IMMUNITA))

        def fai(b):
            b.drop_constraint(b.f("ck_abilita_dato_un_dato"), type_="check")
            b.drop_constraint(b.f("fk_abilita_dato_status_id_status"), type_="foreignkey")
            b.drop_column("status_id")
            b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO_PRIMA)
        _ricrea(conn, "abilita_dato", fai)
