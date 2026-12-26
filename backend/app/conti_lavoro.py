"""**I conti del lavoro dell'artigiano** (docs/migrazione/ALGORITMI.md, A1–A27): solo numeri, senza database.

Ogni numero è una regola `lavoro_*` del Master (`app/regole.py`), letta dal quadro della richiesta in corso (D26). Un
**gradino** è il posto di una rarità nella scala del Master, da 1: 1 la prima, 2 la seconda (A9).
"""
from __future__ import annotations

import math

from . import quadro, rules

LEGAMI = {"gemelle": "lavoro_legame_gemelle", "compatibili": "lavoro_legame_compatibili", "diverse": "lavoro_legame_diverse"}
AUSILIARIE = ("lavoro_ausiliaria_1", "lavoro_ausiliaria_2", "lavoro_ausiliaria_3")
GIORNO = 86400


def _r(chiave: str) -> float:
    return rules.regola(chiave)


# ---------------------------------------------------------------- la scala delle rarità

def scala() -> list[dict]:
    return sorted(quadro.attuale()["rarita"], key=lambda r: r["ordine"])


def gradino(rarita_id: int | None) -> int:
    return next((i for i, r in enumerate(scala(), 1) if r["id"] == rarita_id), 1)


def rarita_del_gradino(g: float) -> dict:
    s = scala()
    return s[max(1, min(len(s), math.floor(g))) - 1]


def rarita_di(forza: float) -> int | None:
    """A11: la rarità di quella forza; vuota se non arriva alla prima soglia."""
    if forza < _r("lavoro_potenza_soglia"):
        return None
    return rarita_del_gradino(gradino_potenza(forza) + 1e-9)["id"]


def limite(g: int) -> float:
    """Quanta potenza accoglie un'opera di quell'ambizione: meno della soglia della rarità dopo (A3, D667)."""
    return _r("lavoro_potenza_soglia") * _r("lavoro_potenza_passo") ** g


def gradino_potenza(p: float) -> float:
    """A9: a che gradino sta una potenza, anche fra due."""
    return 1 + math.log(max(p, 1e-9) / _r("lavoro_potenza_soglia"), _r("lavoro_potenza_passo"))


def gradino_livello(livello: float) -> float:
    """A21: a che gradino sta un livello, fra i livelli da cui comincia ogni rarità (A12)."""
    da = [1.0]
    for r in scala()[:-1]:
        if r["fino_al_livello"] is None:
            break
        da.append(r["fino_al_livello"] + 1.0)
    for i in range(len(da) - 1):
        if livello < da[i + 1]:
            return i + 1 + max(0.0, livello - da[i]) / (da[i + 1] - da[i])
    return float(len(da))


# ---------------------------------------------------------------- il tiro (A1–A4, A18)

def maestria(grado: float, ausiliarie=()) -> float:
    """A1: il grado dell'abilità principale più una parte di quelle che aiutano, nell'ordine."""
    return grado + sum(_r(k) * g for k, g in zip(AUSILIARIE, ausiliarie))


def dado(m: float) -> tuple[float, float]:
    """A2: fra quanto e quanto il caso sposta il risultato di chi ha maestria `m`."""
    return (-max(0.0, _r("lavoro_caso_sotto") - _r("lavoro_caso_sotto_grado") * m),
            _r("lavoro_caso_sopra") + max(0.0, _r("lavoro_caso_sopra_extra") - _r("lavoro_caso_sopra_grado") * m))


def fisso(m: float) -> float:
    """A2: la parte del risultato che non dipende dal caso."""
    return _r("lavoro_tiro_base") + _r("lavoro_tiro_maestria") * math.sqrt(max(0.0, m))


