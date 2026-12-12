# Sessione 01: i rilievi

Ci sono tre punti di vista sugli stessi 200 turni:
- **Supervisor**: misura il delta fra aspettativa, narrato e strumento. Ha fatto quattro punti (turni 50, 100, 150, 200).
- **Master**: Alfred, l'assistente nel programma (125 ordini), più l'Auto-GM.
- **Steve**: il giocatore novizio.

I testi completi:
- i rapporti del Supervisor: [supervisor.md](supervisor.md) (turno 50), [supervisor-punto-100.md](supervisor-punto-100.md),
  [supervisor-punto-150.md](supervisor-punto-150.md) e [supervisor-fine-200.md](supervisor-fine-200.md);
- i resoconti di tutti i 125 ordini in [alfred.md](alfred.md);
- il registro della partita: `reports/Tavolo/2026-12-07 Prima serata/registro.md`.

Il racconto dei turni è in [resoconto.md](resoconto.md). La prima parte di questo file vale per l'intera partita; la
seconda è il bilancio scritto al turno 50.

# La partita intera (turni 0–200)

## Le misure

| Misura | 0–50 | 51–100 | 101–150 | 151–200 |
|---|---|---|---|---|
| Fatica media di Steve (1–5) | 2,2 | 1,9 | 2,4 | 1,7 |
| Fatica media di Alfred (1–5) | 2,6 | 2,7 | 2,4 | 2,4 |

Aiuti chiesti da Steve al Master sul programma: circa 40 in tutta la partita, 8 negli ultimi 50 turni. La fatica bassa
della fine viene in parte dai turni di sola scena, e dal turno 179 l'Auto-GM ha detto a Steve dove guardare (vedi
«Errori del banco»).

## Classifica dei rilievi (i più forti in cima)

| # | Rilievo | Ripetizioni | Stato a fine partita |
|---|---|---|---|
| 1 | **Il giocatore non ha un elenco delle persone che conosce**, né un posto per indizi e promesse. La visione esiste, ma non porta il PNG davanti al giocatore: al turno 182 Steve cerca Liria in sei posti. | circa 15 richieste | Manca; non deciso |
| 2 | **I tiri liberi non hanno soglia, modificatore, caratteristica né verdetto.** Il Master conta i bonus a voce e inventa le soglie. | circa 22 tiri | Ramo `tiro-matematica`, non unito |
| 3 | **Lo scontro ha solo il turno base**: nessun colpo non letale, nessun gesto, nessun oggetto. «Mi pesa dover scegliere fra uccidere e non fare nulla» (turno 160). | circa 18 | Regole decise l'8 dicembre; non costruito |
| 4 | **Compagni, prigionieri e nomi dei PNG.** Un PNG non si porta con sé, e il nome non si cambia quando la storia lo rivela (Liria, Ilian). | circa 18 | Il server accetta già il nome: manca solo il campo nell'interfaccia |
| 5 | **Il giocatore non dà oggetti ai PNG.** «Passa» va solo ai PG; il Master fa la stessa cosa con «Sposta». | circa 16 | Ramo `offerta`, non unito |
| 6 | **L'EXP non ha un gesto**: si riscrive la percentuale, senza motivo né registro, con il tetto a 100 e senza bonus. | circa 17 | EXP del finale decisa; non costruita |
| 7 | **Il testo degli oggetti non si legge** (lettere, la mappa, la runa), né il peso del singolo oggetto. | circa 13 | Ramo `scheda-oggetto`, non unito |
| 8 | **Missioni**: nessuna offerta senza titolare, modello e partecipazione che si separano senza avviso, finali che non dicono quali obiettivi li accendono, chiusura che non dice con quale finale. | circa 22 | Offerta nel ramo; il resto aperto |
| 9 | **Orari**: le Novità e il Registro usano l'ora vera, le missioni quella del mondo, e «Prossimamente» segna sempre un'ora in più. | circa 17 | Da verificare nel codice |
| 10 | **«Il tempo passa»**: i chip dei PG non si leggono, manca un «fino a», gli eventi del calendario non scattano. | circa 18 (Alfred) | Deciso in parte |
| 11 | **Status** che non dicono che cosa fanno, durate incoerenti; Silenzio non è uno status; uno status non si rivela. | circa 15 | Fra i difetti aperti |
| 12 | **Scontro e scheda con due copie delle risorse** (la pozione bevuta non entra nello scontro). | 8 | In parte in D502 |
| 13 | **«Improvvisa un incantesimo»** legge «Danno» qualunque cosa si scriva, e le sfere scelte non si distinguono. | 5 turni, blocca | Nuovo |
| 14 | **La sessione scade dopo 12 ore**, a metà partita, e il giocatore non rientra da solo. | 1 episodio, blocca | Deciso; non costruito |
| 15 | **Organizzazioni e reputazione**: nessun regno né visibilità, Casata Electrum doppia, la reputazione in un posto nascosto. | circa 9 | Deciso in parte |

