# ADO --- Agentic Development Orchestrator

ADO è un'applicazione Python locale che coordina attività di sviluppo
software tramite **Codex SDK** e un **Reviewer AI indipendente**.
L'orchestratore governa le fasi, le transizioni di stato, i test e i
cicli di revisione; gli agenti svolgono compiti circoscritti.

## Obiettivi

1.  Automatizzare in modo controllato analisi, pianificazione,
    implementazione e verifica del codice.
2.  Sperimentare l'impiego di agenti AI e i meccanismi di
    orchestrazione.

Il primo progetto destinatario è **Bash Trainer**. ADO è un **MVP
sperimentale**, volutamente minimale e orientato a questo caso d'uso:
non è un framework multi-agent general-purpose. Le scelte attuali
privilegiano semplicità, verificabilità e apprendimento rispetto a
completezza, scalabilità o riuso generalizzato.

## Stato del progetto

**Milestone raggiunta:** orchestrazione delle fasi principali
implementata e verificata con test unitari.

-   WorkflowEngine e WorkflowRunner implementati.
-   CodexClient integrato con Codex SDK per pianificazione read-only e
    implementazione.
-   ReviewerClient integrato tramite OpenAI Responses API con risposta
    strutturata.
-   TestExecutor, GitDiffCollector e SessionLogger implementati.
-   **Suite complessiva: 69 test superati** al checkpoint documentato.

Il superamento dei test unitari non equivale ancora alla validazione
end-to-end del workflow con Codex e Reviewer reali. I limiti noti, i
compromessi accettati e le condizioni per riconsiderarli sono registrati
in [Decisioni e limiti dell'MVP](docs/mvp-decisions.md).

## Architettura in breve

  -----------------------------------------------------------------------
  Componente                          Responsabilità
  ----------------------------------- -----------------------------------
  `WorkflowEngine`                    Valida le transizioni e applica le
                                      decisioni del Reviewer.

  `WorkflowRunner`                    Coordina le fasi fino a uno stato
                                      terminale o all'intervento umano.

  `CodexClient`                       Invoca Codex per pianificazione e
                                      implementazione.

  `ReviewerClient`                    Valuta piano e codice in modo
                                      indipendente.

  `TestExecutor`                      Esegue il comando di test
                                      configurato.

  `GitDiffCollector`                  Raccoglie le modifiche da
                                      sottoporre a revisione.

  `SessionLogger`                     Registra gli eventi in log JSONL
                                      locali.
  -----------------------------------------------------------------------

Il motore decide quali transizioni sono ammesse; il Runner coordina le
operazioni e rispetta lo stato risultante. Approfondimenti:
[Architettura](docs/architecture.md) e [Workflow](docs/workflow.md).

## Requisiti

-   Python 3.14 o superiore.
-   Git disponibile nel `PATH`.
-   Credenziali e configurazione necessarie per Codex e Reviewer per le
    integrazioni reali.

## Installazione

Da PowerShell, nella directory del repository:

``` powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Configurare `.env` a partire da `.env.example`:

``` dotenv
OPENAI_API_KEY=
ADO_REVIEWER_MODEL=
```

Il file `.env` contiene credenziali e non deve essere versionato o
condiviso.

## CLI disponibile

``` powershell
ado --version
ado check
```

`ado check` verifica l'ambiente e le versioni dei componenti rilevanti.
Al checkpoint documentato, questi sono i comandi CLI verificati; non si
assume che l'intero workflow sia già avviabile da CLI.

## Test

``` powershell
pytest
```

Ultimo risultato registrato: **69 passed**. I test unitari usano
collaboratori fake per isolare il comportamento del workflow; le
verifiche di integrazione con servizi reali costituiscono una milestone
distinta.

## Struttura del repository

``` text
ado/
├── src/ado/
│   ├── infrastructure/
│   └── workflow/
├── tests/
├── docs/
├── logs/
├── .env.example
├── .gitignore
├── README.md
└── pyproject.toml
```

## Documentazione

-   [Architettura](docs/architecture.md)
-   [Workflow](docs/workflow.md)
-   [Decisioni, compromessi e limiti noti
    dell'MVP](docs/mvp-decisions.md)
-   [Roadmap e stato](docs/roadmap.md)

## Principi progettuali

-   **Local-first:** orchestrazione e log sono locali.
-   **Semplicità:** introdurre componenti solo quando servono al caso
    d'uso.
-   **Separazione delle responsabilità:** orchestrazione, agenti, test e
    raccolta delle modifiche restano distinti.
-   **Dependency injection:** i collaboratori reali possono essere
    sostituiti da fake nei test.
-   **Human in the Loop:** le decisioni non risolvibili automaticamente
    vengono restituite all'utente.
-   **Verificabilità:** ogni fase deve produrre risultati osservabili e
    testabili.

## Evoluzione futura

Le scelte dell'MVP non sono vincoli permanenti. Prima di estendere
l'architettura, consultare [Decisioni e limiti
dell'MVP](docs/mvp-decisions.md): il documento registra non solo ciò che
manca, ma anche perché alcune funzionalità sono state deliberatamente
rinviate e quali segnali giustificherebbero di riprenderle.
