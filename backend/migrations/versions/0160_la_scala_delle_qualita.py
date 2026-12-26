"""La scala delle qualità in sei gradini, che comincia sotto zero (D687; D687-T).

Revisione 0160 (precedente: 0159).
- **`qualita`**: i punti minimi possono stare sotto zero (il CHECK si toglie): sotto il gradino più basso ci si rompe.
- **La scala di partenza**: Scadente (da -2), Povero (da 0, nuovo), Base, Buono, Eccelso, Capolavoro. Cambia **solo ciò
  che è ancora com'era nato**: un gradino che il Master ha rinominato o ritoccato resta suo. Le opere già fatte indicano
  la qualità per id, e prendono il nome nuovo.
- **`regola`**: `lavoro_perso_a` si toglie. Quando un pezzo è perso lo dice la scala.

Idempotente. All'indietro tornano i cinque gradini, i nomi e i numeri di prima; una promessa «Povero» diventa «Scadente».

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0160'
down_revision = '0159'
branch_labels = None
depends_on = None

# (nome, punti minimi, moltiplicatore) prima e dopo
CAMBI = ((("Scadente", None, 0.8), ("Scadente", -2, 0.6)), (("Buona", 6, 1.1), ("Buono", 6, 1.1)),
         (("Eccellente", 9, 1.25), ("Eccelso", 9, 1.25)))
POVERO = ("Povero", 0, 0.8)
CK = "ck_qualita_punti_minimi"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("stato", sa.String), sa.Column("created_at", sa.DateTime), sa.Column("updated_at", sa.DateTime))
qualita = sa.Table("qualita", md, sa.Column("voce_id", sa.Integer), sa.Column("ordine", sa.Integer),
                   sa.Column("punti_minimi", sa.Float), sa.Column("moltiplicatore", sa.Float))
opera_pezzo = sa.Table("opera_pezzo", md, sa.Column("qualita_id", sa.Integer))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String), sa.Column("valore", sa.Float))
DELLA_VOCE = tuple(sa.Table(t, md, sa.Column("voce_id", sa.Integer))
                   for t in ("voce_alias", "voce_flag", "voce_etichetta"))


def _ha_ck(conn) -> bool:
    return any(c.get("name") == CK for c in sa.inspect(conn).get_check_constraints("qualita"))


def _scala(conn) -> list:
    return conn.execute(sa.select(voce.c.id, voce.c.nome, qualita.c.ordine, qualita.c.punti_minimi, qualita.c.moltiplicatore)
                        .join(qualita, qualita.c.voce_id == voce.c.id).order_by(qualita.c.ordine, voce.c.id)).all()


def _cambia(conn, da: tuple, a: tuple) -> int | None:
    """Il gradino uguale a `da` diventa `a`; ritorna il suo id. Un nome già preso da un altro gradino non si tocca."""
    scala = _scala(conn)
    r = next((x for x in scala if (x.nome, x.punti_minimi, x.moltiplicatore) == da), None)
    if r is None or (a[0] != da[0] and any(x.nome.lower() == a[0].lower() for x in scala)):
        return None
    conn.execute(sa.update(voce).where(voce.c.id == r.id).values(nome=a[0], nome_norm=a[0].lower()))
    conn.execute(sa.update(qualita).where(qualita.c.voce_id == r.id).values(punti_minimi=a[1], moltiplicatore=a[2]))
    return r.id


def upgrade() -> None:
    conn = op.get_bind()
    if _ha_ck(conn):
        with op.batch_alter_table("qualita", schema=None) as b:
            b.drop_constraint(b.f(CK), type_="check")
    conn.execute(sa.delete(regola).where(regola.c.chiave == "lavoro_perso_a"))
    fatti = [_cambia(conn, da, a) for da, a in CAMBI]
    scala = _scala(conn)
    if fatti[0] is None or any(r.nome.lower() == "povero" for r in scala):
        return
    sotto = next(r.ordine for r in scala if r.id == fatti[0])
    conn.execute(sa.update(qualita).where(qualita.c.ordine > sotto).values(ordine=qualita.c.ordine + 1))
    ora = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    vid = conn.execute(sa.insert(voce).values(
        tipo="qualita", sottotipo="", nome=POVERO[0], nome_norm=POVERO[0].lower(), stato="definita", created_at=ora,
        updated_at=ora)).inserted_primary_key[0]
    conn.execute(sa.insert(qualita).values(voce_id=vid, ordine=sotto + 1, punti_minimi=POVERO[1], moltiplicatore=POVERO[2]))


def downgrade() -> None:
    conn = op.get_bind()
    fatti = [_cambia(conn, a, da) for da, a in CAMBI]
    povero = next((r for r in _scala(conn) if (r.nome, r.punti_minimi, r.moltiplicatore) == POVERO), None)
    if povero is not None and fatti[0] is not None:
        conn.execute(sa.update(opera_pezzo).where(opera_pezzo.c.qualita_id == povero.id).values(qualita_id=fatti[0]))
        for t in (*DELLA_VOCE, qualita):
            conn.execute(sa.delete(t).where(t.c.voce_id == povero.id))
        conn.execute(sa.delete(voce).where(voce.c.id == povero.id))
        conn.execute(sa.update(qualita).where(qualita.c.ordine > povero.ordine).values(ordine=qualita.c.ordine - 1))
    # un gradino del Master sotto zero non sta nel vincolo di prima
    conn.execute(sa.update(qualita).where(qualita.c.punti_minimi < 0).values(punti_minimi=None))
    if not _ha_ck(conn):
        with op.batch_alter_table("qualita", schema=None) as b:
            b.create_check_constraint(b.f(CK), "punti_minimi IS NULL OR punti_minimi >= 0")