Il dettaglio, con i turni che provano ogni riga e i punti del codice verificati, è in
[supervisor-fine-200.md](supervisor-fine-200.md).

## Le cinque fasce, in una riga ciascuna

| Fascia | Il più grave a fine partita |
|---|---|
| 1. UI e UX | La sessione che scade senza avviso e «Improvvisa», dove ciò che il giocatore scrive non conta e ciò che conta sta nascosto. |
| 2. Profondità e fruibilità del dato | Il programma sa più di quanto mostri: la visione c'è e l'elenco delle persone no; lo status agisce e non lo dice; le ore vengono da due letture diverse. |
| 3. Creare entità e agire al tavolo | Ordini sempre più lunghi (70–95 passi) per le doppie scritture fra modello e partecipazione, l'EXP a mano e i dati senza posto: compagni, posizione, deposito, nome. |
| 4. Bilanciamento | La stima «Mortale» smentita dall'esito, le EXP delle missioni e le soglie dei tiri decise al momento, l'avanzo di EXP perso. |
| 5. Funzioni nuove | «Chi conosco» per il giocatore, la scelta dell'effetto in Improvvisa, un legame PG→PNG con ruolo, un gesto EXP, un deposito di oggetti, eventi del calendario che scattano. |

## Da non toccare

- **Le Novità**: trovate da Steve senza aiuto, sono la prima cosa che gli è piaciuta. Mancano ancora il finale delle
  missioni chiuse, le organizzazioni e gli obiettivi, e «Segna lette» dovrebbe chiudere il pannello.
- **Le missioni con «Me la prendo»**: si leggono e si prendono in due clic.
- **I finali che si accendono da soli** quando la condizione è vera.
- **Il Diario e il Racconto della sessione**: veloci, con la data di gioco proposta da sola.
- **Il level up fatto dal giocatore**, che resta dopo il ricaricamento (l'anteprima però sbaglia l'Evasione).
- **Silenzio con la stima prima del lancio** e il backlash che arriva come status.
- **Lo status che scade da solo** e **«Sposta» del Master** fra PNG e PG.

## Master (Alfred e Auto-GM)

**Alfred**, nei 100 ordini della seconda parte, ha perso più tempo su:
- l'EXP da riscrivere a mano (ordini 113, 122, 124);
- obiettivi e finali da scrivere due volte, nel modello e nella partecipazione (ordini 121, 122, 124);
- i chip di «Il tempo passa», che spostano Vesper dopo «Nessuno» (quasi ogni ordine di tempo);
- i PNG del generatore, con bozze casuali da riscrivere, genere sbagliato e nessun campo per l'aspetto o il nome;
- i posti nascosti: la reputazione, l'overcast nello storico dell'abilità, la visione per campi.

**L'Auto-GM (il regista)** ha deciso a voce cose che il programma non sa: le soglie dei tiri liberi (DEX × 2, INT × 2),
il verso dei bonus con «Sotto», le EXP delle missioni, il tetto al 100%, la Corona di Mysteria. Sono tutte fra le
domande al Master qui sotto.

