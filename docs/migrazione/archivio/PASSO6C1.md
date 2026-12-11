# Passo 6c-1 — Le risposte D37, D38, D39, D40, D41 e D43 applicate al codice

Applica [DECISIONI.md](../DECISIONI.md) D37, D38, D39 (solo le ricariche), D40, D41 e D43 a ciò che i passi 4–6 avevano già scritto. Le scelte di costruzione sono le righe 122–145 di «Scelte tecniche». Il passo 6c-2 farà le decisioni sugli status (D42, D47–D53) e gli effetti della plancia: **qui gli effetti non sono stati toccati**.

## Cosa è stato migrato

Revisione `0010`. Nessun valore dei personaggi cambia.

- **Sfere**: tolte le colonne `analoga_id` e `opposta_id` (D40), vuote per tutte, e `tipo_danno` (D41), uguale al codice per tutte. Se non fosse stato così la migrazione si sarebbe fermata senza cambiare nulla.
- **Domini divini**: tabella nuova `dominio`, con **Luce** e **Ombra**. Ogni dio è collegato al suo (quattro alla Luce, quattro all'Ombra).
- **Status**: il tipo di danno predefinito è diventato un riferimento. Veleno punta a se stesso, Bruciatura alla sfera Ignis, Sanguinamento è fisico.
- **Status addosso**: un campo in più per il tipo di danno di resistenze, vulnerabilità e danni a turno. Nei dati reali non c'è nessuno status addosso.
- **Risorse**: campo nuovo `aspetto`, «barra» per HP, MP, SP e KI.

## Cosa fa ora il programma

- **D38 — rigenerazione esatta.** Una regola è un ritmo applicato al tempo trascorso. Il valore si salva con i decimali; lo arrotonda solo chi lo mostra (schermate e registri). Un solo calcolo per la scheda, per «Il tempo passa» e per la fine turno degli scontri.
- **D37 — statistica e risorsa insieme.** Chi riceve la statistica KI riceve la risorsa KI, e viceversa; togliendone una si toglie l'altra. La regola sta in un punto solo e vale per ogni risorsa che segue una statistica.
- **D39 — ricariche.** Quando il Master fa passare il tempo le ricariche a turni della plancia scalano e le abilità tornano pronte. È la terza reazione al tempo. La «Fine turno» dà lo stesso risultato di prima.
- **D41 — tipi di danno.** Un tipo di danno è uno dei tre di sistema oppure la voce da cui nasce: sfera, dominio divino, status. Un solo elenco, composto dal catalogo; i tre elenchi fissi nel codice sono stati tolti. Resistenze e debolezze usano lo stesso riferimento del danno. Il danno di uno status derivato vale anche come danno del genitore.
- **D43 — cariche.** «Carica» non è uno status e non è una risorsa del catalogo. Una risorsa può avere un massimo fisso, una rigenerazione negativa e mostrarsi a tacche; non scende mai sotto zero. Il modello 47 della Forgia paga in una risorsa del catalogo.
- **Frontend**: contatore a tacche dove ci sono le barre (scheda, plancia di gioco, scontro); «Il tempo passa» elenca le abilità tornate pronte; la finestra «Risorse» del Master mostra interi e salva solo ciò che cambia.

## Cosa cambia al tavolo

L'elenco completo, con i numeri di ogni personaggio, è in [SCHEMA.md](../SCHEMA.md) §12, punti 30–36. In breve:

1. **La rigenerazione non si arrotonda più.** In un'ora fuori combattimento Kelvin recupera 1.116 HP invece di 1.140, Eric 3.204 invece di 3.180, Lock 72 invece di 60. Il KI di Corax sale di 16,83 a turno invece di 17. MP e SP a fine turno tengono il mezzo punto (Kelvin 136,5 MP invece di 137).
2. **Anche pochi secondi contano**, e dividere il tempo in pezzi non cambia il risultato.
3. **A schermo i numeri restano interi.** Una variazione sotto il mezzo punto si legge «+<1».
4. **Dare il KI come risorsa dà anche la statistica**, e viceversa.
5. **Il tempo fa tornare pronte le abilità in ricarica.**
6. **Il modello «Costo alternativo» costa 30 MP** e chiede di scegliere la risorsa.

Tutto il resto è identico.

## Verifica sui dati reali (24/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

- **Migrazione**: da nessuna revisione a `0010` e da `0009` a `0010`; `python -m migrations verifica` risponde «Tutto a posto» in tutti e due i casi.
- **Confronto delle risposte** (stesso copione dei passi 6a e 6b: schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore; 554 status, 3.547 righe di registro). Prima = programma di prima alla `0009`, dopo = programma nuovo alla `0010`. Le differenze sono solo queste:

  | Differenza | Quante | Decisione |
  |---|---|---|
  | campo nuovo `aspetto: "barra"` su ogni risorsa | 913 | D43 |
  | `turno` di una risorsa con i decimali (137 → 136,5; 17 → 16,83) | 29 | D38 |
  | nello stato del motore, il tipo di danno di uno status è un riferimento («Ignis» → «voce:19») | 87 | D41 |
  | modello 47 della Forgia e la sua prova nel motore | 42 | D43 |

  Tutto il resto è identico: numeri dei danni, registri, simulatore, elenco dei tipi di danno, dei, status. Nelle risposte delle API il tipo di danno si legge ancora con il suo nome.
- **Rigenerazione e ricariche**, PG per PG, prima e dopo: i numeri sono in SCHEMA.md §12. Un'ora in una volta e un'ora un minuto per volta danno lo stesso risultato per tutti gli otto personaggi.

## Test

- Backend: 657 test (633 di prima, alcuni aggiornati ai numeri nuovi, più 24 in `tests/test_passo6c1.py`).
- Frontend: controllo dei tipi senza errori, 64 test (invariati). Il contatore a tacche non ha ancora una risorsa reale su cui vedersi: va guardato a schermo quando ne esisterà una.

## Rimane da fare

- **Passo 6c-2**: D42, D47–D53 e gli effetti della plancia. *Fatto: [PASSO6C2.md](PASSO6C2.md).*
- **Una domanda sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 6c-1».
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6c-1».
