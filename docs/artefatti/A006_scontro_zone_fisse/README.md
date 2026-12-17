<!-- ARTEFATTO
id: A006
tipo: confronto # la pagina dello scontro com'è oggi e la proposta, nella stessa tela
stato: realizzato # scelta tecnica 5833
data: 2026-12-17
ramo: Post_Migrazione_1
revisione_schema: 0136
coppia: —
decisioni: [D501, D503]
lato: tecnica
-->

# A006 — Scontro: comandi fermi, niente sovrapposizioni

Mockup della pagina dello scontro. Nasce dai rilievi della Sessione 01 del tavolo di gruppo
(`docs/sessioni/Gruppo/Sessione_01/rilievi.md`, rilievo 5): i comandi si spostano e il primo clic va a vuoto.

La tela è su claude.ai (privata): https://claude.ai/artifact/6cUPLw1DEeVUmWTJfbDeny

Contiene tre tavole:
- **Oggi** (`Main.dc.html`): la pagina com'è adesso. È interattiva: si accendono gli eventi e si misura quanto si sposta «Passa».
- **Proposta** (`Proposta.dc.html`): zone ad altezza fissa, nessun riquadro sopra un altro. Gli stessi eventi lasciano «Passa» fermo.
- **A 375 px** (`Telefono.dc.html`): la proposta su telefono.

I file di questa cartella sono la copia delle sorgenti della tela. Il formato `.dc.html` lo legge solo l'editor della tela.

Che cosa mostra la proposta, in quattro regole:
1. Ogni zona ha un'altezza fissa: barra dei turni, effetti in corso, campo, comandi, conferma. Ciò che non ci sta scorre dentro la sua zona.
2. Nessun riquadro si apre sopra un altro.
   - Il menu del Master diventa una linguetta del pannello laterale.
   - La scheda del combattente va nella linguetta «Dettaglio».
   - Gli avvisi vanno nella riga «Ultimo».
3. Ciò che arriva dopo sostituisce un contenuto, non se ne aggiunge: la reazione prende il posto del sottomenu.
4. A 375 px l'ordine cambia e le altezze restano: i comandi vengono subito dopo il campo, il pannello in fondo.