### Errori del banco (non sono difetti del programma)

1. L'ordine 125 è partito insieme al turno 199, non prima.
2. Al turno 195 l'alba è stata raccontata prima di far avanzare l'orologio.
3. Alla creazione della Prima Voce la visione per Vesper è stata dimenticata (turno 181).
4. Al turno 162 l'Auto-GM aveva promesso tre uomini di Ottone per la luna nuova, e al turno 174 li ha negati.
5. Dopo il turno 179 l'Auto-GM ha detto spesso «guarda le Novità» o «guarda la missione», contro la regola «cerca».
   Solo i turni 152–155 e 185 sono prove pulite delle Novità e di «Me la prendo».
6. La sessione del Master è scaduta all'ordine 104, e la correzione di `confirm()` si è persa con una ricarica.

Altri artefatti della simulazione: le attese di 5–10 secondi sentite da Steve (il server risponde in 5–330 ms), il
limite di azioni per turno di Steve, il pannello del browser chiuso e riaperto.

## Steve (il giocatore)

**Bilancio della serata** (turno 200):
- Gli sono piaciute di più le **Novità**, le **missioni** e il **Diario**.
- Gli hanno pesato di più **le persone** (nessun elenco, nessuno scambio con i PNG, legami vuoti), **lo scontro e
  l'improvvisazione** (nessuna mossa non letale, «Improvvisa» che legge «Danno») e **i tiri a mano**, più le ore
  diverse dal racconto e la sessione scaduta.
- Tornerebbe a giocare: «Sì. Il mondo e la storia mi tengono dentro.»

Nelle sue parole: «Mi dicevi "è un limite del programma" troppe volte. Con quelle risolte, mi divertirei di più.»

Il Supervisor conferma quasi tutto il bilancio. Smentisce due punti come dati del programma: le attese lente (sono del
banco) e la pagina che non si aggiorna (nessun valore vecchio letto dal turno 145).

## Domande al Master (aperte a fine partita)

1. **Avanzo di EXP oltre il 100%**: passa al livello dopo, come per il famiglio (D452)?
2. **Bonus EXP** (1,1%): vale anche per l'EXP data dal Master o dal finale?
3. **Soglia del tiro libero**: DEX × 2 e INT × 2 sono stati decisi al momento. È un valore di partenza che il programma
   può proporre, o resta sempre del Master?
4. **Modificatori con «Sotto»** (19 − 15 = 4; i malus si sommano), e che cosa danno «Critico» e «Supercritico» in un
   tiro libero.
5. **Caratteristica del tiro**: la dice il Master caso per caso?
6. **Corona di Mysteria e Corona di Valeria**: una moneta sola o due? Per la lore 1 Corona di Mysteria vale 2,3.
7. **Silenzio**: solo su di sé o anche su altri? L'overcast a ogni lancio va tolto, o Vesper deve studiare Ventus?
8. **Organizzazioni**: si possono nascondere e rivelare? Che legame c'è fra un seggio di regno e un'organizzazione?
9. **Reputazione**: quanto vale un cambio «moderato», e il giocatore deve vedere la scala o il motivo?
10. **Visione «tutto» di un PNG**: quali campi vede il giocatore?
11. **Status di un PNG**: si rivela al giocatore, e come?
12. **Esito della missione**: un finale alternativo senza paga è «riuscita»? Gli obiettivi di una strada alternativa
    devono comparire fra le cose da fare?
13. **EXP decise al momento** (missioni +20, +15, +10, +15; scontro +11 contro una stima di 14): da confermare.
14. **Iniziativa**: «Vesper 25» nell'ordine di turno e «Iniziativa 12,4» nella scheda sono due grandezze o un difetto?
15. **Carico e deposito**: superare il carico massimo ha un effetto? Un oggetto lasciato in una stanza va rappresentato?

## Per la prossima partita

- **Prima di giocare**, unire i rami della sessione parallela (`scheda-oggetto`, `tiro-matematica`, `offerta`,
  `layout-stabile`, `lato-master`) e rinnovare la sessione.
