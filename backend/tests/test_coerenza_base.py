"""La base di progetto è coerente (D550): nessun rimando rotto fuori dai documenti di storia.

Lo strumento è `scripts/coerenza_base.py`, lo stesso che usa la skill /rime. Se questo test fallisce, l'elenco dice
dove: `python -m scripts.coerenza_base --tutto`.
"""
from scripts import coerenza_base


def test_nessun_rimando_rotto():
    rotti = [r for r in coerenza_base.controlla() if r.livello == "rotto"]
    assert rotti == [], "\n".join(f"{r.categoria} {r.dove} {r.cosa}" for r in rotti[:30])


def test_le_scelte_hanno_un_numero_solo():
    doppie = {n: d for n, d in coerenza_base.scelte_registrate().items() if len(d) > 1}
    assert doppie == {}


def test_il_claude_md_sta_nel_budget():
    righe = coerenza_base.CLAUDE_MD.read_text(encoding="utf-8").count("\n")
    assert righe <= coerenza_base.BUDGET_CLAUDE_MD_RIGHE, righe
