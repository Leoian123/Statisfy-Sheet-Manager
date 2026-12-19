---
name: rime
description: Manutenzione della base di progetto di STATISFY (CLAUDE.md, guida, decisioni, scelte tecniche, REGOLE, studi, rimandi dal codice). Toglie le regole e i rimandi rotti, tiene tutto coerente anche con ciò che il giro stesso cambia, e lascia il programma stabile. Usa il TRIZ per le contraddizioni e il versioning (ramo, misure prima e dopo, cricchetto) per non perdere nulla. Si usa con /rime [ambito].
argument-hint: "[tutto | scelte | rimandi | claude-md] — senza argomento: tutto"
disable-model-invocation: true
---

# /rime: la manutenzione della base di progetto

Il nome viene da RIME, il metodo con cui alla DEC hanno rimesso in ordine XCON quando le sue diecimila regole non si
potevano più controllare. Questa skill però non fa solo quello: applica il TRIZ e il versioning a tutta la base di
progetto.

## La tensione da risolvere

Un giro di `/rime` deve ottenere tre cose insieme:
1. **togliere quante più regole rotte possibile**: rimandi a decisioni, scelte, file o righe di codice che non
   esistono, numeri usati due volte, documenti chiusi lasciati fra quelli vivi, registri che nessuno riesce più a
   leggere;
2. **tenere coerenti tutte le regole**, anche rispetto a ciò che il giro stesso cambia: se sposti un file, chi lo
   cita va aggiornato nello stesso giro;
3. **lasciare il programma stabile** e il `CLAUDE.md` conforme alle pratiche di Anthropic: corto, solo ciò che vale
   in ogni sessione, il resto dietro un rimando.

**La contraddizione fisica (TRIZ).** La base deve cambiare, perché ciò che è rotto va tolto. Ma non deve cambiare,
perché i numeri non cambiano, il testo di una decisione non si riscrive (CLAUDE.md §3) e ciò che è chiuso resta come
storia (D263). Si risolve con le separazioni:

| Separazione | Applicata qui |
|---|---|
| **Nello spazio**: il contenuto da una parte, i rimandi dall'altra | Il **testo** di una decisione o di una scelta non si tocca. Un **rimando** rotto dentro quel testo (un prefisso sbagliato, un file spostato) si corregge, e la correzione si annota nel registro del giro. |
| **Per stato**: ciò che è vivo da ciò che è storia | Un documento realizzato o superato va in `archivio/` (Guida §2). I rimandi rotti dentro la storia sono avvisi, non errori. |
| **Per livello**: l'indice sopra, il dettaglio sotto | Un registro che cresce diventa un indice corto più un file per blocco. È lo stesso principio del CLAUDE.md, che rimanda invece di contenere. |
| **Nel tempo**: prima e dopo, su un ramo | Si lavora su un ramo apposta, con una misura prima e una dopo. Nessuna categoria di errori può crescere (cricchetto). |
| **Intermediario** al posto del cambio | Un numero usato due volte non si rinumera: un'indicazione nell'indice dice quale blocco intende ogni rimando. |

**Precedenti (da ricerca, 15/12/2026).**
- RIME/XCON: la conoscenza è divisa in moduli con un compito ciascuno.
- Ripple-Down Rules: una correzione si attacca al punto che ha sbagliato.
- La verifica delle basi di conoscenza (Preece): trova doppioni, conflitti, rimandi senza destinazione e regole mai
  raggiunte.
- ADR con stato «superata da».
- *Knowledge as code*: la verifica è un programma, e un umano approva.
- Le pratiche sul CLAUDE.md: corto, *progressive disclosure*, rimandi `file:riga` invece di copie.

Le skill pubbliche che esistono (kb-prune, doc-consolidation, claudemd-maintainer) fanno una parte di questo, ma
nessuna conosce i numeri immutabili, la divisione game design / tecnica o la storia voluta di questo progetto.

## Che cosa non si fa mai

- **Non si cambia un numero** di decisione o di scelta, e non si riscrive il testo di una decisione. Si correggono
  solo i rimandi rotti, e ognuno va nel registro del giro.
- **Non si scrive in `DECISIONI_GAME_DESIGN.md`**, se non per correggere un rimando rotto. Le regole del gioco le
  decide l'autore. Se una contraddizione fra due regole del gioco si scioglie solo decidendo, la si annota come
  domanda in `DOMANDE_IN_SOSPESO.md`.
