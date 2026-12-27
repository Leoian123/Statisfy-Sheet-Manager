"""**I conti del lavoro dell'artigiano** (docs/migrazione/ALGORITMI.md, A1–A27): solo numeri, senza database.

Ogni numero è una regola `lavoro_*` del Master (`app/regole.py`), letta dal quadro della richiesta in corso (D26). Un
**gradino** è il posto di una rarità nella scala del Master, da 1: 1 la prima, 2 la seconda (A9).
"""
from __future__ import annotations

import math
from functools import lru_cache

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


def soglia(g: int) -> float:
    """A11: da che potenza comincia una rarità; è anche il posto di un'abilità che vale quella rarità (D697)."""
    return _r("lavoro_potenza_soglia") * _r("lavoro_potenza_passo") ** (g - 1)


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


def fascia(livello: int | None, requisiti) -> float:
    """A21: il gradino di chi userà l'oggetto; 1 se l'oggetto non chiede niente."""
    return gradino_livello(max(livello or 1, livello_dei_requisiti(requisiti)))


def difficolta(ambizione: float, fascia: float, peso: float | None = None) -> float:
    """A3 e A21: il gradino a cui le promesse arriverebbero, anche fra due (D708), più quanto chi userà l'oggetto sta più in basso di lei. `peso` = quanto conta ogni gradino di
    sovrappiù per chi lavora (D704); vuoto = quello della regola."""
    return (_r("lavoro_difficolta_base") + _r("lavoro_difficolta_gradino") * ambizione
            + (_r("lavoro_difficolta_fascia") if peso is None else peso) * max(0.0, ambizione - fascia))


def sconto_tentativi(persi: int) -> float:
    """A27."""
    return min(_r("lavoro_tentativo_tetto"), _r("lavoro_tentativo_sconto") * persi)


# ---------------------------------------------------------------- quanto ci si mette di solito (A16, A26)

@lru_cache(maxsize=4096)
def _a_mano(da: float, a: float, ogni: float, massimi: int, critico: float, arrivo: int, fondo: int) -> tuple[float, float]:
    """(possibilità di arrivare ad `arrivo` punti senza mai perdere il pezzo, passaggi che servono in media) insistendo
    sempre, con un margine che cade a caso fra `da` e `a`. Sotto `fondo` punti il pezzo è perso e si ricomincia. Sono due
    sistemi di equazioni, una per ogni numero di punti da cui si può passare."""
    def quota(x: float, y: float) -> float:
        if a - da < 1e-9:
            return float(x <= da < y)
        return max(0.0, min(a, y) - max(da, x)) / (a - da)

    esiti: dict[int, float] = {}
    for k in range(1, massimi + 1):
        esiti[k] = quota((k - 1) * ogni, math.inf if k == massimi else k * ogni)
        esiti[-k] = quota(max(-critico, -math.inf if k == massimi else -k * ogni), max(-critico, -(k - 1) * ogni))
    perso = 1 - sum(esiti.values())  # il critico
    stati = range(fondo, arrivo)
    n, zero = len(stati), -fondo
    riesce = [[float(i == j) for j in range(n)] + [0.0] for i in range(n)]
    quanti = [[float(i == j) for j in range(n)] + [1.0] for i in range(n)]
    for i, s in enumerate(stati):
        quanti[i][zero] -= perso
        for k, p in esiti.items():
            if s + k >= arrivo:
                riesce[i][n] += p
            elif s + k >= fondo:
                riesce[i][s + k - fondo] -= p
                quanti[i][s + k - fondo] -= p
            else:
                quanti[i][zero] -= p
    return _risolvi(riesce, zero, 0.0), _risolvi(quanti, zero, math.inf)


def _risolvi(m: list[list[float]], quale: int, altrimenti: float) -> float:
    """Il valore di un'incognita di un sistema di equazioni; `altrimenti` se non ha una soluzione (non si arriva mai)."""
    n = len(m)
    for c in range(n):
        r = max(range(c, n), key=lambda i: abs(m[i][c]))
        if abs(m[r][c]) < 1e-12:
            return altrimenti
        m[c], m[r] = m[r], m[c]
        for i in range(n):
            if i != c and m[i][c]:
                f = m[i][c] / m[c][c]
                m[i] = [x - f * y for x, y in zip(m[i], m[c])]
    return m[quale][n] / m[quale][quale]


def a_mano(m: float, propria: float, difficolta_: float, arrivo: float, fondo: float | None) -> tuple[float, float]:
    """A16, A26: (possibilità di riuscire, passaggi medi) di chi ha maestria `m` nel tiro e `propria` nel caso. `arrivo` = i
    punti della qualità voluta, `fondo` = quelli del gradino più basso."""
    sotto, sopra = dado(propria)
    base = fisso(m) - difficolta_
    fondo = -arrivo * 2 if fondo is None else fondo
    ok, quanti = _a_mano(base + sotto, base + sopra, _r("lavoro_punto_ogni"), int(_r("lavoro_punti_massimi")),
                         _r("lavoro_critico"), max(1, math.ceil(arrivo)), max(-50, min(0, math.ceil(fondo))))
    return max(0.0, min(1.0, ok)), min(max(1.0, quanti), _r("lavoro_bottone_passaggi"))


