/* Il confine d'errore alla radice dell'app (D504; tavolo simulato del 7 dicembre, N42: una pagina bianca senza un
   messaggio né un modo di ripartire). Un errore di disegno in qualsiasi pagina mostra che cosa è successo e
   «Ricarica»; niente si perde sul server, che salva a ogni gesto. */
import { Component, type ErrorInfo, type ReactNode } from "react";

interface Stato { errore: Error | null }

export class ConfineErrore extends Component<{ children: ReactNode }, Stato> {
  state: Stato = { errore: null };

  static getDerivedStateFromError(errore: Error): Stato {
    return { errore };
  }

  componentDidCatch(errore: Error, info: ErrorInfo): void {
    console.error("Errore nella pagina:", errore, info.componentStack);
  }

  render(): ReactNode {
    const { errore } = this.state;
    if (!errore) return this.props.children;
    return (
      <div role="alert" style={{ maxWidth: 520, margin: "12vh auto", padding: "0 16px" }}>
        <section className="win">
          <header className="win-h">Qualcosa si è rotto</header>
          <div className="win-b">
            <p className="small">La pagina non è riuscita a disegnarsi. Ciò che hai già fatto è salvato: ricaricando riparti da qui.</p>
            <p className="xs muted" style={{ overflowWrap: "anywhere" }}>{errore.message}</p>
            <div className="row" style={{ gap: 8, marginTop: 12 }}>
              <button type="button" className="btn primary" onClick={() => window.location.reload()}>Ricarica</button>
              <button type="button" className="btn" onClick={() => { window.location.href = "/"; }}>Torna all'inizio</button>
            </div>
          </div>
        </section>
      </div>
    );
  }
}