- **Non si modifica un artefatto** (CLAUDE.md §6).
- **Non si tocca il DB vero.** Ogni comando che apre un DB va con `STATISFY_DB_URL` su un file fuori da `backend/`.
- **Non si fa push, merge o cambio di ramo** senza l'ok dell'utente. Il giro avviene su un ramo `rime` (o su quello
  che l'utente indica), creato dal ramo che l'utente nomina.
- **Non si cambia una regola di processo da soli.** Un cambio a «come si lavora» (CLAUDE.md, «Processo») entra come
  decisione di processo nuova, con il numero successivo, segnata **Da confermare** finché l'autore non la approva.

## Lo strumento

`backend/scripts/coerenza_base.py` misura la base. Si lancia da `backend/` con
`.venv\Scripts\python -m scripts.coerenza_base` (`--tutto` per ogni riga, `--json` per confrontare due giri,
`--categoria X` per una sola categoria). Ha due livelli:
- **rotto**: va a zero. Fuori dalla storia lo vuole a zero `tests/test_coerenza_base.py`.
- **avviso**: si riduce quando costa poco. Comprende i rimandi rotti nella storia, i budget del CLAUDE.md e della
  guida, e le scelte più lunghe di un paragrafo.

Se trovi un'anomalia che lo strumento non vede, prima aggiungi il controllo, poi la correggi. Così il giro dopo la
ritrova da solo.

## Il giro, passo per passo

1. **Il ramo.** `git switch -c rime <ramo di partenza>`. Senza indicazioni dell'utente, il ramo di partenza è quello
   con più commit non uniti (`git rev-list --count`), e va detto nel resoconto. Elenca anche i rami e i worktree
   aperti (`git worktree list`, `git branch -vv`) che toccano i file che sposterai: dopo uno spostamento grande
   faranno conflitto all'unione, e il resoconto deve dirlo.
2. **La misura di prima.**
   - Lancia i test backend completi e salva il risultato.
   - Lancia `coerenza_base --json > <scratch>/prima.json`, fuori dal repo.
   - Annota le righe di `CLAUDE.md` più la guida importata e i file più grandi di `docs/` (`wc -c`).
3. **L'inventario.** Fai una tabella con categoria, quante, un esempio, la causa. La causa si cerca con
   `git log -S`/`-G` sul numero o sul nome, non si indovina.
4. **Il TRIZ per categoria.** Per ognuna scrivi in una riga la contraddizione e la separazione che la scioglie,
   partendo dal catalogo qui sotto. Se una categoria non è nel catalogo, aggiungila alla skill alla fine del giro.
5. **Le correzioni, a gruppi.**
   - Un gruppo è una categoria o uno spostamento.
   - Dopo ogni gruppo rilancia `coerenza_base`. Nessuna categoria rotta deve crescere, e se cresce si torna indietro.
   - Un commit per gruppo, in italiano, che dice che cosa e perché.
6. **La coerenza all'indietro.** Per ogni file spostato, rinominato o diviso nel giro, cerca chi lo cita: nome del
   file, numeri, ancore. Aggiorna anche quelli. Ripeti il passo 5 finché `coerenza_base` non trova più niente di
   nuovo (punto fisso).
7. **Il CLAUDE.md.**
   - Contiene solo ciò che vale in ogni sessione.
   - Ciò che serve solo per una parte del repo va in `.claude/rules/<tema>.md` con `paths:` (come `frontend.md` e
     `migrazioni.md`).
   - Ciò che serve solo per un compito va in una skill.
   - Budget: CLAUDE.md più la guida sotto 200 righe quando si può, la guida sotto 100 (Guida §7).
   - Ogni rimando punta a `file:riga` o a un file, non copia.
   - Non si toglie una regola che vale per ogni sessione solo per stare nel budget.
8. **La misura di dopo.**
   - `coerenza_base --json > <scratch>/dopo.json` e confronto per categoria. Se nel giro lo strumento è cambiato,
     rifai anche la misura di prima con lo strumento finale sul commit di partenza (`git worktree add`), altrimenti
     il confronto mescola due righelli.
   - I test backend completi: gli stessi fallimenti di prima o meno. Se serve, anche `npx tsc -b` da `frontend/`.
   - Per ogni spostamento, la prova che non si è perso testo. Per esempio: la concatenazione dei file nuovi uguale
     alla sezione vecchia, a meno dei rimandi corretti.
   - `git diff --stat` dal ramo di partenza.
9. **Il registro del giro.** `RIME.md` è un documento di storia per lo strumento: può citare i rimandi rotti che ha
   corretto. Aggiungi una sezione a `docs/migrazione/RIME.md` con:
   - data, ramo di partenza e commit;
   - la tabella prima e dopo;
   - le correzioni ai rimandi dentro testi immutabili, una riga ciascuna;
   - le decisioni di processo nuove, Da confermare;
   - ciò che resta e perché.

   Al massimo 40 righe: il dettaglio sta nei commit.
10. **Il resoconto all'utente.** Spiega:
   - che cosa è stato tolto, con i numeri di prima e dopo;
   - che cosa resta aperto;
   - le domande per l'autore;
   - il ramo e come provarlo.

   Non dichiarare il giro chiuso se i test sono peggiorati o se una categoria rotta è cresciuta.

## Il catalogo delle risoluzioni

| Categoria | Causa tipica | Risoluzione |
|---|---|---|
| `decisione_inesistente` | Il prefisso sbagliato: «D3950» per «scelta 3950» | Correggi il rimando e annotalo. Per un numero futuro scrivi «Dnnn e seguenti», con il primo numero libero. Negli altri casi cerca con `git log -S`, e chiedi solo se non trovi nulla. |
| `parte_inesistente` | Si cita `Dn-T` ma la decisione non è stata divisa | Cita `Dn`. |
| `scelta_inesistente` | Il blocco sta in un file di passo in `archivio/` con un altro formato | Lo strumento legge anche `**N — `. Se manca davvero, trova il blocco con `git log -S'N. **'`. |
| `numero_riusato` | Due lavori paralleli hanno usato lo stesso blocco | Non rinumerare. Elenca il numero nella tabella «Numeri riusati» dell'indice delle scelte, e i rimandi vivi nominano il blocco. |
| `scelta_doppia` | La stessa scelta scritta due volte nel registro | Tieni la prima; la seconda diventa un rimando. Se i testi sono diversi, è un `numero_riusato`. |
| `link_rotto` | Un file spostato, o un link con gli spazi codificati | Aggiorna il percorso. Per un file tolto, in un documento vivo togli il link e lascia il nome. Nella storia non si tocca. |
| `codice_inesistente`, `riga_inesistente` | Il codice è cambiato dopo il documento | In un documento vivo, leggi il codice e punta al file che oggi fa la cosa. In un passaggio «Com'era» togli i backtick: per convenzione un percorso fra backtick è un rimando vivo. Nelle decisioni è solo un avviso (testo immutabile). |
| documento chiuso fuori da `archivio/` | Un piano o uno studio «Realizzato» o «Superato» | Spostalo in `archivio/` con `git mv` e aggiorna chi lo cita (passo 6). |
| `decisione_fuori_indice`, `indice_senza_decisione` | L'indice `DECISIONI.md` non è stato aggiornato | Aggiungi o correggi la riga dell'indice. Per due intestazioni con lo stesso numero, chiedi. |
| `documento_omonimo` | Uno studio nuovo con il nome di uno già chiuso | Rinomina il più recente con `git mv`, se il vecchio è citato nelle decisioni, e aggiorna chi lo cita. |
| `domande_fuori_registro` | Una spec o uno studio nuovo, e le sue domande restano solo lì | Aggiungi una riga nella sezione «Spec e studi» di `DOMANDE_IN_SOSPESO.md`: documento, domande aperte, stato. Le domande non si copiano. Se sono chiuse, scrivi da quali decisioni. |
| registro che cresce senza fine | Ogni lavoro aggiunge e nessuno toglie (`scelta_lunga`, file sopra i 200 KB) | Un indice corto più un file per blocco in `docs/migrazione/scelte/`. Le scelte nuove sono una riga. Le scelte non si cancellano: un blocco chiuso resta nel suo file. |
| `budget_claude_md`, `budget_guida` | Regole buone ma non universali | Spostale in `.claude/rules/` con `paths:` o in una skill, e lascia un rimando di una riga. |

## Le insidie già incontrate

- **Le prenotazioni di numeri.** Un documento può riservare «Dn e seguenti» per decisioni ancora da scrivere. Se il
  giro prende un numero nuovo (una decisione di processo), la prenotazione va spostata. Lo strumento la segnala come
  `prenotazione_occupata`.
- **Le intestazioni che mentono.** L'intervallo scritto nel titolo di un blocco può essere più stretto dei numeri che
  contiene (il blocco 5820 «5820–5829» arriva a 5846). Non si corregge il titolo: l'indice riporta l'intervallo vero.
- **I testi immutabili.** Sono decisioni, scelte e `INVENTARI.md`. Un percorso di codice che lì non esiste più è storia,
  non un errore. Un rimando che punta al posto sbagliato (un prefisso, un file spostato) invece si corregge.
- **I falsi positivi dello strumento.** Prima di correggere cento righe uguali, guardane tre. Per esempio: link con
  `%20`, titoli di blocco che cominciano con «D354, …», esempi nella skill stessa. Se è lo strumento a sbagliare,
  correggi lui.

## Quando fermarsi e chiedere

- Due regole vive si contraddicono e nessuna delle due è chiaramente più recente: è una domanda per l'autore.
- Una correzione cambierebbe il comportamento del programma oltre a un commento o a un documento: si chiede prima
  (CLAUDE.md §3).
- Il giro ha già toccato più di circa 150 file: fai il commit, scrivi il resoconto e proponi il giro seguente.