def grado_suggerito(gradino_: int, arrivo: float, fondo: float | None) -> int | None:
    """A16: il primo grado con cui il lavoro a mano, insistendo, riesce abbastanza spesso; vuoto se non ce n'è uno."""
    d, quota = difficolta(gradino_, gradino_), _r("lavoro_ricetta_riuscita") / 100
    return next((g for g in range(1, 101) if a_mano(g, g, d, arrivo, fondo)[0] >= quota), None)


# ---------------------------------------------------------------- la giornata (A13, A26)

def fatica(ambizione: int) -> float:
    """A26: quanta fatica costa un passaggio."""
    return _r("lavoro_fatica_passo") ** (ambizione - 1)


def regge(vitalita: float) -> float:
    """A13: quanta fatica si regge in un giorno; mai meno di un passaggio Comune."""
    rif = _r("lavoro_giornata_vitalita")
    return max(1.0, _r("lavoro_giornata_fatica")
               + _r("lavoro_giornata_raddoppio") * math.log2(max(vitalita, 1e-9) / rif))


def insegna(fatica_: float, nuovo: float, prima_volta: bool) -> tuple[float, float]:
    """A17: (punti alla promessa, punti al mestiere) per quella fatica. `nuovo` = quanta parte della promessa resta da imparare."""
    tutto, quota = fatica_ * nuovo * _r("lavoro_impara_fatica"), _r("lavoro_impara_mestiere") / 100
    return tutto * (1 - quota), tutto * quota * (1 + (_r("lavoro_impara_nuovo") / 100 if prima_volta else 0))


def insegna_smontato(gradino_: int, nuovo: float) -> tuple[float, float]:
    """A17: come `insegna`, per una base mai saputa presa da un oggetto di quel gradino. Il mestiere impara sempre per intero, anche da
    chi smonta da una vita: è l'oggetto a essere nuovo (D666)."""
    f = _r("lavoro_smonta_fatica") * _r("lavoro_smonta_passo") ** (gradino_ - 1)
    return insegna(f, nuovo, False)[0], insegna(f, 1.0, True)[1]


def versione(regola: str, passi: int) -> float:
    """A29: per quanto si moltiplica una voce spostata di quei passi: più = meno tempo, meno materiali, requisiti più bassi."""
    return (1 - _r(regola) / 100) ** passi


def secondi(fatica_: float, regge_: float) -> int:
    """Quanto dura quella fatica: chi regge di più, nella stessa giornata fa di più."""
    return max(1, round(fatica_ / regge_ * _r("lavoro_giornata_ore") * 3600))


def durata(fatica_: float, regge_: float, passo: float = 1.0) -> int:
    """Quanto passa in tutto per quella fatica, notti comprese, cominciando riposati. `passo` = quanto tempo chiede ogni punto
    di fatica: 1 di solito, meno per chi è più veloce che resistente (A34)."""
    giorni = max(0, math.ceil(fatica_ / regge_ - 1e-9) - 1)
    pieno = secondi(regge_ * passo, regge_) + notte(passo) if giorni else 0
    return giorni * pieno + secondi((fatica_ - giorni * regge_) * passo, regge_)


def notte(passo: float = 1.0) -> int:
    """Quanto resta della giornata a chi l'ha finita: chi lavora più in fretta di quanto si stanchi aspetta di più."""
    return max(0, round(GIORNO - _r("lavoro_giornata_ore") * 3600 * passo))


def sconto(percento: float) -> float:
    """A34: per quanto si divide un costo. Un malus non lo porta mai a zero."""
    return max(1.0, percento) / 100


def velocita(percento: float, statistica: float) -> float:
    """A34: la velocità di chi lavora, con la statistica del pezzo."""
    return percento + max(0.0, statistica) / _r("lavoro_velocita_statistica")


# ---------------------------------------------------------------- ciò che ne esce (A7–A11, A22)

def potenza(m: float, statistica: float, qualita: float) -> float:
    return max(1.0, m) * max(0.0, statistica) * qualita


def resa(grado: int) -> float:
    """A7: per quanto si moltiplica la potenza di una promessa fatta da chi ne ha quel grado di maestria."""
    return 1 + _r("lavoro_maestria_forza") / 100 * max(0, grado - 1)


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


def uso(p: float) -> float:
    """A33: quanto fa l'oggetto quando lo si usa (D694)."""
    return _r("lavoro_uso_base") * _cresce(p)


def punti_statistica(p: float) -> float:
    return danno(p) / _r("lavoro_danno_per_punto")


def _volte(valore: float, base: float) -> float:
    return valore / base if base else 0.0


def potenza_di(cosa: str, valore: float) -> float:
    """A11: quanta potenza vale un numero già scritto."""
    if cosa == "durabilita":
        return _al_contrario(_volte(valore, _r("lavoro_durabilita_base")))
    if cosa == "uso":
        return _al_contrario(_volte(valore, _r("lavoro_uso_base")))
    if cosa == "statistica":
        valore *= _r("lavoro_danno_per_punto")
    return _al_contrario(_volte(valore, _r("lavoro_danno_base")))
