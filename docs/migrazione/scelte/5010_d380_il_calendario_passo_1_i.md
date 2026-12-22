# Scelte tecniche: D380: il calendario, passo 1 — i calendari come dato (5010–5019)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D380: il calendario, passo 1 — i calendari come dato (5010–5019)

5010. **Una voce del catalogo** di tipo `calendario` (revisione 0086) con le sue righe: `calendario` (rapporto num/den, la data all'apertura come anno, giorno dell'anno da 0 e secondi del giorno, lo scarto della settimana, `principale`), `calendario_mese` (ordine, nome, giorni), `calendario_giorno` (la settimana) e `calendario_era` (dall'anno, all'anno o in corso). La revisione semina Aethermoor (principale) e il mondo reale; `calendari.assicura_seed` usa la stessa funzione della revisione.
5011. **La lettura è una funzione pura su una definizione**, in due copie: `app/calendari.py` (`data`, `secondi`) e `frontend/src/lib/calendario.ts`. I casi comuni (`frontend/tests/calendario.casi.json`, 54 date e 66 inverse) li verificano tutte e due le suite: cambiarne una vuol dire cambiare l'altra e rigenerare i casi. Lo schermo scrive le date da sé, senza chiedere al server.
5012. **`tempo.calendario(db, secondi)`** ora è `calendari.leggi`: `{secondi, testo, date}`. Tutte le rotte che davano `calendario: {secondi}` danno questa forma (missioni, inneschi, regni, orologio); senza calendari il testo è «Giorno N · hh:mm» come prima.
5013. **Le righe tengono il loro id** quando il Master rinomina o riordina (`_sostituisci` passa per nomi e ordini provvisori per non urtare i vincoli unici): chi indicherà un mese o un'era per id (i cicli, passo 5) non si rompe.
5014. **La settimana si salva come scarto**, non come giorno dell'apertura: il Master indica il giorno della settimana all'apertura e il server calcola lo scarto; cambiando i giorni il giorno dell'apertura resta lo stesso, se c'è ancora.
5015. **Le definizioni si leggono una volta** (`memo.di_catalogo`) e lo schermo le scarica una volta all'avvio (`AppData`, `ricaricaCalendari` dopo un salvataggio dell'editor).
5016. **I moduli con una data** (promemoria e orologio delle missioni, inneschi di reputazione e dei regni) la scrivono nel calendario principale (`components/DataGioco.tsx`): giorno, mese, anno e ora; senza calendari giorno dall'apertura e ora.
5017. **L'editor** è in Catalogo → Calendari: rapporto, apertura, mesi, settimana con il giorno dell'apertura, ere, principale e archivio, con la lettura dell'apertura e di adesso prima di salvare. Il principale non si archivia né smette di esserlo da sé: lo diventa un altro.
5018. **I test** sono in `backend/tests/test_calendari.py` e `frontend/tests/calendario.test.ts`.
5019. **Un'era finisce nell'anno in cui comincia la dopo** (`all_anno` escluso), come scrive l'ambientazione («Genesi 0–500, Guerre Divine 500–800»): con la fine compresa le ere di partenza si sovrapponevano e il calendario non si poteva risalvare (trovato nella prova a schermo). Così l'Era dei Regni (1250–1847) non copre il 1847, l'anno della Guerra della Primavera. I calendari viaggiano nell'export del catalogo (D355) come la scala della reputazione: tipo con tabella propria, mesi, giorni ed ere come righe.

