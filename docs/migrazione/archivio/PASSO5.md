# Passo 5 — Sfere e dei

Applica [SCHEMA.md](../SCHEMA.md) §3.3 e [DECISIONI.md](../DECISIONI.md) D3, D6, D16. Le scelte di costruzione sono le righe 67–79 di «Scelte tecniche». **Al tavolo non cambia nulla.**

## Cosa è stato migrato

- **Tabelle nuove** (revisione `0007`): `sfera`, `sfera_compatibilita`, `dio`.
- **Catalogo di partenza**: sono gli elenchi che il programma teneva scritti al suo interno, copiati come erano.
  - **10 sfere**: Ignis, Aqua, Terra, Ventus, Mens, Anima, Vis, Vita, Spatium, Tempus. Ognuna con elemento, campo, nota sulle combinazioni, la sua metamagia e il tipo di danno (il suo codice).
  - **21 giudizi di compatibilità** fra coppie di sfere, più due giudizi generali: Mens «forte con tutte», Tempus «pericolosa con tutte» tranne Spatium.
  - **Spatium e Tempus** hanno l'etichetta interna «sfera pura» (+2 al backlash).
  - **8 dei**: Luxor, Solaria, Verdania, Ferrum (Luce); Umbranis, Morteus, Tempestus, Venenum (Ombra). Ognuno con dominio, epiteto, tono, voti e nature di miracolo del suo dominio.
- **Dati dei personaggi**: nessuno. Sfere e dei sono solo catalogo (SCHEMA §8b).
- **Vuoti per scelta**: sfera analoga, sfera opposta e note sui gradi. Oggi non esistono.

## Cosa fa ora il programma

- **Nessun elenco fisso di sfere o di dei.** Wizard Incantesimo e Miracolo (del Master e dei giocatori), compatibilità delle coppie, backlash e metamagie di sfera leggono il catalogo. Una sfera o un dio nuovi funzionano senza toccare il programma.
- **La sfera pura si riconosce dall'etichetta**, non dal nome.
- **Due moduli**: `backend/app/sfere.py` legge e scrive le sfere, `backend/app/dei.py` gli dei.
- **I dati salvati non sono stati riscritti**: le bozze e le abilità indicano ancora la sfera con il codice («Vis») e il dio con la chiave o il nome. La traduzione verso l'id avviene in un punto solo per ciascuno. I collegamenti veri arrivano al passo 7.
- **Frontend**: nessun elenco proprio. Il testo della regola del backlash e i gruppi di dei vengono dal catalogo; l'aspetto è quello di prima.

## Cosa non cambia (e arriva più avanti)

- Il grado di un personaggio in una sfera resta com'è: Eric risulta ancora a grado 0 nelle sue sfere fino al passo 7 (D3).
- La potenza dei miracoli e il favore del dio restano come oggi fino al passo 7 (D16).
- I tipi di danno delle meccaniche restano il loro elenco fino al passo 7.

## Verifica sui dati reali (24/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

Per ogni copia sono state salvate le risposte complete di:
- `GET /api/rules`, `GET /api/forge/meta`, `GET /api/tickets/incanti/meta`;
- `GET /api/characters/{id}` per gli 8 personaggi;
- l'anteprima del wizard Incantesimo per 101 bozze: tutte le 45 coppie di sfere, ogni sfera con la sua metamagia, ogni zona magica, una sfera che non esiste, ogni tipo di danno, e ogni personaggio con e senza combinazione;
- l'anteprima del wizard Miracolo per 310 bozze: ogni dio con ogni natura, e ogni dio con ogni personaggio ai livelli 1, 6 e 10;
- 16 anteprime dal wizard dei giocatori.

1. **Prima**: copia portata alla revisione `0006` con il programma di prima.
2. **Dopo, sulla stessa copia**: portata da `0006` a `0007` con il programma nuovo; `python -m migrations verifica` risponde «Tutto a posto».
3. **Dopo, da zero**: una copia intatta portata da nessuna revisione a `0007` con `python -m migrations`; verifica «Tutto a posto».

Risultato della migrazione: **10 sfere, 21 giudizi, 8 dei**; 9 alias e 2 etichette «sfera pura».

| Risposte | Quante | Differenze (stessa copia) |
|---|---|---|
| Regole | 1 | 0 |
| Opzioni della Forgia | 1 | 0 |
| Opzioni del wizard dei giocatori | 1 | 0 |
| Personaggi | 8 | 0 |
| Anteprime di incantesimi | 101 | 0 |
| Anteprime di miracoli | 310 | 0 |
| Anteprime dei giocatori | 16 | 0 |

- Sulla stessa copia i due file delle risposte sono **identici byte per byte** (1.034.069 byte), ordine dei campi compreso.
- Sulla copia migrata da zero le risposte sono identiche tranne 217 id interni degli elementi delle schede (`el-…`): sono generati a caso al primo avvio di ogni copia (passo 0b), quindi due copie diverse ne hanno di diversi. Regole, opzioni e tutte le anteprime: 0 differenze.

## Test

- Backend: 590 test (575 di prima + 15 nuovi in `tests/test_sfere_dei.py`).
- Frontend: controllo dei tipi senza errori, 64 test.

## Rimane da fare (non in questo passo)

- **Editor del catalogo** per sfere, compatibilità e dei. Finché non c'è valgono i valori di partenza.
- **Aggiornare SCHEMA.md §3.3** con i campi e la tabella in più, se li approvi.
- **Tre domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md); i punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 5».