- **Da provare per primi**: leggere un oggetto, un tiro libero con soglia ed esito, dare a un PNG, una missione offerta
  da un PNG, un colpo «per stordire», Silenzio come status, Improvvisa corretta.
- **Banco**: l'ordine sempre prima della scena; dire «cerca», mai «guarda le Novità»; controllare che il racconto non
  contraddica le promesse già fatte.

# Il bilancio al turno 50

### Supervisor (turno 50)

Ha fatto 30 rilievi, verificati nel codice dove possibile. I tre più gravi:

1. **Due strade per agire in scontro.** La plancia del giocatore e lo Scontro tengono turni separati: il Colpo Furtivo usato dalla plancia non è entrato nello scontro (turni 32–36). *Blocca.*
2. **Due chiusure.** «Chiudi incontro» dà l'EXP e lascia aperto lo scontro, che impedisce di avviarne un altro; «Chiudi scontro» dà +0% se nessuno è caduto. *Blocca.*
3. **Il «non visto» non entra nello scontro.** Il Colpo Furtivo fa sempre 17, e il critico l'ha corretto il Master a mano. Lo status Invisibile esiste, ma non si dà dallo Scontro. La posizione «Elevato» è solo un'etichetta.

Gli altri, per fascia:

- **UI/UX.**
  - La fuga di un nemico esiste, ma è nascosta dietro «Correggi».
  - «Passa» e «Butta» sono solo icone.
  - La missione chiusa sparisce dalla scheda.
  - La creazione perde le scelte se si ricarica la pagina.
  - Il «Conferma» si sposta e c'è un avviso «Scegli un bersaglio valido» che resta anche dopo la scelta.
  - Termini senza glossario.
  - Fra i bersagli compaiono tutti i PNG del mondo.
- **Dato.**
  - Il d100 non si vede mai, anche se il server lo restituisce (`tiri_usati`).
  - La scheda non avvisa dei cambiamenti: oggetti, EXP, tempo, missioni.
  - Il registro di Corvino si legge solo nel tooltip.
  - Un tiro libero non ha soglia.
- **Creazione e azione al tavolo.**
  - Nella chiusura di una missione non c'è l'EXP.
  - «Il tempo passa» ha una selezione dei PG ambigua: alla prima prova ha curato sei PG.
  - La rettifica chiede il totale e non il danno, e non accetta una nota.
  - Le famiglie e i livelli pescati non hanno senso.
- **Bilanciamento.**
  - Il Colpo Furtivo ha tre regole diverse e, contro chi vede, l'attacco base lo domina.
  - La fuga vale l'EXP piena dall'incontro e zero dallo scontro.
  - «Mortale» è stato smentito dall'esito.
  - Il Ladro riceve le frecce senza arco.
- **Funzioni nuove** (pezzi, non casi):
  - le condizioni d'ingresso e la posizione come dati;
  - gli avvisi al giocatore;
  - l'EXP nei finali;
  - il testo leggibile degli oggetti;
  - le uscite di oggetti verso un PNG o un luogo;
  - un legame fra organizzazioni;
  - la famiglia;
  - un animale al seguito;
  - il «fino a» del tempo.

**Da non toccare:**
- «In blocco»;
- la Formula al passaggio del mouse;
- la creazione guidata;
- la carta del regno;
- il registro dello scontro e il Racconto della sessione;
- il Diario privato;
- la Rettifica;
- la protezione dei livelli 1–2.

Il Supervisor ha 11 domande di regola per il Master: Colpo Furtivo, posizioni, EXP della fuga e delle missioni, tiri fuori scontro, dotazione del Ladro, livelli dei PNG, stima «Mortale», riposo, fama, e le decisioni dell'Auto-GM da confermare. Il testo completo è in [supervisor.md](supervisor.md).

### Master (Alfred e Auto-GM)

**Alfred, bilancio della serata** (ordine 25, fatica complessiva 3):

