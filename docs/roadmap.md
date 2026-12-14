# Roadmap e stato del progetto ADO

## 1. Obiettivo e priorità

ADO nasce per automatizzare in modo controllato il ciclo di sviluppo del
progetto Bash Trainer e, parallelamente, consentire di sperimentare
Codex SDK e sistemi agentici. La priorità è mantenere ADO piccolo e
utile.

## 2. Implementato e coperto da test

- [x] Struttura Python e installazione in editable mode.
- [x] CLI di base: `ado --version` e `ado check`.
- [x] Modelli di stato, WorkflowEngine e WorkflowRunner
  programmatico.
- [x] Client Codex per pianificazione read-only e implementazione
  workspace-write; ReviewerClient con risposta strutturata.
- [x] TestExecutor, GitDiffCollector e SessionLogger JSONL.
- [x] Test unitari dei componenti e dell'orchestrazione con
  collaboratori fake.

## 3. Capacità verificate in esecuzioni reali

- [x] Smoke test del Codex SDK in un controllo dedicato.
- [x] Esecuzione E2E registrata su Bash Trainer il 14 dicembre 2026:
  pianificazione completata da Codex, Plan Review APPROVED, un test
  aggiunto, 206 passed e 1 skipped, Code Review APPROVED, stato finale
  COMPLETED. Vedi [registro E2E](e2e-validation.md).

Questa esecuzione non ha validato cicli automatici di correzione, né
dimostra funzionalità di recovery o ripresa da `HUMAN_REVIEW`.

## 4. Lavoro rimanente

### Interazione e ripresa umana

- [ ] Definire un'interfaccia completa per esaminare feedback,
  registrare la decisione e riprendere `HUMAN_REVIEW`.
- [ ] Definire e verificare la ricostruzione dello stato dopo
  interruzione; i log JSONL non forniscono recovery completo.

### Validazione aggiuntiva

- [ ] Validare i cicli automatici di correzione con un'esecuzione E2E
  reale.
- [ ] Valutare timeout, errori ed escalation nel contesto di esecuzioni
  reali ripetibili.
- [ ] Verificare le directory effettivamente scrivibili e i confini
  dell'ambiente Codex.

### CLI e usabilità

- [ ] Valutare comandi per configurare e avviare workflow, riportare
  risultati e gestire l'intervento umano. Attualmente la CLI espone
  solo `ado --version` e `ado check`.

## 5. Fuori ambito salvo necessità dimostrata

- Database o State Store dedicato.
- LangGraph, Event Bus o dashboard.
- Framework multi-agent general-purpose o orchestrazione distribuita.
- Automazioni autonome non controllate.

## 6. Regola di avanzamento

Per ogni passo, collegare il lavoro a un problema osservato o a un
requisito concreto di Bash Trainer, eseguire verifiche pertinenti e
aggiornare questa roadmap e la documentazione correlata. Consultare
[Decisioni e limiti dell'MVP](mvp-decisions.md) prima di ampliare
l'architettura.
