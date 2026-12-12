# Rapporto del Supervisor: Prima serata, punto intermedio al turno 100 (turni 51–100)

## In breve
La seconda parte va più veloce della prima: 50 turni in circa 1 h 15 min, 26 ordini ad Alfred (26–51). Molte scene sono solo parlate. La fatica di Steve scende (1,9 contro 2,2), quella di Alfred sale (2,7 contro 2,6). Il programma regge la storia: missioni, calendario, PNG In blocco, due scontri chiusi bene. Si rompe quando la scena chiede qualcosa di fuori dal turno base. Pesano tre rilievi:
1. **Lo scontro non conosce l'agguato, gli oggetti e gli alleati.** Non c'è modo di far agire per primo chi sorprende. Il sale non si usa. Conan non entra nello scontro. Tutto si risolve a voce o con «Imposta HP».
2. **I tiri non si possono leggere né verificare.** Fuori scontro manca la soglia, quindi manca il verdetto. Nello scontro il d100 non si vede e non si salva. Sei colpi mancati di fila al 64–72% non si possono controllare.
3. **La prima magia si fa solo «a testo».** Silenzio costa i suoi 25 MP, ma il +15 alla Furtività, la durata e il timer non arrivano a nessuno. Una parte dei pezzi esiste ma è nascosta (vedi N7).

Rispetto alla prima parte: la chiusura doppia è risolta, perché «Chiudi scontro» ora chiude anche l'incontro. La richiesta di tiro è stata provata e funziona. Peggiorano il d100 invisibile, «Il tempo passa» e «Butta». Il «la scheda non si aggiorna» della prima parte è in gran parte un artefatto del banco (F5 nel pannello). Resta vera la mancanza di avvisi.

## Misure (turni 51–100)
| Misura | Valore |
|---|---|
| Turni / ordini ad Alfred | 50 turni (51–100) / 26 ordini (26–51). Il 52 non è ancora in `alfred.md` |
| Fatica media di Steve (1–5) / massima | 1,9 / 3 (16 turni a 3: T51, 53, 54, 57, 63, 70, 71, 78, 79, 88, 90, 95, 99…). 22 turni sono «solo scena», con fatica 1 |
| Fatica media di Alfred (1–5) / massima | 2,7 su 21 resoconti / 4 (ord. 31–33, 37–38, 48) |
| Aiuti chiesti da Steve al Master | 11 sul programma (T53, 54, 58, 59, 63, 70, 71, 73, 78, 83, 99). Altri 2 sono del banco (T79, T88: menu nativo) |
| A↔S: trovato / costoso / nascosto / diverso / manca | circa 14 / 6 / 7 / 7 / 11 |
| N↔S: rappresentato / forzato / costoso / manca / incoerente | circa 15 / 10 / 5 / 9 / 4 |
| A↔N: allineato / sorpresa / frustrazione / oscuro | circa 35 / 3 / 5 / 5 |

I conteggi sono approssimati e contano osservazioni distinte.

## 1. Il delta fra aspettativa, narrato e strumento: i casi più forti
| Delta | Esito | Turno | Citazione |
|---|---|---|---|
| N↔S | manca | T99 | Il sale narrato da Albert: «Nessuna voce «Oggetti» o «Usa oggetto», e il sale non compare nella plancia» |
| N↔S | manca | T83 | L'agguato narrato: «Non riesco ad agire … «Non è il turno di uno dei tuoi personaggi.»» |
| N↔S | forzato | ord. 48 | Silenzio: «l'effetto richiesto (Furtività +15, minuti, per scena) non è rappresentabile» |
| N↔S | incoerente | T66 | Il consiglio è «dopodomani sera», ma la scadenza segna «alle 7 del mattino». La missione era già scaduta (ord. 37–38) |
| N↔S | forzato | ord. 43 | I colpi di Conan diventano «Master: … — HP 70», senza la fonte |
| A↔S | manca | T55 | «Non ho visto «riuscito/fallito»». Si ripete in ogni tiro (T60, 61, 67, 81, 96, 98) |
| A↔S | nascosto | T53–54 | La richiesta del Master non sta in «Richieste» e nessun segno la annuncia: «mi sento uno che aspetta una lettera» |
| A↔S | manca | T78 | I 10 PNG rivelati: «La tua mappa è vuota». Non c'è un elenco delle persone conosciute |
| A↔S | diverso | T90 | «Butta» per pagare la locanda, con la quantità che parte da 77 |
| A↔S | manca | T57 | «Il Kit da Scasso, che è un oggetto, non c'è nell'elenco degli allegati» |
| A↔N | frustrazione | T86 | Precisione 71,8%: «due mancati di fila mi sembrano molti». Poi sono diventati sei di fila |
| A↔N | oscuro | T64 | «la differenza fra «statistica» e «abilità allegabile» non era chiara» |
| A↔N | oscuro | T87 | «condizione non soddisfatta» senza dire quale |
| A↔N | sorpresa utile | T71 | Colpo Furtivo da Invisibile: «Critico di Vesper! … 34 danni … Vesper non è più invisibile.» |

## Rilievi
«N» indica un rilievo nuovo o rivisto in questa parte. «conf. #x» rimanda al rilievo x del rapporto della prima parte.