def punti(margine: float) -> tuple[int, bool]:
    """A4: (punti dati o tolti, critico negativo)."""
    n = int(min(_r("lavoro_punti_massimi"), 1 + abs(margine) // _r("lavoro_punto_ogni")))
    return (n if margine >= 0 else -n), margine <= -_r("lavoro_critico")


def livello_dei_requisiti(valori) -> int:
    """A20: il livello a cui di solito si raggiungono quei requisiti."""
    base, cresce = _r("creazione_valore_base"), _r("livello_aumento_automatico")
    bonus, liberi = _r("creazione_punti_bonus"), _r("livello_punti_liberi")
    quota = _r("lavoro_requisito_quota") / 100
    valori = [float(v) for v in valori]

    def basta(livello: int) -> bool:
        return sum(max(0.0, v - base - cresce * (livello - 1)) for v in valori) \
            <= quota * (bonus + liberi * (livello - 1)) + 1e-9
    alto = 1
    while not basta(alto) and alto < 1 << 24:
        alto *= 2
    basso = alto // 2
    while alto - basso > 1:
        meta = (alto + basso) // 2
        basso, alto = (basso, meta) if basta(meta) else (meta, alto)
    return alto


def difficolta(ambizione: int, fascia: float) -> float:
    """A3 e A21: l'ambizione, più quanto chi userà l'oggetto sta più in basso di lei."""
    return (_r("lavoro_difficolta_base") + _r("lavoro_difficolta_gradino") * ambizione
            + _r("lavoro_difficolta_fascia") * max(0.0, ambizione - fascia))


def sconto_tentativi(persi: int) -> float:
    """A27."""
    return min(_r("lavoro_tentativo_tetto"), _r("lavoro_tentativo_sconto") * persi)


# ---------------------------------------------------------------- la giornata (A13, A26)

def fatica(ambizione: int) -> float:
    """A26: quanta fatica costa un passaggio."""
    return _r("lavoro_fatica_passo") ** (ambizione - 1)


def regge(vitalita: float) -> float:
    """A13: quanta fatica si regge in un giorno; mai meno di un passaggio Comune."""
    rif = _r("lavoro_giornata_vitalita")
    return max(1.0, _r("lavoro_giornata_fatica")
               + _r("lavoro_giornata_raddoppio") * math.log2(max(vitalita, 1e-9) / rif))


def secondi(fatica_: float, regge_: float) -> int:
    """Quanto dura quella fatica: chi regge di più, nella stessa giornata fa di più."""
    return max(1, round(fatica_ / regge_ * _r("lavoro_giornata_ore") * 3600))


def notte() -> int:
    return max(0, round(GIORNO - _r("lavoro_giornata_ore") * 3600))


# ---------------------------------------------------------------- ciò che ne esce (A7–A11, A22)

def potenza(m: float, statistica: float, qualita: float) -> float:
    return max(1.0, m) * max(0.0, statistica) * qualita


def _cresce(p: float) -> float:
    return _r("lavoro_numero_passo") ** (gradino_potenza(p) - 1)


def _al_contrario(volte: float) -> float:
    if _r("lavoro_numero_passo") <= 1 or volte <= 0:
        return _r("lavoro_potenza_soglia")
    return _r("lavoro_potenza_soglia") * _r("lavoro_potenza_passo") ** math.log(volte, _r("lavoro_numero_passo"))


def danno(p: float) -> float:
    return _r("lavoro_danno_base") * _cresce(p)


def durabilita(p: float) -> float:
    return _r("lavoro_durabilita_base") * _cresce(p)


def punti_statistica(p: float) -> float:
    return danno(p) / _r("lavoro_danno_per_punto")


def _volte(valore: float, base: float) -> float:
    return valore / base if base else 0.0


def potenza_di(cosa: str, valore: float) -> float:
    """A11: quanta potenza vale un numero già scritto."""
    if cosa == "durabilita":
        return _al_contrario(_volte(valore, _r("lavoro_durabilita_base")))
    if cosa == "statistica":
        valore *= _r("lavoro_danno_per_punto")
    return _al_contrario(_volte(valore, _r("lavoro_danno_base")))