- Le cinque cose che gli hanno fatto perdere più tempo:
  1. Il tempo che passa (ordine 10) ha curato sei PG invece di uno.
  2. Lo scontro dei topi non si chiudeva (ordini 12–13).
  3. I turni si aggiornano in ritardo e il d100 non si vede (ordini 14–19).
  4. Oggetti e mulo (ordine 21): il testo da leggere sta solo nella descrizione, e il mulo non c'è nel Bestiario.
  5. Chiudere una missione già aperta (ordine 24): ha dovuto ricreare il finale, e l'EXP non ha un posto.
- Che cosa ha funzionato:
  - «In blocco» per i PNG;
  - «Dai oggetto» e il catalogo;
  - la Rettifica e i messaggi del sistema.
- I pezzi mancanti, in ordine di priorità:
  1. l'uscita «fuggito» da uno scontro;
  2. posizione e vantaggio con effetto nell'anteprima;
  3. EXP e premi nella chiusura della missione;
  4. un testo leggibile negli oggetti;
  5. un animale al seguito;
  6. un «fino a» e un'attività «viaggio» quando passa il tempo;
  7. i giorni della settimana nel calendario;
  8. il d100 nel registro e gli avvisi al giocatore.

**L'Auto-GM (il regista), dal banco:**

- Ha dovuto decidere a voce tre cose che il programma non sapeva:
  - il critico del Colpo Furtivo, corretto a mano;
  - la fuga dei lupi, rimasta solo narrata;
  - il «giovedì», che il calendario non conosce.
- La verifica sul DB del tavolo dopo il turno 50 dà Vesper Lv 1, EXP 28%, 340/190/200. Le differenze viste da Steve (287 contro 340, 18% contro 28%) sono quindi ritardi della vista, non dati persi.
- Banco da sistemare per la prossima partita:
  - le conferme del browser, che il pannello annullava fino al turno 31;
  - il pannello che si nasconde da solo;
  - nel file di Steve, la citazione del «link d'invito» (già tolta).

### Steve (il giocatore)

**Bilancio della serata** (turno 50):

- Le tre cose che gli sono piaciute di più:
  1. Il programma segue la scena: i PNG sono nella plancia e il registro dello scontro dice che cosa succede.
  2. Il Diario con il Racconto della sessione, e le Formule che spiegano da dove viene un numero.
  3. La creazione del personaggio, chiara e tutta sotto gli occhi.
- Le tre che gli sono pesate di più:
  1. Master e programma non si parlano in tempo reale: Vita diversa fra scheda e «Gioca», oggetti e missioni che compaiono o spariscono senza avviso, il F5 continuo, il registro che non si apre.
  2. Comandi che si spostano o non si vedono: «Conferma», il menu della posizione, «Passa», due schermate di scontro con turni diversi.
  3. Numeri senza spiegazione: «Tira e applica» o «Tiro io», «Sopra/Sotto», «Gravemente ferito», il 68 senza soglia, «Butta» per dare, il Colpo Furtivo che fa 17 come un colpo normale.

Ha chiesto aiuto al Master sul programma 13 volte. La sua fatica media è 2,2, con un massimo di 4 (turni 14 e 32).

Nelle sue parole: «Per un novizio come me, il bello è non dover indovinare: qui spesso ho indovinato.»

### Le cinque fasce, in una riga ciascuna

| Fascia | Il più grave |
|---|---|
| 1. UI e UX | Comandi che esistono ma sono nascosti: la fuga dietro «Correggi», «Passa» e «Butta» come sole icone, le missioni chiuse. |
| 2. Profondità e fruibilità del dato | Il d100 e la soglia non si vedono mai, e la scheda non avvisa di ciò che cambia. |
| 3. Creare entità e agire al tavolo | Lo scontro ha due strade per agire e due per chiudere: ha bloccato gli ordini 12 e 16. |
| 4. Bilanciamento | Contro chi vede, il Colpo Furtivo è dominato dall'attacco base; l'EXP della fuga è incoerente. |
| 5. Funzioni nuove | Condizioni d'ingresso e posizione che agiscono, avvisi al giocatore, EXP nei finali delle missioni. |
