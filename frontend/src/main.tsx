import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "./styles/base.css";
import "./styles/app.css";
import "./styles/og.css";
import "./styles/inventory.css";
import "./styles/mech.css";
import { App } from "./App";
import { ConfineErrore } from "./components/ConfineErrore";
import { registraApp } from "./lib/installabile";

registraApp();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* D504: un errore di disegno mostra un messaggio e «Ricarica», non una pagina bianca */}
    <ConfineErrore>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <App />
      </BrowserRouter>
    </ConfineErrore>
  </StrictMode>,
);
