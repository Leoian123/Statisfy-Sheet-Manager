"""D524: i vocabolari chiusi del motore che il client mostra, con i loro nomi, in un punto solo.

Ogni vocabolario ha una fonte sola nel server (il modulo indicato accanto); qui si raccolgono per il client, che li
riceve in `GET /api/rules` (`vocabolari`) e li legge da `frontend/src/lib/vocabolari.ts` invece di ricopiarli.
Niente regole qui: solo la forma in cui il client li riceve.

`statici()` non dipende dal DB né dalle regole del Master; `per_client()` aggiunge ciò che il Master può cambiare (la
durata del turno, la scala delle rarità, i numeri delle regole che il client cita), letto dal quadro della richiesta. Il frontend tiene una copia di
`statici()` per i suoi test (`frontend/tests/vocabolari.json`), e un test del server controlla che sia uguale.
"""
from __future__ import annotations

from . import portatore as PT
from . import abilita, catalogo, dati_comportamento as DC, forge, mech, organizzazioni as OR, quadro, regole
from . import richieste_abilita as RA, rules
from . import tipi_danno as TD
from . import conoscenza as CO, lavoro as LV, luoghi as LU, materiali as MT, pezzi as PZ, voci_nuove as VN
from . import visione as V
from .engine import SI_CONSUMANO
from .models import _GRADI_VISIONE
from .png import dati as PNG

# I limiti di una pagina del diario: titolo, testo, tag (quanti e quanto lunghi), allegati (`routers/journal.py`)
LIMITI_DIARIO = {"title": 120, "body": 20000, "tags": 8, "tag": 24, "attachments": 12}

# Il colore del grado di maestria (I–X) sulla scala delle rarità: per ogni grado da 0 a 10, la posizione della rarità
# nella scala (I–II Comune … IX Leggendario, X Mitico). Prima nel frontend (`components/og.tsx`, GRADE_RARITY).
_RARITA_DEL_GRADO = (0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 5)

# D528: le regole che il client cita nei suoi testi o usa in un'anteprima: il loro valore lo riceve da qui
# (`regole`, la funzione `regola` di `frontend/src/lib/vocabolari.ts`), invece di ricopiarlo. Solo numeri che i testi
# mostrano già a tutti.
REGOLE_PER_IL_CLIENT = (
    "abilita_x_predefinito", "magia_costo_coefficiente", "magia_combinazione_costo", "magia_combinazione_tempo",
    "magia_livello_massimo", "magia_via_traversa", "magia_zona_sintonia", "incantesimo_danno_min",
    "incantesimo_danno_max", "miracolo_costo_coefficiente", "miracolo_potenza_grado", "miracolo_progresso_iniziale",
    "morte_livello_protetto", "morte_livelli_persi", "morte_livelli_persi_tracotanza", "morte_rinascita_checkpoint",
    "morte_rinascita_sul_posto", "livello_aumento_automatico", "livello_punti_liberi",
    "tiro_sopra_critico", "tiro_sopra_supercritico", "tiro_sotto_critico", "tiro_sotto_supercritico",
    "iniziativa_dado", "resurrezione_vita", "legame_danno_diviso", "doma_vita_massima", "danno_cura_quota",
    "skill_arma_precisione", "skill_arma_danno", "png_affinita_scala", "lavoro_maestria_forza", regole.ESPONENTE_RARITA,
    *(k for k in regole.REGOLE if k.startswith(("lavoro_legame_", "exp_", "difficolta_", "creatura_", "taglia_", "bottino_"))),
)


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
            "luogo": [{"v": c, "nome": LU.NOMI[c], "gradi": list(LU.GRADI[c])} for c in LU.CAMPI],  # D595
        },
        "tipi_voce": dict(catalogo.NOMI_TIPI_VOCE),
        "tipi_abilita": [{"v": t, "nome": abilita.NOMI_TIPI[t], "plurale": abilita.NOMI_TIPI_PLURALE[t]}
                         for t in abilita.TIPI],
        "tipi_richiesta_abilita": list(RA.TIPI),
        "portatori": [{"v": t, "nome": PT.NOMI[t], "plurale": PT.NOMI_PLURALE[t]} for t in PT.TIPI],  # D522
        "atteggiamenti": [{"v": a, "nome": n} for a, n in PNG.NOMI_ATTEGGIAMENTI.items()],
        "anteprima_potenza": {"gradi": list(forge.GRADI_ANTEPRIMA), "fedi": list(forge.FEDE_ANTEPRIMA)},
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
        "diario": dict(LIMITI_DIARIO),
        "lavoro": {  # il lavoro dell'artigiano (app/pezzi.py, app/lavoro.py)
            "effetti": [{"v": k, "nome": n} for k, n in PZ.NOMI_EFFETTI.items()],
            "righe_materiale": [{"v": k, "nome": n, "con_statistica": k in MT.CON_STATISTICA, "con_abilita": k == MT.EFFETTO} for k, n in MT.NOMI_COSE.items()],
            "legami": [{"v": k, "nome": n} for k, n in PZ.NOMI_LEGAMI.items()],
            "stati": [{"v": k, "nome": n} for k, n in LV.NOMI_STATI.items()],
            "come": [{"v": k, "nome": n} for k, n in CO.NOMI_COME.items()],
            "modi": [{"v": k, "nome": n} for k, n in LV.NOMI_MODI.items()],
            "nuove": [{"v": k, "nome": n} for k, (_, _, n) in VN.TIPI.items()],
        },
    }


def per_client() -> dict:
    """`statici()` più ciò che il Master può cambiare: la durata di un turno (la regola `turno_secondi`, D461), i
    numeri delle regole che il client cita (D528) e la rarità di ogni grado di maestria (dalla scala delle rarità, D413)."""
    scala = rules.rarity_scale()
    return {**statici(), "turno_secondi": mech.turno_secondi(),
            "regole": {k: quadro.regola(k) for k in REGOLE_PER_IL_CLIENT},
            "rarita_del_grado": [rules.rarity_key(scala[min(i, len(scala) - 1)]["name"]) if scala else ""
                                 for i in _RARITA_DEL_GRADO]}