| # | Fascia | Delta | Esito | Rilievo | Evidenza (turno, «citazione») | Chi | Gravità | Frequenza | Verifica nel codice | Proposta |
|---|---|---|---|---|---|---|---|---|---|---|
| N1 | 3 (anche 5) | N↔S / A↔S | nascosto + costoso | Un oggetto non si usa in scontro. Lo scontro non ha il comando «Oggetti». Un oggetto entra nel motore solo se ha un «Uso», cioè un'abilità del catalogo. L'Uso si scrive nell'editor del Catalogo, non nella Forgia. Anche con l'Uso, l'oggetto compare sotto un altro comando e solo se l'abilità è skill, attacco o incantesimo. | T99 «Nessuna voce «Oggetti» o «Usa oggetto»»; ord. 51 «Il Sacchetto di sale grosso NON compare»; T100 Auto-GM «lo segno fra i rilievi più importanti» | entrambi | blocca | 2 turni e 1 ordine. Ricorre anche nel lardo «Butta» (T62) | Usi degli oggetti nel motore: `backend/app/oggetti.py:1160-1244`. Uso nel catalogo: `components/oggetti/ComportamentoOggetto.tsx:89-118`. La Forgia lo rimanda: `forge/wizardOggetto.tsx:5,110`. Filtro dei comandi: `components/combat/BattleB1.tsx:23-26`. Fuori scontro c'è «Usa» solo con l'Uso: `Inventory.tsx:146` | Un comando «Oggetti» nello scontro con la borsa del combattente. Un oggetto senza Uso si usa «a testo»: si consuma e l'effetto lo applica il Master, come le abilità `testo`. L'Uso scrivibile anche nella Forgia |
| N2 | 3 | N↔S | manca | Manca la sorpresa e non si può agire fuori turno. «Fai agire» del Master dà i comandi solo al Master: il giocatore legge «Non è il turno». L'ordine d'iniziativa non si sposta. I turni saltati nel registro sono solo «Turno di …». | T83 «Non riesco ad agire»; ord. 41 «Il selettore «Fai agire» non cambia il turno»; ord. 42 «l'effetto «sorpreso» è solo nella tua testa» | entrambi | blocca | 1 turno e 2 ordini. Si somma al rilievo 3 della prima parte (ord. 13) | `BattleB1.tsx:65-66`: `forza` vale solo per il Master. Nessuna occorrenza di «sorpres» in `backend/app` | Ordine d'iniziativa modificabile dal Master. Uno status «Sorpreso» del catalogo (salta il turno, scritto nel registro). «Fai agire» che passa i comandi anche al giocatore |
| N3 | 2 (anche 4) | A↔S | manca (in interfaccia) | Conf. #4, **peggiora**. Il d100 del colpo non si vede, né per il giocatore né per il Master, e non si salva nel registro. La serie di sei mancati non si può verificare. | T86 «due mancati di fila mi sembrano molti»; ord. 44 «Il d100 non l'ho trovato da nessuna parte»; nota del regista «il d100 non è salvato né nello stato né nella storia» | entrambi | rallenta | molto ripetuto (T73, 84, 86; ord. 35, 43, 44) | Soglia: `backend/app/engine.py:2247-2257`. Il server restituisce `"tiri"` (`routers/scontri.py:840`), ma nessun file di `frontend/src` legge `.tiri` (solo il tipo in `api/scontri.ts:166`) | Il tiro e la soglia nella riga del registro («d100 87 contro 64»), salvati nella storia dello scontro |
| N4 | 2 (anche 3) | A↔S / N↔S | manca + forzato | Conf. #17, provato. La richiesta di tiro non ha la soglia: la soglia sta nella nota. Il risultato non ha verdetto né margine. La nota si tronca a 120 caratteri. «Rispondi» mette come motivo il «Cosa» breve. | T55 «Non ho visto «riuscito/fallito»»; T81 «il motivo del tiro è «Furtività» (non il testo lungo…)»; T96 «Soglia 50 (se hai lanciato Silenz…»; ord. 27 «Non c'è un campo difficoltà o soglia» | entrambi | rallenta | molto ripetuto (8 tiri; ord. 27, 33, 40, 49, 50) | `pages/Plancia.tsx:673-680`: «Cosa» `maxLength 60`, nota `maxLength 120`, nessuna soglia. `pages/PlanciaGiocatore.tsx:231`: `setReason(x.what)` | Una soglia numerica (con i modificatori dichiarati) nella richiesta. Esito e margine nel risultato («30 contro 45: fallito di 15»). La nota intera |
| N5 | 2 (anche 4) | A↔S | manca | Al tiro si allegano solo abilità, titoli e talenti. Non si allegano le statistiche derivate (Furtività 11,8, che la scheda mostra) né gli oggetti (Kit da Scasso). Per scassinare e convincere non c'era nulla: l'abilità «Scasso» è stata creata al volo. | T57 «Il Kit da Scasso … non c'è nell'elenco degli allegati»; T64 «statistica» contro «abilità allegabile»; T67 «per convincere non c'è nulla»; ord. 33 «Un chip di tiro sociale» | entrambi | rallenta | ripetuto (T57, 59, 63, 64, 67, 98; ord. 29, 33, 50) | `PlanciaGiocatore.tsx:340-361` («Skill, titoli e talenti»; «abilità +2 per Grado»). La Furtività è una derivata del catalogo (`seme/catalogo.json:760`), letta solo dalla visione (`visione.py:259`) | Allegabili anche le derivate e gli oggetti, con il valore proposto dal dato. Il «Cosa» della richiesta sceglie fra abilità e statistiche del PG |
| N6 | 2 (anche 5) | A↔S | manca | Conf. #5, ridimensionato. Il «non si aggiorna dopo F5» è del banco. Resta che nessun avviso dice «ti è arrivato…» (abilità, oggetto, EXP, missione). E l'EXP non dice da dove viene. | T59 «come faccio a sapere se una cosa «sbloccata» è arrivata alla mia scheda»; T75 «non so se i 4 punti vengono dallo scontro»; T94 «+8% … non so da cosa»; T100 «un avviso «nuovo oggetto»» | Steve | rallenta | molto ripetuto (T58–60, 62, 75, 81, 88, 94, 100) | L'EXP scritta a mano nella Finestra di stato (ord. 38, 47) non lascia traccia. Il «+4%» compare solo nel registro del Tavolo (T81) | Un flusso di avvisi per PG, con la fonte di ogni EXP. «Quanto manca al livello» |
| N7 | 3 (anche 1, 5) | N↔S / A↔S | nascosto + manca | Prima magia: la Forgia › Incantesimo non rappresenta Silenzio. Ci sono pezzi nascosti: un modificatore sulla derivata Furtività esiste, ma solo su uno status o una passiva. Le unità della ricarica in minuti, ore e giorni e gli «usi per scontro o giorno» esistono nel motore, ma il wizard offre solo turni. Mancano: la ricarica «per scena», una durata oltre 99 turni, «insegnata da». Per Steve mancano lo status e il timer, e l'esito del backlash non si vede. | ord. 48 «non è rappresentabile con i campi che il programma offre» (fatica 4); T95 «Lo status «Silenzio» non compare in «Status addosso»»; T97 «il timer di Silenzio»; T95 «il «backlash 10%» senza dirmi l'esito» | entrambi | rallenta | 3 ordini e 3 turni | Derivata come bersaglio: `backend/app/modificatori.py:8,126-131`. Unità: `backend/app/mech.py:124,335-342`. Durata: `mech.py:347` (`le=99`). Il wizard ha solo turni: `forge/wizardsMagic.tsx:210` | La Forgia propone «applica uno status» con i suoi modificatori (Furtività +15, 10 minuti) e le unità che il motore già ha. Lo status addosso con il tempo che resta |
| N8 | 3 | N↔S | costoso + manca | Conf. #11, **peggiora**. «Il tempo passa»: l'etichetta del pulsante dice l'azione («Tutti/Nessuno»), non lo stato. I PG e i PNG proposti sono già scelti. Un riposo è andato a 7 PG. Ogni volta serve uno zoom per controllare. Mancano «fino a» e «viaggio»: due ordini con l'ora sbagliata. | ord. 37 «ERRORE MIO … «per 7 portatori»»; ord. 46 «Si capisce solo da uno zoom sul colore»; ord. 46 «Non c'è un campo «fino a quando»» | Alfred | rallenta | molto ripetuto (ord. 30, 33, 34, 37, 39, 40, 46–49) | `components/TempoWin.tsx:63` (PG proposti già scelti), `:65` (tutti i PNG e le creature scelti), `:104-110` (etichetta e colore) | Lo stato leggibile («Vesper: sì»), nessuno preselezionato, un riepilogo «per chi» prima del clic. Il «fino a» (data e ora) come forma della durata. «Viaggio» è un dato (`risorse.py`) |
| N9 | 2 (anche 3) | A↔S / N↔S | manca + costoso | Le persone conosciute dal giocatore non hanno un elenco: compaiono solo fra le scelte di «Con chi». Rivelare 10 PNG è costato circa 60 clic, uno per volta. | T78 «La tua mappa è vuota … LEGAMI (0)»; T88 «un elenco leggibile di chi conosco»; ord. 38 «Le 10 «Rivela a…» sono circa 60 clic» | entrambi | rallenta | ripetuto (T76, 78, 79, 82, 88; ord. 38, 39, 45, 47) | `components/visione/RivelaA.tsx:1,223`: un dato alla volta. La barra «Cambia» dei PNG non ha «rivela» (ord. 38) | Un elenco «Chi conosco» nel Diario, letto dalla visione. «Rivela a…» per più righe scelte |
| N10 | 3 (anche 2) | N↔S / A↔S | incoerente + diverso | Le scadenze sono solo relative («3 g dall'apertura»). La missione è scaduta prima del consiglio ed è stata riaperta a «1 h». Conf. #8: «Missioni 0» conta solo le aperte. Le chiuse non dicono che cosa hanno dato. | ord. 37–38 «era già scaduta»; T66 «la scadenza è alle 7 del mattino e tu hai detto «dopodomani sera»»; T94 «Missioni 0 … quando ci sono 3 missioni chiuse»; T93 il dettaglio senza ricompensa | entrambi | rallenta | ripetuto | `pages/Scheda.tsx:223` (`count: inCorso`) | La scadenza anche come data e ora del mondo, letta in data assoluta. Il conteggio e le chiuse con ciò che hanno dato |
| N11 | 1 (anche 2) | A↔S | nascosto | Nello scontro gli status del PG (Invisibile) si vedono solo nel tooltip del pedone o aprendo la carta. Non si applicano dallo scontro. Gli SP non si vedono. | T70 «Sulla plancia di Scontro non l'ho trovato»; T71 «non vedo la barra degli SP»; ord. 41 «non applicabile dalla plancia di scontro» | entrambi | rallenta | ripetuto (T70, 71, 83, 84, 86; ord. 34, 41) | `BattleB1.tsx:144`: solo `title`. `CombatantCard.tsx:88-90` al clic | Icone degli status sul pedone, barra degli SP. Conf. #3: gli status applicabili dalla carta del combattente |
| N12 | 3 | N↔S | manca (in interfaccia) | Un PNG non entra nello scontro, né come alleato né come nemico. Il server lo accetta (PNG per id, con la parte), l'interfaccia no. I colpi di Conan sono diventati «Imposta HP» senza nota. | ord. 41 «Non c'è modo di aggiungere un PNG esistente con id, né di scegliere la parte»; ord. 43 «La dicitura «bastone di Conan» non si può inserire»; T85 «un riepilogo di cosa fa Conan» | Alfred (anche Steve) | rallenta | 4 ordini | Server: `routers/scontri.py:86-98` (`PngIn`, `lato`, D224). Interfaccia: `components/combat/BattleParts.tsx:223-276` solo creature, incontro, PG; `api/scontri.ts` non manda `png` | «PNG» fra le aggiunte e all'avvio, con la parte. Conf. #24: la correzione degli HP con la nota e la fonte |
| N13 | 1 | A↔S | nascosto | La richiesta di tiro arriva in «Gioca», ma il menu ha il punto solo per lo scontro. Steve l'ha cercata in «Richieste» (conf. #28). | T53 «che «Richieste» non abbia un punto rosso»; T54 «mi sento uno che aspetta una lettera» | Steve | rallenta | 3 turni (53–55); trovata solo su indicazione | `layout/nav.ts:95` (`dot: battle`), `:44` (badge solo per i ticket) | Un segno su «Gioca» quando c'è una richiesta aperta |
| N14 | 1 | A↔S | diverso | Conf. #9, **peggiora**. «Butta» serve per pagare, consumare e dare a un cane. La quantità parte dal massimo: un clic al volo butta tutto. | T62 «se premevo subito «Butta» perdevo tutto il lardo»; T90 «la quantità parte da 77»; T90 ««Butta» per pagare … strano» | Steve | rallenta | molto ripetuto (T54, 58, 62, 63, 90, 93) | Già visto: `components/oggetti/GestioneOggetti.tsx:382-384` | Quantità di partenza 1. Uscite con un nome e un destinatario («paga a…», «consuma»), con l'evento |
| N15 | 3 (anche 5) | N↔S | forzato | Il mondo narrato finisce nel testo: luogo come entità (ponte, Rovine), tipo di creatura (costrutto), armi delle creature, carica di un PNG (magistrata), PNG prigioniero o fuggito, segretezza di un'organizzazione, segnaposto che diventa PNG, oggetto tenuto da un PNG con traccia, rarità nella Forgia › Oggetto, dicerie scrivibili, luogo negli eventi del calendario. | ord. 31–33 «parecchie parti … finiscono nel testo libero» (fatica 4); ord. 47 «la carica non è registrata da nessuna parte»; ord. 49 «il costrutto è finito nei ganci» | Alfred | rallenta | molto ripetuto (ord. 31–34, 37–40, 45, 47, 49) | Conf. #20. «In blocco» intanto funziona (ord. 31, 39) | I pezzi in fascia 5, uno per volta |
| N16 | 1 | A↔S | diverso | Motivo e allegati restano dopo il tiro, e «Rispondi» non li azzera: il bonus di un tiro finisce nel successivo. «Ripeti ultimo» prepara ma non lancia. | T63 «avrebbe falsato il bonus se non lo vedevo»; T67 «l'allegato Colpo Furtivo (+2) era rimasto attaccato»; T61 «Il nome fa pensare a un secondo lancio» | Steve | fastidio | 3 turni | `PlanciaGiocatore.tsx:172-181` (non azzera), `:229-231` (`answer`) | Allegati azzerati dopo il lancio o alla risposta |
| N17 | 3 (anche 4) | N↔S | incoerente | Conf. #2, **migliorato**: «Chiudi scontro» ora chiude anche l'incontro. Resta che fuga e resa non si distinguono («inerme» è l'unico segno), e il Racconto conta «3 fuggiti». L'EXP di un fuggito vale metà, ma la finestra non lo dice: Alfred ha creduto che valesse quanto un caduto. Conf. #6: «Esce» resta dietro «Correggi», e l'uscito resta disegnato e si può prendere come bersaglio. | ord. 36 «uguale a quanto darebbero se fossero morti»; T91 «3 fuggiti contro il mio conto (uno arreso)»; T73 «è ancora disegnato sul campo» | entrambi | fastidio | ripetuto (ord. 35, 36, 45; T73, 91) | `backend/app/regole.py:78` (`exp_fuggiti_fattore` 0,5). `ricompense.py:132-152`. `components/combat/ChiusuraScontro.tsx:81` mostra «fuggito» senza il fattore. +4% con 2 Lv 3 fuggiti contro +8% dei lupi: è la metà | L'uscita con il motivo (fugge, si arrende), la parte di EXP scritta accanto, l'uscito tolto dal campo |
| N18 | 3 | N↔S | costoso | Conf. #23, ripetuto. Nel wizard dell'incontro il gruppo parte con tutti i PG e il livello con la loro media (101), anche per le creature. | ord. 40 «la prima anteprima mostrava Vita 2060»; ord. 49 «il «8» digitato è finito nel nome» | Alfred | fastidio | 3 ordini (34, 40, 49) | `forge/wizardsWorld.tsx:187-189` | Il gruppo parte dai PG presenti. La creatura prende il livello che le si scrive |
| N19 | 2 | A↔S | incoerente (da verificare) | Conf. #29. In «Gioca» i massimi sono 348 HP e 198 MP, in «Personaggio» 340 e 190. L'API dà 340. | T95 «HP 348/348 … MP 165/198»; nota del regista «Da verificare» | Steve | fastidio | 2 (T18, T95) | Non trovato nel tempo dato: la scheda usa `serialize.py` / `rules.resource_maxes`, la plancia un altro calcolo | Un solo calcolo dei massimi per le due viste |
| N20 | 2 | A↔S | incoerente | 28 danni, ma Vita da 340 a 311. Il danno si mostra arrotondato, la risorsa per difetto. | T88 «avrei detto 312» | Steve | fastidio | 1 | `engine.py:139-140` (`fmt`) e `:149-152` (`fmt_res`, D54) | Il danno con lo stesso arrotondamento della Vita, o il decimale nel tooltip |
| N21 | 1 | A↔S | diverso | «Conferma» e «Passa» aspettano 3–4 s senza segno. «Come è calcolato» sparisce con l'esito. I nemici non si distinguono: A/B senza descrizione, «BD», «Sgherro di Lumen…». «Passa» va premuto dopo ogni azione e non lo dice nessuno. | T71 «il pulsante è diventato sbiadito … senza messaggio»; T84 «solo «BD»»; T70 «Quale dei due … è il magro?»; T73 «non so se «Passa» serva dopo ogni azione» | Steve | fastidio | molto ripetuto (T70–74, 84–87) | Conf. #14: ancora «Scegli un bersaglio valido» con «Conferma» attivo (T70; `BattleB1.tsx:305`) | Segno di attesa, nome intero al passaggio del mouse, «Fine turno» proposto dopo l'azione |
| N22 | 2 | A↔S | diverso | Il Racconto della sessione: «3 fuggiti», l'EXP non legata allo scontro, mancano i gesti sui bravi, «Sessione 15 · 6 giorni». | T91 «i gesti dei miei attacchi sui bravi»; «quale EXP viene da quale scontro» | Steve | fastidio | 1 | — | L'EXP accanto allo scontro che l'ha data |
| N23 | 2 | A↔N | oscuro | «Come è calcolato» scrive «condizione non soddisfatta» senza dire quale. Restano oscuri «× 1,12», «CD 2», «Overcast», «Ventus non studiata» (conf. #16). | T87 «senza dire quale»; T73 ««× 1,12» (da dove viene?)»; T95 «parole nuove» | Steve | fastidio | ripetuto | `engine.py:2239` | Il nome della condizione nel passo. Il glossario |
| N24 | 2 | A↔S | manca | La plancia non mostra l'ora del mondo. Il calendario di Vesper segna le 14:00, il mondo le 13:00. | T68 «un contatore del tempo del mondo»; ord. 41 «14:00 … mentre l'orologio del mondo dice 13:00» | entrambi | fastidio | 2 | Probabile tempo per portatore (D379): da verificare | L'ora del PG e quella del mondo in cima a «Gioca» |
| N25 | 1 | A↔S | costoso (da verificare) | Il primo clic su «Lancia» va a vuoto perché la pagina si sposta quando cambia il riquadro della richiesta. | T81 «al primo clic la pagina è scesa e i dadi sono rimasti a «00 / 0»»; T96 | Steve | fastidio | 2 | Probabile spostamento del layout. Lo strumento del banco può contribuire | Il riquadro della richiesta non sposta il pulsante |
| B1 | 4 | A↔N / N↔S | frustrazione | La scala di rarità e livello delle creature: un Lv 3 comune ha 100 di Vita, un Lv 8 raro 5400 e 1566 di danno (×27). Contro un PG Lv 1 con 340 Vita e 17 di danno a colpo servono circa 318 colpi. La stima «Mortale» per 3 bravi che hanno fatto 28 danni in tutto è troppo alta (conf. #26). | ord. 49 «Vita 5400, danno 1566, «Impossibile», EXP 243%»; ord. 40 «Mortale» | Alfred | rallenta | 3 incontri | Formula riportata da Alfred: Vita = (40 + liv × 20) × rar × taglia | Domanda al Master |
| B2 | 4 | A↔N | frustrazione | Conf. #25. Il Colpo Furtivo, se il bersaglio vede, fa 17 come l'attacco base. Da Invisibile può mancare: l'Invisibile non entra nella soglia del colpo. | T87 «15 × 1,12 = 17 … condizione non soddisfatta»; T84 «un agguato dall'Invisibile può mancare?» | entrambi | fastidio | ripetuto (T71, 84, 87) | `engine.py:2247-2248`: soglia = precisione − evasione | Domanda al Master |
| B3 | 4 | A↔N | frustrazione | Un'abilità di grado I allegata vale +2 su un d100, cioè quasi nulla. | T60 «che +2 su un tiro di 45 contasse di più»; T98 «+2 su 100» | Steve | fastidio | 2 | `PlanciaGiocatore.tsx:361` (proposta: «+2 per Grado») | Domanda al Master |
| B4 | 4 (anche 2) | A↔N | frustrazione | Sei mancati di fila al 64–72% (circa 0,3%). Il calcolo letto è corretto, ma non si può verificare (N3). | nota del regista, ord. 44 «Sei mancati di fila» | entrambi | fastidio | 1 serie | `engine.py:2247` corretto in lettura | Salvare il tiro (N3), poi rivedere |

### Prima parte: che cosa si conferma, che cosa cambia
| Rilievo della prima parte | Stato al turno 100 |
|---|---|
| #1 due strade per agire | Non rivisto. Steve ha giocato solo dallo Scontro; Silenzio è stato lanciato fuori scontro dal Tavolo |
| #2 doppia chiusura | **Migliorato**: «Chiudi scontro» chiude anche l'incontro (ord. 36, 45). Resta la parte su fuga e resa (N17) |
| #3 «non visto» | In parte risolto: Invisibile dato dalla plancia del PG fa il critico e si toglie da solo (T71). Restano N2, N11 e B2 |
| #4 d100 | **Peggiora** (N3) |
| #5 scheda e avvisi | Il ritardo è del banco. L'assenza di avvisi si conferma (N6) |
| #6 fuga nascosta | Confermato: trovata solo dicendo dove (ord. 35) |
| #7 EXP della missione | Confermato due volte (ord. 38, 47) |
| #8, #9, #11, #14, #15, #16, #17, #23, #24, #25, #26, #28, #29 | Confermati (vedi N10, N14, N8, N21, N4, N18, N12, B2, B1, N13, N19) |

## 2. Le cinque fasce
### 1. UI e UX
Nuovi: N11, N13, N14, N16, N21, N25. Confermati: #6, #9, #14, #16, #28. Lo schema è lo stesso della prima parte: le cose ci sono ma non si annunciano. La richiesta arriva senza segno, gli status nello scontro stanno nei tooltip, «Butta» fa da tutto. Nuovo e rischioso è che i valori restano da un'azione all'altra (allegati, quantità di partenza al massimo).

### 2. Profondità e fruibilità del dato
Nuovi: N3 (peggiorato), N4, N5, N6, N9, N19, N20, N22, N23, N24. È la fascia più carica. Ogni tiro chiede a Steve di fare il confronto da solo. La Furtività sta sulla scheda ma nessun tiro la legge. L'EXP sale senza dire da dove. Le persone conosciute non hanno un posto dove leggerle.

### 3. Creazione delle entità e azione al tavolo
Nuovi: N1, N2, N7, N8, N10, N12, N15, N17, N18. Alfred lavora bene dove c'è un pezzo («In blocco», «Esce dallo scontro», missioni). Fatica dove la scena esce dal turno base: agguato, alleato, oggetto, magia. Il tempo resta la fonte principale di errori (7 PG riposati, due ore sbagliate).

### 4. Bilanciamento
B1–B4. La scala delle creature per rarità è molto ripida (×27 al raro). Le stime di difficoltà sbagliano in tutte e due le direzioni. L'allegato vale +2 su 100. Il Colpo Furtivo, se il bersaglio vede, è uguale all'attacco base. Sono segnalazioni: la regola resta del Master.

### 5. Funzioni nuove utili (come pezzi)
- l'**uso di un oggetto** come gesto in scontro, anche «a testo»;
- l'**ordine d'iniziativa** modificabile e lo status **Sorpreso**;
- un **PNG come combattente** con la sua parte (il server c'è);
- la **soglia** nella richiesta di tiro e il **verdetto** nel risultato;
- le **statistiche derivate e gli oggetti come allegati**;
- il **«fino a»** del tempo e la **data assoluta** delle scadenze;
- l'**elenco «chi conosco»** del giocatore e la rivelazione multipla;
- il **luogo come entità** (ponte, Rovine) legato a incontri ed eventi;
- il **tipo della creatura** e le sue armi;
- lo **stato di un PNG** (prigioniero, fuggito, assente) e la **carica** (magistrata);
- la **promozione di un segnaposto** a PNG;
- l'**oggetto tenuto da un PNG** con l'evento di consegna;
- una **ricarica e una durata in tempo di gioco** nella Forgia (il motore le ha).

## 3. Temi da guardare da vicino
- **La prima magia (Silenzio).** Il percorso del giocatore funziona: Gioca › Combattimento › Usa abilità › Incantesimi › «Tira e applica». I MP scendono di 25. L'avviso di overcast arriva prima del lancio, e questo è buono. Il guaio è la Forgia. «Modifica statistiche» elenca solo le statistiche di combattimento. La variazione è in %. La durata arriva al massimo a 99 turni. La ricarica è solo in turni (`wizardsMagic.tsx:210`), mentre il motore ha minuti, ore, giorni e «usi per scontro o giorno» (`mech.py:124,335-342`). La strada che oggi esiste (status «Silenzioso» con un modificatore sulla derivata Furtività, `modificatori.py:126-131`) non è proposta. Anche percorrendola, il d100 non leggerebbe la Furtività (N5). Per Steve: nessuno status, nessun timer, l'esito del backlash non si vede, parole nuove.
- **Oggetti in scontro (il sale).** È il caso N1. Prima di aggiungere un comando, conviene provare la strada nascosta: dare al sale un Uso nel Catalogo, con una skill che applica «Accecato» e «consuma».
- **Alleati PNG (Conan).** N12. Il pezzo c'è nel server (`PngIn`, D224) e manca nell'interfaccia.
- **Sorpresa e iniziativa.** N2. La regola «sorpresi» è del Master (Domande).
- **Tiro per colpire.** N3 e B4. Prima di toccare i numeri, il tiro va mostrato e salvato.
- **«Chiudi scontro» ed EXP della fuga e della resa.** Migliorato. Resta da dire nella finestra la parte di EXP del fuggito (0,5) e distinguere la resa dalla fuga (N17).
- **Missioni.** L'EXP si scrive a mano nella Finestra di stato (conf. #7). Le scadenze sono relative (N10). Le chiuse non dicono che cosa hanno dato. «Taglia su Dante» è una missione pubblica su un PG di prova (vedi Artefatti).
- **«Il tempo passa».** N8. È il rilievo più frequente per Alfred.
- **Rivelazione dei PNG e PNG conosciuti.** N9. Il menu che non si apre è del banco. L'assenza di un elenco è del programma.
- **Stima dei mostri rari.** B1. Guardiano Lv 8 raro: Vita 5400 contro le 100 di un Lv 3 comune.

## 4. Da non toccare
- **La richiesta di tiro, una volta trovata**: «Qui il Master ha già deciso la soglia: mi è piaciuto» (T55). «Rispondi con un tiro» compila il motivo (T67 «Come previsto»).
- **L'allegato che si somma da solo**: «Mi ha fatto piacere che il +2 sia comparso sia in «ALLEGATI» sia nel totale» (T60).
- **Invisibile che conta e si toglie da solo**: critico pieno (T71); «il programma lo gestisce» (ord. 35).
- **Il Registro dello scontro**: «Utile» (T73).
- **La chiusura unica di scontro e incontro**: «Fatica 2, perché tutto funziona» (ord. 36).
- **Il Racconto della sessione**: «c'è, e include scontri, EXP, diario … Utile» (T91).
- **Calendario e «Prossimamente»**: il consiglio trovato al primo colpo (T67). Le scadenze lette «fra 3 g» (T56 «mi basta»).
- **«In blocco»**: «Prova riuscita, poi Crea» (ord. 31, 39), con il messaggio d'errore chiaro sul segnaposto.
- **L'avviso di overcast prima del lancio** (T95), e **«Guarda come Vesper»** per verificare ciò che vede il giocatore (ord. 48).
- **Le missioni chiuse nella scheda** con data ed esito (T93), e **il Diario** salvato (ord. 46).

## Artefatti della simulazione
- **F5 non ricarica nel pannello** (nota del regista, T78). Spiega la «scheda in ritardo» ai T59–60, T78 e forse T50 e T70. Non va contato come difetto. Resta vera solo l'assenza di avvisi.
- **Il menu nativo non si apre** (T78, T79, T88: «Con chi»). È del banco.
- **Navigazione del regista nella scheda di Steve** (T79 «la pagina è tornata su Personaggio da sola»). Clic di Alfred senza tabId (ord. 29).
- **Errori di conto delle ore del regista** (ord. 39 e 46). Non sono del programma, ma mostrano che serve il «fino a» (N8).
- **Ordine degli eventi** (T96): il riposo di 6 h segnato dopo il lancio di Silenzio. È dell'ordine fra regista, Steve e Alfred.
- **Riassunti di contesto finiti nel registro** (T62: il riassunto di Steve, con «tester» e la regola della password). Al T63 il messaggio del Master è un promemoria di sistema: la soglia 50 del tiro di Furtività non è nel registro. Non contare il T63 come dato sul tiro.
- **Errori dello strumento** («richiede prima uno screenshot», T84, T85, T90) e **lettura con zoom a bassa risoluzione** (T87). **Lettura del testo della pagina** (T66) invece della vista.
- **Suggerimenti della regia.**
  - T51: «la trovi nella scheda, nella parte Missioni, fra le chiuse».
  - T55: «arriva sulla plancia «Gioca»».
  - T57: «c'entra la mano, il Kit».
  - T58: «guarda poi la scheda».
  - T71: «Il magro … è lo Sgherro A».
  - T74: «Passa dopo ogni tua azione».
  - T79: «prova con le frecce».

  Le «scoperte» di quei turni non sono dati di trovabilità.
- **Regole decise dall'Auto-GM** (vanno nelle Domande, non contano come regole): la Furtività «statistica, non allegabile» (T64), i nemici sorpresi saltano il round (ord. 42), Silenzio come −15 alla soglia (T96), «Colpo Furtivo solo se non visto» (T88), l'EXP delle missioni (+12, +8).
- **«Taglia su Dante»** è una missione pubblica su un altro PG di prova del DB condiviso (ord. 48). Non è una fuga, ma un nuovo giocatore vede un nome che non conosce.
- **Il registro del regista** dice «Alfred legge la Furtività come d100 6» contro il 67 di Steve (ord. 45). Probabile cifra tagliata nella lettura: non va contato.

## Domande al Master (solo nuove)
1. **Statistiche nei tiri.** Furtività, Lettura e le altre derivate si sommano a un d100 fuori scontro? Come (valore pieno, una parte)? Il Kit da Scasso, un oggetto, dà un bonus?
2. **Valore di un'abilità allegata.** +2 per grado su 100 è voluto?
3. **Invisibile e colpo.** Chi attacca da non visto ha un bonus a colpire, o il colpo è certo? Da Invisibile il Colpo Furtivo può mancare (T84)?
4. **Sorpresa.** I sorpresi saltano il primo round (decisione dell'Auto-GM, ord. 42)? Chi la decide, e con quale tiro?
5. **Resa contro fuga.** Un nemico che si arrende dà l'EXP del fuggito (0,5), dell'inerme, o intera? Un prigioniero (Ugo, Gaspare) dà altro?
6. **Silenzio.** 25 MP, 10 minuti, «una volta per notte»: vanno bene? Sfera Ventus (supposta)? Un incantesimo insegnato da un PNG a chi non ha la sfera va sempre in overcast con backlash 10%?
7. **Ricarica «per scena».** Esiste come unità di gioco, o basta «per scontro» e «per giorno», che il motore già ha?
8. **Rarità delle creature.** Raro = ×27 su Vita e danno rispetto al comune: voluto? Un Lv 8 raro davanti a un PG Lv 1 (EXP 243%)?
9. **Tempo dei tentativi.** «Due tentativi, un quarto d'ora» (T62): il tempo di un'azione fuori scontro deve passare anche nel programma?
10. **Scadenze.** «Prima del consiglio» è una data del mondo o una durata dall'apertura?
11. **Decisioni dell'Auto-GM da rivedere.**
    - Il Consorzio della Torre come Associazione, segreto solo nella descrizione.
    - Merrow Lv 20, non rivelato.
    - Berta Lv 10.
    - Orsolina Vell Lv 12, ruolo «Cittadino».
    - Ugo «guardia».
    - Gaspare segnato «inerme».
    - Barbarossa solo un nome.
    - Il Guardiano costrutto Lv 8 raro che odia il sale, e il sale che acceca.
    - Il Sigillo senza rarità.
    - Pietrafonda come origine solo testuale.
    - Le Rovine del Tempio Antico non create come luogo.
    - La porta che sussurra «Riddic».
    - Il libro dato a Elena con «Sposta».

## 6. Per i turni 101–150
**Funzioni mai toccate**
- **Level up (prioritario).** Vesper è al 58%. Portalo oltre il 100% con l'EXP di uno scontro, non a mano, per vedere il passaggio da solo (`rules.gain_exp`). Poi Steve apre «Level up». Si misurano: l'avviso, i punti, le statistiche, il talento al livello (`next_talent_level`), la protezione Lv 1–2 che cade, il Power rank.
- **Oggetto con Uso.** Alfred dà al sale, o a una pozione, un Uso dal Catalogo (Ciò che dà e l'uso: una skill, «consuma», «dalla borsa»). Steve lo usa fuori scontro («Usa» in Inventario) e dentro (sotto «Abilità»). Si misura se il pezzo nascosto basta (N1).
- **Silenzio fatto con gli status.** Alfred prova la strada esistente: un incantesimo che applica uno status «Silenzioso» di 10 minuti con un modificatore sulla derivata Furtività. Si guarda se la scheda mostra Furtività 26,8, lo status e il tempo che resta. La ricarica si prova dall'editor delle abilità (Mondo › Abilità), con unità in ore o «per giorno».
- **Improvvisa.** Steve compone un incantesimo al momento. Al T99 il campo era bloccato su «Carico sfere e modelli…»: va verificato.
- **Ferite e riposo.** Vesper scende sotto metà Vita e riposa: si misura la rigenerazione (conf. Domanda 9 della prima parte).
- **Commercio.** Un mercante che vende (Corone al PNG): si misura il percorso alternativo a «Butta», e «Sposta» del Master verso un PNG.
- **Fama e reputazione.** Vesper ha esposto Riddic: «Reputazione 0» resta tale? Il Master la cambia, e Steve la trova?
- **Organizzazioni.** Vesper entra nel Consiglio o in una gilda (seggi e ranghi, D495): Alfred dal Master, Steve dalla scheda.
- **Oggetto da leggere** («Lettera di Merrow a Riddic», ordine 52 in corso): verifica del rilievo #10 della prima parte (testo leggibile al clic).
- **Secondo giocatore**, se il banco lo regge: «Passa» fra PG, Diario «Gruppo», EXP divisa, tempo asincrono.

**Banco**
- Ricaricare cliccando la voce del menu, mai F5. Nessuna navigazione del regista nella scheda di Steve.
- Ogni messaggio del Master scritto per intero nel registro, anche dopo una compattazione (T63).
- Ore calcolate con un orologio annotato prima di ogni ordine ad Alfred.

File letti:
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\registro.md`
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\alfred.md`
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\supervisor.md`
- `C:\Project\Statisfy Sheet Manager\.claude\skills\tavolo\riferimenti\fasce.md`

File verificati nel codice:
- `C:\Project\Statisfy Sheet Manager\backend\app\engine.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\oggetti.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\mech.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\modificatori.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\ricompense.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\regole.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\routers\scontri.py`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\BattleB1.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\BattleParts.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\ChiusuraScontro.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\CombatantCard.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\oggetti\ComportamentoOggetto.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\Inventory.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\TempoWin.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\Plancia.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\PlanciaGiocatore.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\Scheda.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\layout\nav.ts`
- `C:\Project\Statisfy Sheet Manager\frontend\src\forge\wizardsMagic.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\forge\wizardsWorld.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\forge\wizardOggetto.tsx`
