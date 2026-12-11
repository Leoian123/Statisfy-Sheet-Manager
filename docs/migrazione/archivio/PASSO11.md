# Passo 11 — Classi e razze

> **Cambiato dopo D61–D82.** «Tratto» e «dotazione» sono ora un solo campo, «vincolata»; titoli, talenti, classi e razze non hanno più modificatori diretti (un bonus è una passiva concessa); per le classi le concessioni vincolate valgono solo per la classe attuale; un talento non si possiede sotto la rarità della sua definizione. Vedi [D80_D82.md](D80_D82.md).

Applica [DECISIONI.md](../DECISIONI.md) D6, D13, D18, D59 e [SCHEMA.md](../SCHEMA.md) §3.7, §3.7b, §3.8, §4.5b, §4.8, §8b. Le scelte di costruzione sono le righe 900–926 di «Scelte tecniche». È costruito sopra il passo 9 (revisione `0018`), in parallelo al passo 10.

## Cosa è stato migrato

Revisione `0020` (precedente: `0018`, da portare a `0019` quando il passo 10 entra nello stesso ramo: cambia solo quella riga). Nessun valore salvato dei personaggi cambia.

- **Tre tabelle nuove**:
  - `classe`: la voce più `parent_id` (l'albero), `rarita` (una chiave, o vuota) ed `equip_iniziale` (gli oggetti con cui parte chi la sceglie alla creazione);
  - `razza`: solo la voce;
  - `pg_classe`: le classi acquisite da un personaggio, con il livello a cui le ha ottenute.
- **Quattro colonne nuove**, ognuna con la sua foreign key: `characters.razza_id`, `npcs.razza_id`, `forge_entries.classe_id`, `forge_entries.razza_id`.
- **Dati iniziali** (D6: gli elenchi del programma diventano dati di partenza):
  - quattro classi: Guerriero, Mago, Ladro, Chierico. Si scelgono alla creazione e portano l'equipaggiamento iniziale di prima. L'abilità iniziale è scritta nella descrizione;
  - dieci razze: Umano (anche «Umana», «Umani»), Elfo, Nano, Dragonide (anche «Dragonborn»), Drow, Svirfneblin, Duergar, Halfling, Elementale minore, Goblin. Nessun bonus.
- **Non si converte nulla delle schede** (D59): la classe scritta (`characters.classe`), la razza scritta (`profile.razza`, `npcs.race`) restano come sono, da leggere. Nessun personaggio riceve una classe o una razza. «Faro della Civiltà», «Domatore» e «Monaco» non sono nel catalogo: li crei tu quando li assegni (§8b).

## Cosa fa ora il programma

- **Il catalogo delle classi**: Mondo → Catalogo → Classi. Nome, descrizione, altri nomi, la classe di cui è la specializzazione, rarità, due caselle («si può scegliere creando un personaggio», «classe di incantatori»), «Cosa cambia ai numeri» e «Che cosa concede», come per i titoli.
- **Una specializzazione eredita dalla madre** (D18): bonus, concessioni e caselle della classe madre valgono anche per chi ha la figlia, una volta sola.
- **Il catalogo delle razze**: Mondo → Catalogo → Razze. Nome, descrizione, altri nomi, bonus e concessioni.
- **Sulla scheda**, sezione «Classi e razza»:
  - l'elenco delle classi acquisite, ognuna con il livello a cui è stata ottenuta. L'ultima è la classe attuale (D18);
  - la razza, una sola;
  - il Master dà una classe, ne corregge il livello, la toglie; sceglie, cambia o toglie la razza.
- **Scelta dal catalogo, con creazione al volo** (D6, §8b): nel campo si cerca fra le voci e i loro altri nomi. Un nome che non c'è nasce come abbozzo e viene assegnato con lo stesso gesto. Gli abbozzi si riconoscono nel catalogo.
- **Il giocatore propone** (richiesta `voce_catalogo`, D6, D13): per un suo personaggio sceglie una classe o una razza del catalogo, o ne propone una nuova. Il Master accetta, accetta collegandola a una voce che c'è già, o rifiuta. Finché non decide non esiste nulla.
- **La creazione del personaggio** legge le classi dal catalogo. Chi nasce riceve la classe (livello 1), il suo equipaggiamento iniziale e ciò che la classe concede «una volta».
- **I PNG**: la razza è una voce del catalogo. Si sceglie dall'archivio dei PNG; un PNG nato dai preset la prende dalla razza del suo preset.
- **La Forgia**: una classe o una razza create con il wizard nascono nel loro catalogo. La «classe di provenienza» diventa la classe madre; i modificatori di una razza diventano bonus fissi.
- **Nessuna regola legge più un nome**: «✓ Mago» nel wizard dell'incantesimo viene dalla casella «classe di incantatori», non dalla parola «mago» nel nome.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 900–912. In breve:

1. **Classe e razza scritte oggi sulle schede restano in grigio**, come dato di prima. Finché non le assegni dal catalogo, negli elenchi la classe è vuota.
2. **Un personaggio ha un elenco di classi**; l'attuale è l'ultima.
3. **Classi e razze possono dare bonus e abilità**, come i titoli.
4. **Un personaggio appena creato non ha più l'abilità iniziale scritta sulla scheda**: la riceve se la sua classe la concede nel catalogo. Oggi le quattro classi non concedono nulla.
5. **I giocatori propongono classe e razza**; decidi tu dalle Richieste.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db` (revisione 0011) e del database com'era prima di ogni revisione, aperti in sola lettura.

- **Migrazione**: in tutti e due i casi fino alla `0020`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Dopo la migrazione**, sulla copia del database reale: 4 classi, 10 razze, nessuna classe acquisita. Gli 8 personaggi hanno ancora la loro classe scritta (Domatore, Faro della Civiltà, Monaco, Guerriero, Guerriero, Ladro, Chierico, Mago) e nessuna razza del catalogo; i 4 PNG hanno ancora «Umana», «Umano», «Umano», «umano» e nessuna razza del catalogo.
- **Non ho rifatto il confronto valore per valore** dei passi precedenti (`p8_dump.py`). Nessuna classe e nessuna razza di partenza ha bonus, e nessun personaggio le riceve: i numeri non hanno motivo di cambiare. I campi nuovi delle risposte sono `classi`, `razza`, `classe_vecchia`; `classe` è vuota finché non assegni una classe.

## Prova nel browser

**Non fatta.** Le schermate nuove (i due editor, la sezione «Classi e razza», la creazione, la razza dei PNG, la richiesta fra le Richieste) passano il controllo dei tipi e i test delle funzioni pure, ma nessuno le ha aperte. Vanno guardate, anche a 375 punti di larghezza.

## Test

- Backend: i nuovi sono in `tests/test_passo11.py` (16): i dati di partenza, il catalogo delle classi con albero e rarità (cicli e rarità inventate rifiutati dal servizio **e dal database**), l'elenco delle classi di un personaggio, la creazione al volo, i tratti e l'eredità dalla madre, la casella «incantatori», la creazione per id, la razza di personaggi e PNG, i testi di prima (403 al giocatore, 422 al Master), la richiesta `voce_catalogo` con i tre esiti, la revisione 0020 avanti e indietro, su un database vuoto, senza import dell'app, con i valori di partenza uguali a quelli del seed.
- Test di prima aggiornati, per quattro motivi: la creazione indica la classe con l'id; i dati di esempio danno ai PG una classe del catalogo, e nei test di andata e ritorno fra revisioni si toglie prima di fotografare (come per i titoli); `classe` è un campo del Master rifiutato (403 al giocatore invece di 422); i test del catalogo usano nomi che il catalogo di partenza non ha.
- Frontend: controllo dei tipi senza errori (`tsconfig.app.json`, `tsconfig.node.json`), 123 test. I nuovi sono in `tests/classi.test.ts`.

## Rimane da fare

- **Quattro domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 11».
- **Assegnare classe e razza ai personaggi e ai PNG** dal catalogo: lo fai tu (D59, §8b).
- **Le abilità iniziali delle quattro classi** non sono nel catalogo delle abilità: vedi la prima domanda.
- **L'equipaggiamento iniziale di una classe si legge e basta**: si modificherà quando gli oggetti saranno entità (§5).
- **Il class up** (richiesta `class_up`, D18) resta nel contratto, non fatto.
- **Unire il passo 10**: `down_revision` della `0020` diventa `0019`; `_da_tratti`, `_fonti_registrate`, `models.py`, `main.py`, `serialize.py`, `Catalogo.tsx`, `Scheda.tsx` e i documenti condivisi sono toccati da tutti e due i passi. L'editor delle concessioni condiviso (`components/ConcessioniEditor.tsx`) è già quello del passo 10.
- **Contrazione** (D5): `characters.classe`, `profile.razza` e `npcs.race` si possono togliere alla fine.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 11».
