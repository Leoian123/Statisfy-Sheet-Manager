"""I gruppi non più validi si tolgono (D339; scelta tecnica 4290).

Revisione 0072 (precedente: 0071).
- La 0071 ha lasciato nelle alleanze del profilo (`profile.alleanze`) ciò che non sapeva collegare: «Reputazione (da
  collegare): …» e «Gilda (da collegare): …». L'autore ha dichiarato **non più validi** due gruppi scritti a mano sulle
  schede, «Lanterne di Valeria» e «Gilda dei Conciatori» (`SCARTATE`): le loro righe si tolgono. Le altre annotazioni
  restano (l'Eclissi, scritta «Eclipse», è una gilda vera: allegati/eclissi.md).

Idempotente: tocca solo le righe che ci sono ancora. Tornando indietro non c'è nulla da rimettere (il gruppo non vale
più): il passo indietro non fa niente.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0072'
down_revision = '0071'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

SCARTATE = ("Lanterne di Valeria", "Gilda dei Conciatori")
PREFISSI = ("Reputazione (da collegare): ", "Gilda (da collegare): ")  # gli stessi della 0071

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("profile", sa.JSON))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0072", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")


def _json(x, vuoto):
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except ValueError:
            return vuoto
    return x if isinstance(x, type(vuoto)) else vuoto


def scartata(riga: str) -> bool:
    """Una riga delle alleanze che annota un gruppo non più valido (il nome viene prima di « — »)."""
    for p in PREFISSI:
        if riga.startswith(p):
            nome = riga[len(p):].split(" — ")[0]
            return R67.norm(nome) in {R67.norm(x) for x in SCARTATE}
    return False


def upgrade() -> None:
    conn = op.get_bind()
    if "characters" not in sa.inspect(conn).get_table_names():
        return
    tolte = 0
    for c in conn.execute(sa.select(characters.c.id, characters.c.name, characters.c.profile)).all():
        profilo = _json(c.profile, {})
        righe = str(profilo.get("alleanze") or "").splitlines()
        restano = [r for r in righe if not scartata(r)]
        if len(restano) == len(righe):
            continue
        tolte += len(righe) - len(restano)
        nuovo = {**profilo, "alleanze": "\n".join(restano)}
        if not restano:
            nuovo.pop("alleanze")
        conn.execute(sa.update(characters).where(characters.c.id == c.id).values(profile=nuovo))
        log.info("Revisione 0072: tolte da %s le annotazioni dei gruppi non più validi (D339).", c.name)
    log.info("Revisione 0072: %s annotazioni di gruppi non più validi tolte (D339).", tolte)


def downgrade() -> None:
    pass
