/* Catalogo → Da completare (solo Master, D360). Un elenco solo di ciò che aspetta il Master: gli abbozzi di ogni tipo
   (voci nate da un nome scritto al volo, D6) e le descrizioni che aspettano i loro pezzi (maledizioni con «Bonus:» e
   «Malus:», D343; esemplari con «Passiva:», D349). Una riga per voce, il motivo al passaggio del mouse; il clic apre
   la voce nel suo editor. Le righe le dà il server (app/da_completare.py). */
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { catalogoApi } from "../../api/catalogo";
import { Attesa, altezza, useSezione } from "../../components/catalogo/Comuni";
import { Win } from "../../components/Win";
import { filtraRighe, indirizzoRiga, tipiPresenti } from "../../lib/daCompletare";
import { TIPO_BREVE } from "../../lib/abilita";

const TITOLO = "Da completare";

export function DaCompletare() {
  const { dati, errore } = useSezione(catalogoApi.daCompletare);
  const [testo, setTesto] = useState("");
  const [tipo, setTipo] = useState("");
  const righe = dati?.righe ?? [];
  const visibili = useMemo(() => filtraRighe(righe, testo, tipo), [righe, testo, tipo]);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const tipi = tipiPresenti(righe);
  return (
    <div className="stack">
      <Win title={TITOLO} right={<span className="chip gold ab-chip" title="Voci che aspettano di essere completate">{righe.length}</span>}>
        <div className="ab-filtri">
          <input className="input" type="search" value={testo} placeholder="Cerca per nome, tipo o motivo" aria-label="Cerca fra le voci da completare"
                 onChange={(e) => setTesto(e.target.value)} />
          <select className="input" value={tipo} aria-label="Tipo" onChange={(e) => setTipo(e.target.value)}>
            <option value="">Tutti i tipi</option>
            {tipi.map((t) => <option key={t.tipo} value={t.tipo}>{t.tipo} ({t.n})</option>)}
          </select>
        </div>
        {visibili.length === 0
          ? <p className="small muted">{righe.length ? "Nessuna voce corrisponde al filtro." : "Niente da completare: ogni voce del catalogo è curata."}</p>
          : (
            <ul className="ab-righe scroll-y" style={altezza("min(70vh, 680px)")} aria-label="Voci da completare">
              {visibili.map((r) => {
                const dove = indirizzoRiga(r);
                const corpo = <>
                  <span className="ab-nome">{r.nome}</span>
                  <span className="ab-sotto small muted">{r.tipo_nome}{r.sottotipo ? ` · ${(TIPO_BREVE as Record<string, string>)[r.sottotipo] ?? r.sottotipo}` : ""}</span>
                  <span className="chip gold ab-chip">{r.tipo === "esemplare" || r.tipo_nome === "Maledizione" ? "pezzi" : "abbozzo"}</span>
                </>;
                return (
                  <li key={`${r.tipo}-${r.id}`}>
                    {dove
                      ? <Link to={dove} className="ab-riga" title={`${r.motivo}\nClic: apre la voce nel suo editor.`}>{corpo}</Link>
                      : <span className="ab-riga" title={`${r.motivo}\nQuesto tipo non ha ancora un editor che apra la voce.`}>{corpo}</span>}
                  </li>
                );
              })}
            </ul>
          )}
        <p className="hint">{visibili.length} su {righe.length} · passa sopra a una riga per il motivo, clicca per aprirla. Un abbozzo lascia l'elenco quando lo salvi dal suo editor; una maledizione quando ha modificatori o concessioni; un esemplare quando ha una passiva sua.</p>
      </Win>
    </div>
  );
}
