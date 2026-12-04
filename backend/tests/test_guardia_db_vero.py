"""La guardia del DB vero (scelta tecnica 5350): chi svuota o semina si ferma, prima di toccare qualsiasi cosa, se
STATISFY_DB_URL non è impostato o se l'URL è un file della cartella backend; passa solo con `--anche-il-db-vero`.
Nessun test apre davvero il DB vero: le funzioni si fermano prima, e lo si controlla."""
import pytest

from app import config, seed
from migrations import runner


def _vero() -> str:
    return f"sqlite:///{(config.BACKEND_DIR / 'statisfy.db').as_posix()}"


def _vietato(*a, **k):
    raise AssertionError("la guardia doveva fermarsi prima")


def test_senza_url_impostato_reset_e_seed_si_fermano(monkeypatch, capsys):
    monkeypatch.setattr(config, "DB_URL_IMPOSTATO", False)
    monkeypatch.setattr(runner, "prepara", _vietato)
    monkeypatch.setattr(seed, "seed_if_empty", _vietato)
    with pytest.raises(config.DBVeroProtetto, match="STATISFY_DB_URL non è impostato.*--anche-il-db-vero"):
        seed.reset()
    # da terminale: codice 2 e messaggio chiaro, sia con --reset sia senza
    assert seed.main(["--reset"]) == 2
    assert seed.main([]) == 2
    err = capsys.readouterr().err
    assert err.count("Fermato prima di") == 2 and config.FLAG_DB_VERO in err


def test_svuota_e_azzera_si_fermano_su_un_file_della_cartella_backend():
    for f in ("statisfy.db", "statisfy-ripristino-0094.db", "statisfy-backup-2026-12-04-170811-pre-0094.db"):
        url = f"sqlite:///{(config.BACKEND_DIR / f).as_posix()}"
        with pytest.raises(config.DBVeroProtetto, match="cartella backend"):
            runner.svuota(url)
        with pytest.raises(config.DBVeroProtetto, match="cartella backend"):
            runner.azzera(url)


def test_il_flag_esplicito_lascia_passare_e_un_db_di_prova_non_si_ferma(tmp_path):
    config.proteggi_db_vero("prova", _vero(), anche_il_db_vero=True)  # nessuna eccezione: il flag è esplicito
    config.proteggi_db_vero("prova", f"sqlite:///{(tmp_path / 'prova.db').as_posix()}")
    config.proteggi_db_vero("prova", "sqlite://")  # in memoria
    assert config.DB_URL_IMPOSTATO  # i test girano sempre con STATISFY_DB_URL (conftest)
