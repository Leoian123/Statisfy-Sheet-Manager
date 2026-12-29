# Scelte tecniche: La partenza del server (29/12) (6148–6153)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### La partenza del server (29/12) (6148–6153)

Le tensioni sono risolte con i principi TRIZ, indicati fra parentesi.

6148. **Il mondo di partenza nasce insieme alla campagna, una volta sola** (separazione nel tempo). Deve esserci al primo avvio, ma non deve tornare se il Master lo cambia: il segno che è già nato è la campagna stessa, senza una colonna in più.
6149. **La campagna nasce senza il nome del Master e lo prende quando il primo Master c'è** (azione differita): il server si avvia prima che esista un account.
6150. **La copia di sicurezza si fa a ogni avvio, non a un'ora fissa** (usare ciò che accade già). Un PC di casa a quell'ora può essere spento, mentre l'avvio c'è sempre prima di giocare, e prima delle migrazioni. Le vecchie si tolgono solo dopo aver controllato la nuova.
6151. **L'avvio si ferma se backend o frontend hanno modifiche fuori da un commit** (contromisura preventiva): programma e sviluppo stanno nella stessa cartella, e una revisione a metà arriverebbe sui dati veri. Si supera con `-Forza`.
6152. **Il server vero usa la porta 8010** (separazione nello spazio), così quello di sviluppo sulla 8000 può restare acceso.
6153. **Pezzi e progetti d'esempio non si caricano da soli** (risorsa già presente): il pulsante per gli esempi del crafting c'è già in Import/Export.
