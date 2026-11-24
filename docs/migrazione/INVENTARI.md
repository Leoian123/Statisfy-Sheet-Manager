# Inventari richiesti prima di implementare

Sono i due elenchi chiesti in [DECISIONI.md](DECISIONI.md) (D6 e D7). La colonna "Decisione" è **compilata dall'autore**.

Legenda:
- **F** = diventa un flag sulla definizione della statistica;
- **D** = dipendenza facoltativa (la formula la cerca con la funzione unica e gestisce l'assenza);
- **R** = rimossa (la nota dice da cosa è sostituita);
- **F + D** = la statistica si riconosce da un flag e la formula la tratta come dipendenza facoltativa.

---

## 0. Risposte ai tre punti che non stanno in una riga

### KI (righe 7–15): la risorsa diventa una voce di catalogo
Non resta una risorsa di sistema. Le risorse smettono di essere un elenco chiuso nel codice: ogni risorsa è una definizione con id e il Master può crearne di nuove. Il modello completo è nella sezione 3.1.

### Fede (riga 17): non diventa una risorsa
La Fede **si possiede, non si spende**. È una statistica emergente riconosciuta da un flag. Non è un costo e non è un requisito: determina la potenza del miracolo, `a + b × Fede` ([DECISIONI.md](DECISIONI.md) D16).

### File Excel (§2b): cancellati
I due file `.xlsx` reali vanno cancellati dal repository. Non serve un archivio.

---

## 1. Statistiche diverse dalle quattro di sistema (STR, DEX, VIT, INT)

### 1a. Formule derivate (`backend/app/rules.py`, `DERIVED`)

| # | Derivata | Dove | Statistica | Formula oggi | Come si attiva oggi | Decisione |
|---|---|---|---|---|---|---|
| 1 | `evasione` (Evasione) | `rules.py:162-165` | LCK | `(DEX + LCK) / 20` se il PG ha LCK, altrimenti `DEX / 20` | `_has(c, "LCK")` per codice | **F + D.** LCK è una statistica emergente con flag `fortuna`. La formula resta uguale. |
| 2 | `bonusFortuna` (Bonus Fortuna sui tiri) | `rules.py:212-215` | LCK | `LCK / 100` | `only_if: "LCK"` | **F + D.** Formula confermata: `LCK / 100`. Il divisore deve poter essere modificato da titoli e status (sezione 3.3). |
| 3 | `ki` (KI max) | `rules.py:216-218` | KI | `100 + KI×8` | `only_if: "KI"` | **R** come derivata Python. Diventa la formula del massimo nella definizione della risorsa KI (sezione 3.1). |
| 4 | `kiCombat` (Regen KI in combattimento) | `rules.py:219-220` | KI (presenza) + VIT | `VIT / 30` a turno | `only_if: "KI"` | **R** come derivata Python. Diventa un dato di rigenerazione della risorsa KI. |
| 5 | `kiFuori` (Regen KI fuori combattimento) | `rules.py:221-222` | KI (presenza) + VIT | `VIT / 15` al minuto | `only_if: "KI"` | **R**, come la riga 4. |
| 6 | `kiMeditazione` (Regen KI in meditazione) | `rules.py:223-224` | KI (presenza) + VIT | `VIT / 5` al minuto | `only_if: "KI"` | **R**, come la riga 4. |

Infrastruttura:
- `_has(c, code)` e `derived_for` con `only_if`: da rifare. Il riconoscimento avviene per flag o per id, mai per codice.
- `explain` e la regex `\b(STR|DEX|VIT|INT|LCK|KI)\b`: eliminata.

### 1b. KI come risorsa (motore e router)

Decisione unica per tutte le righe: **la risorsa diventa una voce di catalogo** (sezione 3.1). Ogni elenco fisso sparisce.

| # | Punto | Dove | Cosa fa | Decisione |
|---|---|---|---|---|
| 7 | Risorse del PG | `rules.py:1503-1504`, `1520` | `RESOURCE_KEYS = (hp, mp, sp, ki)`; errore "il personaggio non ha la statistica KI" | **R.** Sostituito dalle risorse che il personaggio possiede. L'errore diventa "il personaggio non possiede questa risorsa". |
| 8 | Fine turno sulla scheda | `rules.py:1568-1577`, `routers/combat.py:74-75` | rigenera KI con la derivata `kiCombat` | **R.** La rigenerazione si legge dalla definizione di ogni risorsa posseduta. |
| 9 | Combattente nello scontro | `engine.py:1428-1445`, `routers/scontri.py:191-194` | parametri dedicati `ki`, `ki_max`, `ki_regen` | **R.** Una sola struttura generica: risorse del combattente indicizzate per id. |
| 10 | Rigenerazione a turno nel motore | `engine.py:1310-1311` | `if "ki" in c` | **R.** Ciclo sulle risorse possedute. |
| 11 | Costi delle abilità | `engine.py:960`, `979`, `1245`; `forge.py:52`; `mech.py:81` | elenco `("MP","SP","KI","HP")` | **R.** Il costo punta alla risorsa per id. FEDE esce dall'elenco (riga 17). |
| 12 | Azione "risorsa" della meccanica | `mech.py:146` | `Literal["", "hp", "mp", "sp", "ki"]` | **R.** Riferimento alla risorsa per id. |
| 13 | Sincronizzazione scontro ↔ scheda | `routers/scontri.py:273`, `286`; `routers/ability_use.py:196`; `routers/simulatore.py:61-62` | ciclo su `("hp","mp","sp","ki")` | **R.** Ciclo sulle risorse possedute. |
| 14 | Effetti manuali sul pannello | `schemas.py:280` | `spend_ki`, `restore_ki` | **R.** Operazioni generiche "spendi" e "ripristina" con l'id della risorsa. |
| 15 | Frontend | `api/mech.ts:42`, `MechEditor.tsx`, `MechStep.tsx`, `lib/resources.ts:8`, `PlayerHud.tsx`, `ActionPanel.tsx`, `Bar.tsx`, `CombatPanel.tsx`, `sections.tsx:108-111`, `styles/base.css:21` | barra, etichette e scelta della risorsa KI | **R.** Il frontend legge le risorse dalle API e mostra una barra per ogni risorsa posseduta. Etichetta e colore vengono dalla definizione. |

### 1c. Fede (FED / FEDE)

| # | Punto | Dove | Cosa fa | Decisione |
|---|---|---|---|---|
| 16 | `char_fede` | `rules.py:1376-1380` | trova la statistica con codice `FED`/`FEDE` o nome "fede" | **F.** Statistica emergente con flag `fede`. Nessun riconoscimento per codice o nome. |
| 17 | Costo in Fede | `mech.py:81`, `mech_templates.py:36`, `forge.py:52`, frontend `LAUNCH_RES` | FEDE è una "risorsa" di costo, ma non esiste fra le risorse del PG | **R** come costo e non diventa un requisito. La Fede determina la potenza del miracolo, `a + b × Fede` (D16). Il costo di un miracolo si sceglie alla creazione; il modello predefinito non ne ha. |

### 1d. FIN e AUT

| # | Punto | Dove | Cosa fa | Decisione |
|---|---|---|---|---|
| 18 | `FORGE_STATS` | `rules.py:748-749`, `rules.py:1401`, `routers/forge.py:131` | la Forgia propone STR, DEX, VIT, INT più FIN e AUT | **R.** La Forgia propone le quattro di sistema più **tutte** le statistiche emergenti presenti nel catalogo. FIN e AUT non hanno più un trattamento speciale. |
| 19 | Frontend | `forge/wizardsPg.tsx:8`, `:354` | copia di `FORGE_STATS` | **R.** Legge l'elenco dalle API. |

### 1e. LCK nel frontend ("Re dei Giochi")

| # | Punto | Dove | Cosa fa | Decisione |
|---|---|---|---|---|
| 20 | Bonus Fortuna ai tiri | `frontend/src/lib/attach.ts:18-41`; `routers/table.py:22-24`, `113-115` | riconosce un talento che si chiama "re dei giochi" | **R** il riconoscimento per nome. "Re dei Giochi" è un **titolo unico**, non un talento, e agisce tramite una passiva e un'abilità attiva (sezione 3.4). |

### 1f. CHA, WIS, SHA

Diventano statistiche emergenti senza altre decisioni.

---

## 2. Test legati all'import Excel (D7)

### 2a. Test che usano l'import

Tutte le proposte sono **approvate**, a due condizioni:
1. i test sostitutivi si scrivono **prima** di eliminare quelli vecchi;
2. va verificato davvero che `test_equipment.py` copra il caso "rarità vuota → Comune". Se non lo copre, il test va aggiunto.

| Test | File | Decisione |
|---|---|---|
| `test_import_main_file` | `tests/test_import.py:35` | Si elimina. Formula dei PV, `moltFis`, punti liberi, totali delle statistiche e questioni del Master diventano test unitari sulle regole, con dati sintetici. |
| `test_import_kelvin_file` | `tests/test_import.py:89` | Si elimina, dopo la verifica su `test_equipment.py`. |
| `test_dry_run_changes_nothing` | `tests/test_import.py:108` | Si elimina. |
| `test_import_permissions_and_bad_files` | `tests/test_import.py:118` | Si elimina. |
| `test_import_new_character` | `tests/test_import.py:154` | Si elimina. Il controllo sulle risorse iniziali passa a un test di creazione del PG. |
| `test_import_wrong_level_up_not_corrected` | `tests/test_import.py:168` | Si elimina. |
| I sette test di robustezza dell'upload | `tests/test_corner_cases.py:278-350` | Si eliminano, con gli helper `upload` e `tiny_xlsx`. |
| `test_import_master_only` | `tests/test_security.py:272` | Si elimina. |

### 2b. Altro da togliere con l'import

- **Backend**: `excel_import.py`, `routers/imports.py`, la registrazione in `main.py`, `openpyxl` in `requirements.txt`. Approvato.
- **Documentazione**: `docs/IMPORT_EXCEL.md`, la sezione in `docs/API.md`, `backend/README.md:27-30`. Approvato.
- **File di dati**: `Scheda_Personaggio_STATISFY.xlsx` e `Scheda_Personaggio_STATISFY_Kelvin.xlsx` vanno **cancellati**.
- **Riferimenti testuali**: le fonti "Excel", "Excel (Dante)", "Excel (Corax)" delle derivate, il testo in `Master.tsx:283` e i commenti in `mockup/data.js` vanno tolti. La nota "da confermare" sul Bonus Fortuna è risolta: vale `LCK / 100`.

Dopo la rimozione, nessuna funzione deve più sostituire per intero le liste di un personaggio. Il PATCH completo del Master resta l'unico punto con questo rischio e va corretto perché conservi gli id.

---

## 3. Regole che derivano da queste decisioni

### 3.1 Risorse

**Di sistema: HP, MP, SP**
- Esistono su ogni personaggio, non si possono eliminare e il motore può riferirvisi direttamente. La loro importanza non è configurabile.
- È configurabile solo la formula che ne calcola il massimo.

**Emergenti: KI e quelle future**
- Sono voci di catalogo create dal Master. Un personaggio le possiede solo se gli sono state assegnate.
- La formula si fornisce alla creazione della risorsa.

**Formula come dato**
- Stessa forma per tutte le risorse: un valore base più un elenco di termini, ciascuno fatto di statistica di riferimento (per id) e moltiplicatore.
- Seed: HP = `100 + VIT×15`; KI = `100 + KI×8`.
- La formula è un dato strutturato e validato, mai una stringa da interpretare o eseguire.
- Se un termine punta a una statistica che il personaggio non ha, vale zero.
- Le rigenerazioni seguono la stessa forma. Seed di KI: `VIT / 30` a turno in combattimento, `VIT / 15` al minuto fuori, `VIT / 5` al minuto in meditazione.
- Le derivate Python che oggi calcolano il massimo di una risorsa (HP, MP, SP, KI) passano alla definizione della risorsa. Elencale nella proposta dello schema.

**Correzione a D6**: restano chiusi solo gli slot, le quattro statistiche di sistema e le tre risorse di sistema.

### 3.2 Fede
- Statistica emergente, riconosciuta dal flag `fede`.
- Non è una risorsa e non ha un valore attuale da scalare.
- Non è un requisito: nei miracoli determina la potenza, `a + b × Fede` (D16).

### 3.3 Fortuna e modificatori sulle derivate
- LCK è una statistica emergente, riconosciuta dal flag `fortuna`.
- Bonus Fortuna: `LCK / 100`. Evasione: `(DEX + LCK) / 20` con la Fortuna, `DEX / 20` senza.
- Il valore di una derivata deve poter essere modificato da titoli, passive e status. La formula calcola il valore base; poi si applicano i modificatori che puntano a quella derivata per chiave. Si estende il meccanismo dei bonus che esiste già, senza casi speciali.
- I modificatori sono dati salvati su chi li concede. Nessun valore fisso nel codice.
- Il risultato può superare di molto la scala dei tiri: è voluto. Niente tetti, arrotondamenti o normalizzazioni. Percentuali, critici e visualizzazione devono reggere valori fuori scala.

### 3.4 Titoli che concedono abilità, e "Re dei Giochi"

**Regola generale**
- Un titolo può concedere abilità passive e attive. La definizione del titolo le elenca per id.
- Sono tratti, non dotazioni: chi possiede il titolo le ha, chi lo perde le perde. Non si copiano sul personaggio.
- Una passiva concessa da un titolo ha la stessa struttura di quelle nate dai cicli (una `Mech` sempre attiva). Cambia solo l'origine.
- Un titolo può essere `unico`: ha un solo possessore, e l'assegnazione a un secondo personaggio va rifiutata. Lo assegna il Master.

**Il caso specifico**
- "Re dei Giochi" è un titolo unico: spetta a chi per primo ha sbloccato la Fortuna come statistica. Nei dati oggi è un talento: va migrato a titolo.
- Concede la **passiva "Re dei Giochi"**: il Bonus Fortuna si calcola come `LCK / 50` invece di `LCK / 100`. È sempre attiva finché il personaggio possiede il titolo.
- Concede l'**abilità attiva "All In"**: per circa 10 turni il divisore diventa 1 (`LCK / 1`) e il bonus si applica a ogni prova. Si modella come uno status applicato a se stessi, con durata 10 turni.
- "All In" sostituisce il divisore della passiva, non si combina con esso.
- Alla scadenza di "All In" segue una conseguenza narrativa decisa dal Master. Il sistema non la calcola: avvisa solo il Master che lo status è terminato.

**Test richiesti**, con LCK 1500 su tiri a base 100:
- senza il titolo: +15;
- con il titolo: +30;
- con "All In" attivo: +1500;
- alla scadenza: di nuovo +30.

---

## 4. Da confermarmi nella proposta dello schema

Sono punti dove la decisione è presa ma un dettaglio resta aperto. Non scegliere da solo: proponi e chiedi.

1. *(Chiuso: D15.)* **Contesti di rigenerazione.** KI si rigenera in tre contesti (combattimento, fuori, meditazione). Proponimi come rappresentarli nella definizione della risorsa.
2. *(Chiuso: D16.)* **Conversione dei costi in Fede.** I miracoli che oggi hanno un costo in FEDE devono diventare miracoli con un requisito di Fede. Proponimi la regola di conversione dei valori esistenti e cosa diventa la risorsa predefinita del modello dei miracoli (`mech_templates.py:36`).
3. *(Chiuso: D17.)* **Precedenza fra modificatori della stessa derivata.** Per ora vale: lo status "All In" sostituisce la passiva. Proponimi una regola generale per quando più modificatori agiscono sullo stesso divisore.
4. **Formule di MP e SP.** Riporta i valori di seed presi dalle derivate attuali, così li verifico.