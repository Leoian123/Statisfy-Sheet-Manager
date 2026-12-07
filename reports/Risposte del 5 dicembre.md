# Risposte del 5 dicembre
- Nemici fuggiti: danno una parte dell'EXP, come regola modificabile (partenza: metà).
- Level up: tiene l'avanzo di EXP, ricontestualizzato al livello successivo (l'eccesso si converte nella scala del livello nuovo); risorse piene al massimo nuovo.
- Regola cambiata a metà scontro: vale subito per tutti, anche per chi è già in campo.
- Tempo di lancio: in scontro come canalizzazione (impegnato per i turni, effetto alla fine, interrompibile).
- Assente messo in campo: chi combatte prende EXP e bottino.
- Mana di PNG ed esemplari: dal livello con le derivate, salvo valore scritto.
- Tetto dello scarto sul danno fisso: sì, in proporzione grado/livello richiesto.
- Frazionamento del grado: capacità concessa (passiva/talento) per scegliere il grado di lancio fino al proprio.
- Improvvisato: lo applica il Master, che può correggerne il livello dopo il lancio (rifà scarto e backlash come la rettifica).
- Improvvisare una reazione: sì, con una concessione (di base no).
- Visto: sfere ignote nascoste (anche se il danno le tradirebbe); chi è a terra non riceve visti.
- Fusione: per ogni parte componibile il default è il valore più ottimale fra le fonti (livello e rischio: il massimale); prima di accettare il giocatore sceglie da quale fonte prendere ogni parte (schermata con tendine). Si sceglie solo fra i valori delle fonti, non si inventano dati.
- Grimorio: è lo strumento che insegna a creare un incanto. Il giocatore descrive l'incanto a parole, il Master lo contestualizza (lo traduce in definizione) cercando di accontentarlo. Si dà a inizio gioco, poi si trova difficilmente: rarità alta.
- Fonti della fusione: 2 di base, di più con una concessione.
- Cura Minore: Luxor.
- Presenti: un PG creato a sessione aperta entra fra i presenti; «nessuno al tavolo» è uno stato a sé («tutti» solo se la presenza non è mai stata dichiarata).
- Equipaggiamento: armatura e scudo concedono bonus alla difesa quando indossati; kit comune (20 corone, frecce), monete casuali e drop rari come concessioni del catalogo.
- Ereditarietà dei gradi (corregge D396 e il test di D84, vale per OGNI albero, skill e sfere): un nodo non padroneggiato prende in prestito il grado degli antenati padroneggiati (Spada X + Iaido I → X); si somma solo quando arriva anch'esso a X (Spada X + Iaido X → XX); Spada XX (fuso) + Iaido IV → XX. I rami fratelli non si sommano fra loro.
- Ciò che vale davvero del X è la concessione unica o la passiva (la specializzazione, D32), che il giocatore propone al Master.
- Nodo concesso dalla specializzazione: se la specializzazione si toglie, il nodo va via. Pet a 0 HP: a terra, una cura lo rialza come un PG.
- Correzione del backlash: rifà da sola anche gli effetti sui bersagli. La ricarica di un improvvisato scorre con ogni tempo vissuto.
- Protezione dal backlash senza intensità vale 1; serve un editor delle fasce; il Dardo arcano segue la regola del costo.
- Ereditarietà confermata così com'è scritta sopra.
- Al X: pezzo dedicato «Proponi la tua specializzazione» (il giocatore descrive, il Master contestualizza e approva).
- Racconto: aggiungere cadute e rialzi, improvvisati e backlash; il diario va nella sessione della sua data di gioco. Riposi e cambi di regola: no (non scelti).
- Oggetti con rarità: valore e danno base dalla rarità salvo valore scritto.
- «Dalla regola» ovunque (editor abilità, Forgia, richieste): non scritto = dalla regola, gratis = 0 scritto.
- Default sensati correggibili: specie senza rarità → rarità tipica del livello; rarità nuova → copia i numeri della precedente; status → neutro; dio → nessun dominio finché non scritto.
- Rarità per id; seme letto dal JSON (import che conserva gli id); durata del turno, tabelle di nomi e predefiniti del motore come dati.
- Portatori: PG, PNG, esemplari, pet, regni e organizzazioni, luoghi, oggetti senzienti.
- Cancellare un PG: il portatore resta come storia (racconto e registri lo nominano); il presente asincrono vive sul portatore.
- Revisioni vecchie: solo nella storia di git (un tag segna il punto); dopo l'hosting la discesa toglie solo lo schema, i dati li ridà il seme JSON.
## Tempo asincrono
- Q1/Q2: l'orologio è l'ora del mondo che il Master muove; ha un presente ogni portatore attivo (un gruppo che gioca insieme lo condivide); PNG ed esemplari restano pigri e vivono fino al presente di chi li legge.
- Q3/Q4: si fissa solo ciò che è osservato (visto o toccato); senza mappa ogni entità condivisa toccata è contatto, poi la distanza allarga il margine.
- Q5 contatto non vuoto: il Master sceglie fra accettare la contraddizione se è gestibile nel canone, creare un paradosso, attivare un backlash di Tempus di cui orienta il grado. MAI vietare l'azione di un giocatore.
- Q6 differite: atterrano alla frontiera +1 al momento dell'innesco, per chi ha fonti che possano riferirglielo (parole dell'autore: «Frontiera +1 al momento dell'innesco se ha fonti che possono riferirglielo»).
- Q7 aggregazione: reputazione, regni, denaro, popolazione; si applicano quando la frontiera supera il periodo; cadenza come regola (partenza: il giorno).
- Q8 incontro a presenti diversi: dipende dal caso. Al tavolo l'autore permetteva incontri nel passato se richiesti, o durante un timeskip di addestramento («interrompi il tuo addestramento per questa cosa»): chi è avanti può tornare a un momento del suo intervallo non ancora giocato in dettaglio. Sempre senza contraddire il vissuto di altri giocatori.
- Q9 recupero: lo sceglie il giocatore, a forfait (riposo, routine approvate) o giocato; nessun costo oltre al gioco perso.
- Q10 fermo: status concesso; il PG fermo scrive diario, forum, imposta routine ma non vive tempo; scatta a mano o da sé oltre uno scarto massimo che è una regola.
- Q11 assente a lungo: nessuna regola automatica; il Master toglie facilmente qualcuno dalla conta del tempo (frontiera).
- Q12 annunci globali: arrivano a ciascuno al suo presente; un fatto annunciato è storia fissata.
- Q13 mondo reale (campionati, forum, Guild Wars): gli eventi del mondo reale sono inneschi di avvertimento che invitano il Master a fermare un giocatore. Esempio: c'è il campionato, Eric è già alle soglie dell'evento e Corax lo giocherà → si ferma Eric e si mette in pari Corax. Kelvin non è interessato e indaga sulla Morpheus Corp durante l'evento → Kelvin non conta per il periodo del campionato. (Partecipazione per evento: chi partecipa conta, gli altri no.)
- Q14 fisica: sì, tutto (paradosso come fattore di backlash, Tempus dal Grado V sposta il proprio presente nella zona in movimento, un portale mette due PG allo stesso presente).
- Q15 Annulla: riporta indietro solo i presenti di chi era nello scontro.
- Q16 stato del mondo a una data: il Master lo guarda a qualunque ora sopra la frontiera; sotto la storia si consolida e le istantanee si buttano.
- Q17 primo passo: sì, si parte dal §5 con queste risposte, poi riparte R-2.

