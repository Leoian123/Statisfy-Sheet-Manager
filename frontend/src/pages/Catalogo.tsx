/* Catalogo del mondo (Mondo → Catalogo, solo Master): gli editor delle voci che il resto del programma indica per id.
   Statistiche · Risorse e contesti · Magia (sfere, dei, domini) · Status · Etichette (D368) · Elenchi (D535) · Dotazioni (D527) · Titoli · Talenti · Classi · Razze · Oggetti · Opere (D682) · Qualità (D647) · Pezzi e Progetti (D645) ·
   Categorie degli oggetti · Guadagno (D610) · Preset dei PNG (D515) · Bestiario · Gruppi · Calendari (D380) · Import/Export (D355) · Da completare (D360). Le abilità hanno la loro scheda
   accanto (Mondo → Abilità). Ogni editor ha il suo indirizzo: /master/catalogo/<sezione>. */
import { NavLink, Navigate, useParams } from "react-router-dom";
import { Bestiario } from "./catalogo/Bestiario";
import { Calendari } from "./catalogo/Calendari";
import { CategorieOggetti, Oggetti } from "./catalogo/Oggetti";
import { Classi } from "./catalogo/Classi";
import { DaCompletare } from "./catalogo/DaCompletare";
import { Dotazioni } from "./catalogo/Dotazioni";
import { Elenchi } from "./catalogo/Elenchi";
import { Etichette } from "./catalogo/Etichette";
import { VociGuadagno } from "./catalogo/VociGuadagno";
import { Gruppi } from "./catalogo/Gruppi";
import { ImportExport } from "./catalogo/ImportExport";
import { Magia } from "./catalogo/Magia";
import { Opere } from "./catalogo/Opere";
import { Preset } from "./catalogo/Preset";
import { Pezzi } from "./catalogo/Pezzi";
import { Progetti } from "./catalogo/Progetti";
import { Qualita } from "./catalogo/Qualita";
import { Razze } from "./catalogo/Razze";
import { Risorse } from "./catalogo/Risorse";
import { Statistiche } from "./catalogo/Statistiche";
import { StatusCatalogo } from "./catalogo/StatusCatalogo";
import { Talenti } from "./catalogo/Talenti";
import { Titoli } from "./catalogo/Titoli";
import "../styles/abilita.css";
import "../styles/catalogo.css";

const SEZIONI = [
  { key: "da-completare", label: "Da completare", titolo: "Gli abbozzi di ogni tipo e le descrizioni che aspettano i loro pezzi, in un elenco solo", vista: DaCompletare },
  { key: "statistiche", label: "Statistiche", titolo: "Codice, nome, Fede e Fortuna", vista: Statistiche },
  { key: "risorse", label: "Risorse", titolo: "Risorse, formule, rigenerazioni e contesti", vista: Risorse },
  { key: "magia", label: "Magia", titolo: "Sfere, compatibilità, dei e domini divini", vista: Magia },
  { key: "status", label: "Status", titolo: "Status, derivati, flag e combinazioni", vista: StatusCatalogo },
  { key: "etichette", label: "Etichette", titolo: "Le etichette delle meccaniche («Proiettile», «Arma»), indicate per id", vista: Etichette },
  { key: "elenchi", label: "Elenchi", titolo: "Gli elenchi che la Forgia propone: ambienti, categorie di bottino, modi di acquisizione, rapporti fra razze", vista: Elenchi },
  { key: "dotazioni", label: "Dotazioni", titolo: "Ciò che ogni personaggio ha dalla nascita, qualunque sia la sua classe", vista: Dotazioni },
  { key: "titoli", label: "Titoli", titolo: "Titoli: rarità, bonus, abilità e status che concedono", vista: Titoli },
  { key: "talenti", label: "Talenti", titolo: "Talenti: effetto, rarità e, se servono, bonus e concessioni", vista: Talenti },
  { key: "classi", label: "Classi", titolo: "Classi: albero, rarità, bonus, abilità e status che concedono", vista: Classi },
  { key: "razze", label: "Razze", titolo: "Razze: altri nomi, bonus, abilità e status che concedono", vista: Razze },
  { key: "oggetti", label: "Oggetti", titolo: "Oggetti: categorie, slot, requisiti, valore, peso; dare a un PG, a un PNG o a una creatura", vista: Oggetti },
  { key: "opere", label: "Opere", titolo: "Gli oggetti creati o rielaborati da qualcuno, con i loro numeri, le promesse e i difetti", vista: Opere },
  { key: "qualita", label: "Qualità", titolo: "La scala di com'è riuscito ciò che si crea, dalla peggiore alla migliore", vista: Qualita },
  { key: "pezzi", label: "Pezzi", titolo: "Le parti di un lavoro d'artigiano: che cosa promettono, come si fanno, che cosa consumano; e i mestieri che si aiutano", vista: Pezzi },
  { key: "progetti", label: "Progetti", titolo: "Quali pezzi, su quale oggetto, con quale ambizione", vista: Progetti },
  { key: "categorie-oggetti", label: "Categorie oggetti", titolo: "Le categorie degli oggetti: un albero con più genitori", vista: CategorieOggetti },
  { key: "guadagno", label: "Guadagno", titolo: "Le voci del guadagno: che cosa sommano del registro degli scambi, e su quale periodo", vista: VociGuadagno },
  { key: "preset", label: "Preset", titolo: "I preset dei PNG: fasce, scale, nomi, spunti e pezzi per id, ambito, FONTE e PROPOSTA (D515)", vista: Preset },
  { key: "bestiario", label: "Bestiario", titolo: "Le specie delle creature", vista: Bestiario },
  { key: "gruppi", label: "Gruppi", titolo: "Chi viaggia insieme: PG, PNG e creature", vista: Gruppi },
  { key: "calendari", label: "Calendari", titolo: "Come si legge l'orologio della campagna: mesi, settimana, ere e la data all'apertura dell'MMO", vista: Calendari },
  { key: "import-export", label: "Import/Export", titolo: "Il catalogo in un file JSON: scarica, carica, prova a secco, conferma", vista: ImportExport },
] as const;

export function Catalogo() {
  const { sezione } = useParams();
  const scelta = SEZIONI.find((s) => s.key === sezione);
  if (!scelta) return <Navigate to="/master/catalogo/statistiche" replace />;
  const Vista = scelta.vista;
  return (
    <div className="ct-pagina">
      <nav className="ct-nav" aria-label="Sezioni del catalogo">
        {SEZIONI.map((s) => <NavLink key={s.key} to={`/master/catalogo/${s.key}`} className="ct-voce" title={s.titolo}>{s.label}</NavLink>)}
      </nav>
      <Vista key={scelta.key} />
    </div>
  );
}
