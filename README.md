# ADO — Agentic Development Orchestrator

ADO è un'applicazione Python locale che coordina attività di sviluppo
software tramite Codex SDK e un Reviewer AI indipendente. È un MVP
sperimentale, orientato al caso d'uso Bash Trainer.

## Stato e capacità

ADO dispone di `WorkflowEngine` e `WorkflowRunner` per coordinare
programmaticamente pianificazione, revisione del piano, implementazione,
test, revisione del codice ed eventuali correzioni. I componenti
includono `CodexClient`, `ReviewerClient`, `TestExecutor`,
`GitDiffCollector` e `SessionLogger`. Il Runner è un'interfaccia Python;
la CLI attuale non avvia né gestisce workflow.

La validazione end-to-end registrata il 14 dicembre 2026 si è conclusa
con esiti approvati nelle revisioni e stato finale COMPLETED. L'esecuzione
ha aggiunto un test al progetto Bash Trainer e la suite del repository
destinatario ha riportato 206 passed e 1 skipped. I dettagli sono in
[Validazione end-to-end](docs/e2e-validation.md). Questo risultato
documenta quella specifica esecuzione: i cicli automatici di correzione
non sono stati validati in un E2E reale.

## CLI disponibile

```powershell
ado --version
ado check
```

`ado --version` mostra la versione; `ado check` mostra le versioni di
Python e dei pacchetti richiesti. Non esiste ancora un comando CLI per
creare, avviare, monitorare, approvare, riprendere o interrompere un
workflow.

## Requisiti e installazione

- Python 3.14 o superiore.
- Git disponibile nel `PATH`.
- Credenziali e configurazione per le integrazioni reali Codex e
  Reviewer.

Da PowerShell, nella directory del repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Configurare `.env` a partire da `.env.example`. Non versionare né
condividere il file `.env`.

## Test

```powershell
pytest
```

La suite del progetto ADO copre componenti e orchestrazione, in larga
parte con collaboratori fake. Il risultato 206 passed e 1 skipped
riportato sopra appartiene alla suite del repository Bash Trainer usata
nella validazione E2E e non è il conteggio dei test ADO.

## Documentazione

- [Architettura](docs/architecture.md)
- [Workflow programmatico](docs/workflow.md)
- [Roadmap e stato](docs/roadmap.md)
- [Decisioni e limiti dell'MVP](docs/mvp-decisions.md)
- [Validazione end-to-end](docs/e2e-validation.md)