## Dopo il blocco 1 (D428–D445)
- Lancio canalizzato interrotto: chi lanciava perde il Mana speso, nessuno status; le reazioni restano istantanee (il tempo di lancio non vale per loro).
- Correzione del livello di un improvvisato: il costo in Mana si ricalcola sul grado corretto (restituito o tolto). La ricarica dell'idea conta il massimo fra orologio e tempo vissuto (non la somma).
- Il visto nasconde anche il tipo di danno di una sfera ignota: per imitare, il giocatore sceglie un tipo da sé.
- L'intensità di partenza 1 vale per ogni passiva concessa senza un valore. Avanzo di EXP e risorse piene al level up valgono anche per i famigli.

## Dopo il blocco 2 (D446–D450)
Confermate così come sono: «più favorevole» nella fusione (azione che costa meno, durata più lunga, bersaglio più ampio, unione per sfere/effetti/etichette/interazioni); Grimorio Basilare Epico; nome «Incantesimo di <PG>», slot occupato finché la richiesta è in attesa, voce nella libreria della Forgia; racconto senza causa per le cadute da backlash o del Master, diario senza data nella sessione in corso, scontri vecchi senza cadute.

## Dopo il blocco 3 (D451–D467)
- Dio e dominio (D158, D466): l'intenzione dell'autore è che, in assenza di un dio specifico, vince il dio del dominio padre (per esempio Luxor). Parole dell'autore: «in assenza di un dio specifico vince il dio del dominio padre tipo luxor».
- Pezzi nuovi: la rigenerazione di una risorsa come bersaglio dei modificatori («+3 Regen Mana»); un bonus che vale solo contro bersagli con un'etichetta («+10% contro i non-morti»). «Focus divino» resta senza numero.
- Quantità provvisorie del seme (20 frecce, goblin 1–5 frecce, dente di ratto 10%, 3 notti alla locanda, valore per rarità vuoto): vanno bene, sono dati correggibili.
- Una rarità nuova copia anche la crescita dalla precedente; gli status creati al volo dall'editor delle meccaniche partono «neutri».
- Traduzione scelta: ogni dio ha il suo dominio (D158 torna obbligatoria); un dominio figlio senza un dio suo risponde al dio del dominio padre (es. Luxor) per miracoli e devozione.

## Dopo il blocco 4 (D468–D474)
- Un PG che entra in un gruppo con un presente diverso: chi è indietro recupera fino al presente del gruppo (se il PG è avanti decide il Master). Correggere l'orologio muove solo chi era all'ora dell'orologio, non i presenti già diversi.
- Contatti: nascono anche da regni e luoghi toccati, dal passaggio di un oggetto e dalle letture (osservazioni).
- Scarto massimo del fermo automatico: 0 (mai, decide il Master). Le scadenze delle missioni leggono il presente del PG. Il fermo non ferma uno scontro già aperto. Un non partecipante a un evento ma indietro rispetto al suo inizio conta per la frontiera finché non lo raggiunge.
- Dotazione di partenza: nasce indossata, non in borsa (risposta dell'autore girata dalla sessione «Rappresentazione grafica del progetto (fork)»).
