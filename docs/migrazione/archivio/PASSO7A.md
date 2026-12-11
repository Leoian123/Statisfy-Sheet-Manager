# Passo 7a — Il catalogo delle abilità

Prima parte del [piano del passo 7](PASSO7_PIANO.md). Applica [DECISIONI.md](../DECISIONI.md) D1, D3, D16, D20, D34, D36, D41, D59 e D60. Le scelte di costruzione sono le righe 194–212 di «Scelte tecniche».

## Cosa è stato migrato

Revisione `0013`. Nessun valore dei personaggi cambia. Le abilità scritte oggi sulle schede non si toccano e non entrano nel catalogo (D59).

- **Abilità**: nasce la tabella delle definizioni di base, una sola per tutti (D1).
  - Di ognuna: nome, descrizione, tipo, grado X, meccanica.
  - Solo i miracoli: il dio che li concede e i due numeri della potenza (D16).
  - Solo gli incantesimi: le sfere, in una tabella a parte. Il grado richiesto resta vuoto: «non stimato» (D3).
  - Solo le skill: la categoria, la sfera di cui è la conoscenza, la skill da cui deriva se è un ramo (D20).
- **Categorie delle skill**: una voce del catalogo per categoria (D60).
- **Dati di partenza**, provvisori: si cambiano dall'editor.
  - Dieci categorie: Generale, Combattimento, Difesa, Artigianato, Raccolta, Conoscenza, Lingua, Sociale, Classe, Sfera della magia. I doppioni delle schede sono «altri nomi»: Combat e Marziale portano a Combattimento, Language a Lingua.
  - La conoscenza di ogni sfera: dieci skill con il nome della sfera, senza meccanica.
  - «Gravità» è un altro nome della conoscenza di Spatium (D36).

## Cosa fa ora il programma

- **Editor del Master**, in Mondo → Abilità.
  - Elenca le abilità: si cerca per nome, altro nome o descrizione, si filtra per tipo e categoria.
  - Crea, modifica, archivia e riporta nel catalogo. Nulla si cancella.
  - Una modifica vale subito per chiunque conosca l'abilità: la definizione è una sola.
  - Per un miracolo mostra l'anteprima della potenza con Fede 0, 100, 500 e 1000.
  - Cura l'elenco delle categorie: aggiungere, rinominare, dare altri nomi, archiviare.
- **Regole per tipo**, imposte anche dal database.
  - Il nome è unico dentro lo stesso tipo: un miracolo «Cura» e un incantesimo «Cura» coesistono, due miracoli «Cura» no (D34).
  - Un miracolo ha sempre il suo dio; gli altri tipi non ne hanno.
  - C'è una sola conoscenza per sfera.
  - Un ramo deriva da una skill, eredita la sfera della sua radice e non può derivare da se stesso.
- **Meccanica per riferimenti** (D41).
  - Dentro la meccanica salvata nel catalogo un tipo di danno o uno status è il suo riferimento, non il nome.
  - I nomi si accettano solo dall'editor e dalla Forgia, e diventano riferimenti in un punto solo.
  - A schermo si leggono sempre i nomi.
- **La Forgia scrive nel catalogo.**
  - Una skill, un incantesimo o un miracolo salvati nella Forgia diventano anche una definizione del catalogo.
  - Vale anche per una richiesta di incantesimo approvata.
  - Se il nome c'è già nel catalogo per quel tipo, il wizard si ferma al passo del nome.
  - «Assegna a un PG» fa quello che faceva: scrive la copia sulla scheda. Passa al catalogo con il passo 7b.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 58–62. In breve:

1. **C'è una scheda nuova, Mondo → Abilità**, con il catalogo e le categorie.
2. **Ciò che crei nella Forgia finisce anche nel catalogo.** La risposta ha una riga in più.
3. **Due abilità dello stesso tipo non possono avere lo stesso nome.** Prima, per incantesimi e miracoli, era solo un avviso.
4. **Assegnare e usare le abilità resta com'era.** Schede, scontri e simulatore sono identici.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura alle 01:30, quando era alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0013`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte**, stesso copione dei passi 6a–6c-3 (schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore). Prima = programma di prima alla `0012`, dopo = programma nuovo alla `0013`. **Nessuna differenza** su 835.337 valori confrontati.
- **Le differenze volute**, su un'altra copia:

  | Passo | Risultato |
  |---|---|
  | Abilità sulle schede dopo la migrazione | 93 skill e 46 attive, come prima; nessuna è nel catalogo |
  | Catalogo dopo la migrazione | 10 categorie; 10 abilità, le conoscenze delle sfere |
  | Cercare «Gravità» fra le skill | trova la conoscenza di Spatium |
  | Categorie scritte sulle schede | Combat, Marziale → Combattimento; Language → Lingua; Tecniche e utilità → Generale; Knowledge → Conoscenza. Primaria e Arcana non hanno una categoria di partenza |
  | Un giocatore chiede il catalogo | rifiuto: «Operazione riservata al Master.» |
  | Incantesimo «Dardo Arcano» creato dall'editor, sfera Vis, danno Vis e Stordito | salvato con il riferimento alla sfera Vis e allo status Stordito; a schermo «Infligge … Vis a un nemico. Applica Stordito …» |
  | Un secondo incantesimo «dardo magico» (altro nome del primo) | rifiutato: «Esiste già: «Dardo Arcano»» |
  | Skill «Parata di Scudo» dalla Forgia, tipo Defense, assegnata a Kelvin | nella libreria, nel catalogo con categoria Difesa, e sulla scheda di Kelvin a Grado I come prima |
  | La stessa skill di nuovo dalla Forgia, dopo averla tolta dalla libreria | rifiutata al passo 1: «esiste già nel catalogo delle abilità» |
  | Archiviare «Parata di Scudo» | resta nel catalogo, archiviata; la scheda di Kelvin non cambia |

## Prova nel browser

Su un database di prova, come Master, guardando la pagina:

- Mondo ha la scheda «Abilità», fra Forgia e PNG.
- L'elenco mostra le dieci conoscenze delle sfere, in righe compatte; a destra le dieci categorie con i loro altri nomi.
- «Nuova abilità», tipo Miracolo, nome «Cura», dio Luxor, 50 e 0,1: sotto compare «Fede 0 → 50 · Fede 100 → 60 · Fede 500 → 100 · Fede 1000 → 150».
- «Crea»: il messaggio dice «Cura è nel catalogo», la riga compare nell'elenco con «senza meccanica».
- A 375 punti di larghezza non c'è scroll orizzontale.

Non provati nel browser: la finestra della meccanica dentro la scheda, archiviare, le categorie, il salvataggio dalla Forgia. Sono coperti dai test del server.

## Test

- Backend: 712 test (693 di prima, due aggiornati, più 19 in `tests/test_passo7a.py`).
- Frontend: controllo dei tipi senza errori, 75 test (69 di prima più 6 in `tests/abilita.test.ts`).

## Rimane da fare

- **Una domanda sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 7a»: quale dio concede «Cura».
- **Dare un'abilità del catalogo a un personaggio** (passo 7b). Fino ad allora la Forgia scrive ancora la copia sulla scheda.
- **Usare le abilità del catalogo** in scontro e da «Usa abilità» (passo 7c). Lì si decide anche come scrivere le abilità citate dentro una meccanica.
- **La potenza dei miracoli** si salva e si mostra, ma non entra ancora nei calcoli (passo 7d).
- **Il nome dell'abilità nell'origine di uno status** diventa un riferimento quando l'uso passa dal catalogo (passo 7c).
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 7a».
