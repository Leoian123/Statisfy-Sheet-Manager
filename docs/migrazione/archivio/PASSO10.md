# Passo 10 — Talenti

> **Cambiato dopo D61–D82.** «Tratto» e «dotazione» sono ora un solo campo, «vincolata»; titoli, talenti, classi e razze non hanno più modificatori diretti (un bonus è una passiva concessa); per le classi le concessioni vincolate valgono solo per la classe attuale; un talento non si possiede sotto la rarità della sua definizione. Vedi [D80_D82.md](D80_D82.md).

Applica [DECISIONI.md](../DECISIONI.md) D6, D18, D59 e [SCHEMA.md](../SCHEMA.md) §3.7, §3.7b, §3.8, §4.5b. Le scelte di costruzione sono le righe 800–815 di «Scelte tecniche». È costruito sopra il passo 9 (revisione `0018`).

## Cosa è stato migrato

Revisione `0019` (precedente: `0018`). Nessun valore salvato dei personaggi cambia.

- **Tre tabelle nuove**, com'è in SCHEMA:
  - `talento`: la voce più `rarita` (una chiave, o vuota);
  - `pg_talento`: il talento posseduto, con la rarità a cui lo si possiede. Il portatore è un PG o un PNG, esattamente uno: lo garantisce il database, come la coppia portatore–talento;
  - `roll_talento`: il talento allegato a un tiro, per id.
- **Il catalogo dei talenti nasce vuoto.** Nei documenti non c'è un elenco deciso da te, e D18 dice «uno per uno»: non ho inventato nulla. La domanda è in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), «Passo 10».
- **Non si converte nulla delle schede** (D18, D59): i 30 talenti scritti oggi (`characters.talents`) restano come sono, da leggere.

## Cosa fa ora il programma

- **Il catalogo dei talenti**: Mondo → Catalogo → Talenti. Nome, effetto (la descrizione), altri nomi, rarità. Si vede chi lo possiede, e a che rarità quando è diversa da quella del talento.
- **Un talento è la sua descrizione** (D18). Di suo non fa nulla in automatico. Nell'editor ci sono anche «Cosa cambia ai numeri» e «Che cosa concede», gli stessi dei titoli: se li compili valgono finché il personaggio possiede il talento, altrimenti restano vuoti.
- **Sulla scheda**, sezione Talenti: dai un talento del catalogo, scegli la rarità a cui il personaggio lo possiede (parte da quella del talento), la cambi dopo, lo togli. Il giocatore li vede.
- **Nessun talento è riconosciuto dal nome.** Prima il tiro riconosceva «Re dei Giochi» e proponeva il Bonus Fortuna al posto suo. Ora un talento si allega con il suo id e vale 0; il Bonus Fortuna è sempre una voce a parte, con il valore che la scheda calcola in quel momento.
- **I talenti scritti sulle schede** restano in fondo alla sezione Talenti, chiusi, come dato di prima. Non si modificano più, non si allegano ai tiri, non entrano in uno scontro.
- **I tiri** allegano un talento del catalogo che il PG possiede, per id; il nome si legge quando il tiro si mostra.
- **Il diario** propone i talenti del catalogo che il PG possiede e li indica per id. L'allegato resta una fotografia.
- **Scontri**: dalla scheda non entra più nulla. Un talento del catalogo agisce con i suoi modificatori e con le abilità che concede.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 800–807. In breve:

1. **I talenti sono un catalogo**, vuoto finché non li crei.
2. **I talenti di oggi restano leggibili** e non si toccano più: quelli veri li dai dal catalogo.
3. **Un talento non ha effetti automatici**, a meno che tu glieli scriva.
4. **«Re dei Giochi» non è più riconosciuto dal nome** nei tiri di Dante: il Bonus Fortuna si allega come voce a parte.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura, alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0019`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Cosa c'è nei dati**: 30 talenti scritti su 4 schede (Corax 20, Kelvin 8, Deniel 1, Dante 1). Nessuno ha una meccanica. Nessun tiro salvato ha un talento allegato, nessuna pagina del diario nemmeno. Dopo la migrazione le tre tabelle sono vuote.
- **Confronto delle risposte** (`p8_dump.py`, lo stesso copione dei passi 8 e 9: schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore, la morte). Prima = programma del passo 9 alla `0018`; dopo = programma nuovo alla `0019`.
  - **694.079 valori confrontati, nessuna differenza.**
  - Un solo campo presente da una parte sola: `talenti`, l'elenco nuovo, vuoto, sulle 22 schede lette.

## Prova nel browser

**Non fatta.** Ho compilato il frontend nuovo in una cartella di prova e avviato il server su un database di esempio (porta 8099): la pagina di accesso si apre. Mi sono fermato lì: per vedere le schermate serve accedere con un account, e non inserisco credenziali senza che me lo chieda tu.

Quindi non ho visto con i miei occhi né l'editor dei talenti né la sezione Talenti della scheda. Sono coperti dal controllo dei tipi e dai test delle loro funzioni; il comportamento del server dai test delle rotte. Da guardare la prima volta: Mondo → Catalogo → Talenti; scheda → Talenti → «+ Dai talento»; la larghezza a 375 punti della riga con i due menu.

## Test

- Backend: 881 test, tutti verdi. I nuovi sono in `tests/test_passo10.py` (22) e uno in `tests/test_master_edit.py`: il catalogo vuoto e senza conversioni, il catalogo per id, la rarità come chiave, dare e togliere, la rarità posseduta, i vincoli del database su portatore e coppia, un PNG come portatore, i modificatori nella funzione unica, uno status che prevale su un talento, tratti e dotazioni, la stessa abilità concessa da un titolo e da un talento, nessun riconoscimento per nome, i tiri, gli scontri, il diario, i talenti scritti sulle schede, una sola funzione per tabella, la revisione 0019 avanti e indietro, rieseguita e su un database vuoto.
- Test di prima aggiornati (3 file): i test sulle liste della scheda usavano i talenti come esempio e ora usano i famigli e le missioni; i tiri allegano un talento del catalogo.
- Frontend: controllo dei tipi senza errori (`tsconfig.app.json`, `tsconfig.node.json`), 120 test. I nuovi sono in `tests/talenti.test.ts`; `tests/attach.test.ts` prova che il nome non conta.

## Rimane da fare

- **Tre domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 10»: quali talenti entrano nel catalogo, a che rarità si riceve un talento, se un talento Unico ha un solo possessore.
- **Ricreare i talenti delle schede nel catalogo** e darli: lo fai tu (D18, D59).
- **Nel contratto, non fatti** (D18): punti talento, mercato, evoluzione, cosa concede un talento a ogni rarità (`concessione.rarita` resta vuota), libri abilità.
- **I PNG**: possono possedere talenti nello schema e nel servizio; manca la schermata.
- **Contrazione** (D5): `characters.talents` si può togliere alla fine.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 10».
