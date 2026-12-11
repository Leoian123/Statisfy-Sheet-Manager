"""D524: i vocabolari chiusi del motore che il client mostra, con i loro nomi, in un punto solo.

Ogni vocabolario ha una fonte sola nel server (il modulo indicato accanto); qui si raccolgono per il client, che li
riceve in `GET /api/rules` (`vocabolari`) e li legge da `frontend/src/lib/vocabolari.ts` invece di ricopiarli.
Niente regole qui: solo la forma in cui il client li riceve.

`statici()` non dipende dal DB né dalle regole del Master; `per_client()` aggiunge ciò che il Master può cambiare (la
durata del turno, la scala delle rarità), letto dal quadro della richiesta. Il frontend tiene una copia di
`statici()` per i suoi test (`frontend/tests/vocabolari.json`), e un test del server controlla che sia uguale.
"""
from __future__ import annotations

from . import abilita, catalogo, dati_comportamento as DC, mech, organizzazioni as OR, richieste_abilita as RA, rules
from . import tipi_danno as TD
from . import visione as V
from .engine import SI_CONSUMANO
from .models import _GRADI_VISIONE

# I limiti di una pagina del diario: titolo, testo, tag (quanti e quanto lunghi), allegati (`routers/journal.py`)
LIMITI_DIARIO = {"title": 120, "body": 20000, "tags": 8, "tag": 24, "attachments": 12}

# Il colore del grado di maestria (I–X) sulla scala delle rarità: per ogni grado da 0 a 10, la posizione della rarità
# nella scala (I–II Comune … IX Leggendario, X Mitico). Prima nel frontend (`components/og.tsx`, GRADE_RARITY).
_RARITA_DEL_GRADO = (0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 5)


def statici() -> dict:
    """I vocabolari che non dipendono dal DB né dalle regole del Master."""
    return {
        "romani": list(rules.ROMAN),
        "posizioni": list(rules.POSITIONS),
        "distanze": list(rules.DISTANZE),
        "unita_tempo": [{"chiave": k, "uno": mech.CD_UNO[k], "tanti": mech.CD_UNITS[k], "secondi": s}
                        for k, s in mech.CD_SECONDI.items() if s],
        "visione": {
            "gradi": list(_GRADI_VISIONE),
            "campi": [{"v": k, "nome": n} for k, n in DC.NOMI_CAMPI_VISIONE.items()],
            "osservatori": [{"v": t, "nome": V.NOMI_OSSERVATORI[t]} for t in V.OSSERVATORI],
            "dati": [{"v": t, "nome": V.NOMI_DATI[t]} for t in V.DATI],
            "narrativo": [t for t, (m, _) in V.DATI.items() if m in V.NARRATIVO],
            "portatori": list(V.PORTATORI),
        },
        "tipi_voce": dict(catalogo.NOMI_TIPI_VOCE),
        "tipi_abilita": [{"v": t, "nome": abilita.NOMI_TIPI[t], "plurale": abilita.NOMI_TIPI_PLURALE[t]}
                         for t in abilita.TIPI],
        "tipi_richiesta_abilita": list(RA.TIPI),
        "fiducia": list(rules.TRUST_LEVELS),
        "organizzazioni": {
            "flag": [{"v": f, "nome": OR.NOMI_FLAG[f][0], "spiega": OR.NOMI_FLAG[f][1]} for f in OR.FLAG_TIPO],
            "generi_requisito": [{"v": g, "nome": OR.NOMI_GENERE[g], "tipo_voce": OR.TIPO_VOCE_REQUISITO.get(g)}
                                 for g in OR.GENERI],
        },
        "comportamenti": {
            "dati_richiesti": dict(DC.RICHIESTI),
            "un_solo": list(DC.UN_SOLO),
            "ogni_tipo": {"rif": TD.OGNI, "per": list(DC.CON_OGNI_TIPO)},
            "flag_danno": list(TD.FLAG_DANNO),
            "si_consumano": list(SI_CONSUMANO),
        },
        "fonti_punti": [s["key"] for s in rules.SOURCES],
        "slot": [s["key"] for s in rules.SLOTS],
        "diario": dict(LIMITI_DIARIO),
    }


def per_client() -> dict:
    """`statici()` più ciò che il Master può cambiare: la durata di un turno (la regola `turno_secondi`, D461) e la
    rarità di ogni grado di maestria (dalla scala delle rarità, D413)."""
    scala = rules.rarity_scale()
    return {**statici(), "turno_secondi": mech.turno_secondi(),
            "rarita_del_grado": [rules.rarity_key(scala[min(i, len(scala) - 1)]["name"]) if scala else ""
                                 for i in _RARITA_DEL_GRADO]}
