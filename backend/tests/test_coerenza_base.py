"""La base di progetto è coerente (D568): nessun rimando rotto fuori dai documenti di storia.

Lo strumento è `scripts/coerenza_base.py`, lo stesso che usa la skill /rime. Se questo test fallisce, l'elenco dice
dove: `python -m scripts.coerenza_base --tutto`.
"""
import pathlib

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


def test_due_documenti_vivi_non_hanno_lo_stesso_nome():
    a, b, c = (pathlib.Path(x) for x in ("docs/STUDIO_X.md", "docs/migrazione/STUDIO_X.md", "docs/ALTRO.md"))
    assert [r.dove for r in coerenza_base.omonimi([a, b, c])] == ["docs/migrazione/STUDIO_X.md"]


def test_le_domande_di_uno_studio_stanno_nel_registro(tmp_path):
    registro = tmp_path / "m" / "DOMANDE.md"
    documenti = {
        tmp_path / "STUDIO_A.md": "",                                  # collegato
        tmp_path / "SPEC_B.md": "",                                    # il nome basta: non collegato
        tmp_path / "m" / "NUCLEO.md": "## 5. Domande per l'autore\n",  # il titolo basta: non collegato
        tmp_path / "m" / "ALTRO.md": "nessuna domanda",
    }
    righe = coerenza_base.fuori_registro(documenti, registro, "| [A](../STUDIO_A.md) | aperte |")
    assert {pathlib.Path(r.dove).name for r in righe} == {"SPEC_B.md", "NUCLEO.md"}
