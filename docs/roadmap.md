# Roadmap e stato del progetto ADO

## 1. Obiettivo e priorità

ADO nasce per automatizzare in modo controllato il ciclo di sviluppo del
progetto Bash Trainer e, parallelamente, consentire di sperimentare
Codex SDK e sistemi agentici.

La priorità è mantenere ADO piccolo e utile. L'evoluzione
dell'orchestratore non deve diventare un obiettivo autonomo che ritardi
il completamento di Bash Trainer.

## 2. Stato al checkpoint corrente

### Completato e coperto da test unitari

-   [x] Struttura Python e installazione in editable mode.
-   [x] CLI di base: `ado --version` e `ado check`.
-   [x] Modelli di stato e decisioni.
-   [x] WorkflowEngine con validazione delle transizioni.
-   [x] Gestione delle decisioni del Reviewer.
-   [x] Contatori separati per revisioni del piano e del codice.
-   [x] Escalation a `HUMAN_REVIEW` dopo tre cicli di correzione.
-   [x] CodexClient con modalità read-only e workspace-write.
-   [x] Gestione di timeout e interruzioni del CodexClient.
-   [x] ReviewerClient con risposta strutturata.
-   [x] SessionLogger con log JSONL locali.
-   [x] TestExecutor.
-   [x] GitDiffCollector.
-   [x] WorkflowRunner per il coordinamento delle fasi.
-   [x] Test del workflow con collaboratori fake.
-   [x] **Suite complessiva: 69 passed.**

### Verifiche di integrazione già effettuate

-   [x] Smoke test del Codex SDK eseguito con successo in un controllo
    dedicato.

Lo smoke test del singolo client non costituisce ancora una prova
end-to-end del workflow completo con Codex e Reviewer reali.

## 3. Attività successive

Le attività seguenti sono proposte per le prossime milestone e non sono
da considerarsi implementate.

### Milestone A --- Validazione end-to-end

-   [ ] Preparare una workspace di test isolata e un repository Git
    dedicato.
-   [ ] Eseguire un workflow completo con Codex e Reviewer reali.
-   [ ] Verificare coerenza di piano, implementazione, test e revisione.
-   [ ] Verificare log, timeout, errori ed escalation.
-   [ ] Controllare le autorizzazioni e le directory scrivibili
    effettive dell'ambiente Codex.

**Criterio di completamento:** un'esecuzione reale ripetibile, con
risultati e log ispezionabili, senza coinvolgere dati aziendali.

### Milestone B --- Gestione dell'intervento umano

-   [ ] Definire come l'utente esamina il feedback e decide il seguito.
-   [ ] Definire come riprendere un workflow sospeso in `HUMAN_REVIEW`.
-   [ ] Verificare la coerenza dello stato dopo la decisione umana.

**Criterio di completamento:** un workflow sospeso può essere esaminato
e ripreso attraverso un'interfaccia esplicita e testata.

### Milestone C --- Integrazione operativa con Bash Trainer

-   [ ] Configurare la workspace dedicata al repository Bash Trainer.
-   [ ] Definire il comando di test da eseguire.
-   [ ] Eseguire il workflow su una modifica circoscritta e
    verificabile.
-   [ ] Valutare l'utilità concreta dei report prodotti.

**Criterio di completamento:** ADO gestisce una modifica reale e
limitata di Bash Trainer, con verifica automatica e revisione
indipendente.

### Milestone D --- CLI e usabilità

-   [ ] Valutare quali comandi CLI servono oltre a `ado check`.
-   [ ] Rendere configurabili workspace, requisiti e comando di test.
-   [ ] Definire la presentazione del report finale.

Questa milestone va affrontata dopo aver verificato il workflow
end-to-end.

## 4. Fuori ambito per l'MVP

Non introdurre senza una necessità dimostrata:

-   database o State Store dedicato;
-   LangGraph;
-   Event Bus;
-   dashboard;
-   framework multi-agent general-purpose;
-   orchestrazione distribuita;
-   automazioni autonome non controllate.

## 5. Regola di avanzamento

1.  Completare una sola milestone.
2.  Eseguire i test pertinenti.
3.  Verificare il comportamento reale quando applicabile.
4.  Aggiornare roadmap e documentazione.
5.  Solo dopo, decidere se introdurre il passo successivo.

Il criterio guida resta il valore prodotto per Bash Trainer, non la
quantità di componenti aggiunti ad ADO.

## 6. Registro dei limiti da rivalutare

Le attività future non vanno considerate automaticamente necessarie. Per
ogni limite, consultare [Decisioni e limiti dell'MVP](mvp-decisions.md)
e riaprire il tema quando si presenta il relativo trigger concreto. In
particolare, la priorità immediata resta validare il workflow completo
con servizi reali in un ambiente isolato e provarlo su una modifica
circoscritta di Bash Trainer.
