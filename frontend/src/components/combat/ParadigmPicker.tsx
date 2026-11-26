/* Scelta del paradigma (D10): con quale nodo dell'albero si esegue l'abilità. Una riga compatta per albero, con un
   chip per nodo; il dettaglio (grado, padronanza) è nel suggerimento al passaggio del mouse. Parte dal predefinito:
   per una skill lei stessa, per un incantesimo la radice della conoscenza di ogni sua sfera.
   I nodi sono quelli validi (D64): l'abilità richiesta e le sue specializzazioni, mai la disciplina da cui deriva.
   Il nodo scelto decide il grado usato, quali abilità passive valgono (D112: quelle senza condizione d'uso, e quelle
   che dicono «vale usando» il nodo scelto o un suo antenato) e dove l'uso si registra. */
import type { ParadigmTree } from "../../api/scontri";
import { combinabile, gradoDi, nodiDi, nomeNodo, paradigmaDaMostrare, toccaNodo } from "../../lib/paradigma";
import "../../styles/paradigma.css";

interface Props {
  alberi: ParadigmTree[] | undefined;
  /** I nodi scelti (vuoto = i predefiniti). */
  scelti: number[];
  onChange: (nodi: number[]) => void;
  /** Il livello di lancio dell'incantesimo, se il catalogo lo indica: sotto quel grado il lancio è overcast. */
  livello?: number | null;
}

export function ParadigmPicker({ alberi, scelti, onChange, livello }: Props) {
  if (!alberi || !paradigmaDaMostrare(alberi)) return null;
  return (
    <div className="pdg" role="group" aria-label="Paradigma: con quale nodo esegui l'abilità">
      {alberi.filter((t) => t.sfera_id != null || t.nodi.length > 1).map((t, i) => {
        const miei = nodiDi(t, scelti);
        const grado = gradoDi(t, scelti);
        const over = t.sfera_id != null && livello != null && grado < livello;
        return (
          <div key={t.sfera_id ?? `a${i}`} className="pdg-row">
            <span className="label" title={`Grado complessivo dell'albero: ${t.complessivo}. È solo un'informazione.`}>
              {t.sfera ?? "Paradigma"}
            </span>
            <div className="pdg-nodi">
              {t.nodi.map((n) => {
                const on = miei.includes(n.id);
                const puo = on || combinabile(t, scelti, n);
                return (
                  <button key={n.id} type="button" className={`chip pdg-n${on ? " on" : ""}`} aria-pressed={on}
                    style={{ marginLeft: n.profondita ? 2 : 0 }}
                    onClick={() => onChange(toccaNodo(alberi, scelti, n.id))}
                    title={`${nomeNodo(n)}: grado ${n.grado}${(n.istanze ?? 1) > 1 ? ` (questa istanza: ${n.grado_istanza} su ${n.x}; l'uso si registra su questa)` : ` su ${n.x}`}${n.padroneggiato ? " · padroneggiato" : ""}\n`
                      + "Il nodo scelto decide il grado, quali abilità passive valgono (quelle che dicono «vale usando» questo nodo o un suo antenato, più quelle che valgono sempre) e dove l'uso si registra.\n"
                      + (on ? "Scelto. Tocca per toglierlo." : puo ? "Padroneggiato come quelli scelti: tocca per combinarlo (i gradi si sommano)."
                        : "Tocca per usare questo nodo al posto di quello scelto. Più nodi si combinano solo se ciascuno è padroneggiato.")}>
                    {n.profondita > 0 ? "↳ " : ""}{nomeNodo(n)} <small>{n.grado}</small>
                  </button>
                );
              })}
              {!t.nodi.length && <span className="xs muted" title="Si può lanciare un incantesimo senza conoscerne la sfera: vale grado 0.">non studiata</span>}
            </div>
            <span className={`xs ${over ? "pdg-over" : "muted"}`}
              title={over ? `Grado ${grado} sotto il livello di lancio ${livello}: il lancio conta come overcast. Il Master può toglierlo dopo.`
                : livello != null && t.sfera_id != null ? `Livello di lancio ${livello}` : undefined}>
              grado {grado}{over ? " · overcast" : ""}
            </span>
          </div>
        );
      })}
    </div>
  );
}
