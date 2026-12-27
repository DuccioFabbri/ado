# ADO — Agentic Development Orchestrator

ADO è un'applicazione Python locale per orchestrare workflow di sviluppo software assistiti da agenti AI.

Coordina **OpenAI Codex SDK** come agente sviluppatore e un **Reviewer AI indipendente** tramite OpenAI Responses API. L'obiettivo è automatizzare le fasi di pianificazione, implementazione, test e revisione, mantenendo il controllo sul workflow.

ADO nasce come progetto sperimentale, inizialmente sviluppato per supportare il completamento di Bash Trainer.

## Stato del progetto

ADO dispone di un motore di workflow deterministico e di un Runner Python che coordinano:

1. Pianificazione del lavoro tramite Codex (read-only).
2. Revisione del piano da parte del Reviewer.
3. Implementazione tramite Codex.
4. Esecuzione dei test.
5. Raccolta delle modifiche al repository.
6. Code Review indipendente.
7. Eventuali cicli di correzione o intervento umano.

I componenti principali sono:

- `WorkflowEngine`: transizioni e regole del workflow.
- `WorkflowRunner`: coordinamento delle fasi.
- `CodexClient`: integrazione con Codex SDK.
- `ReviewerClient`: revisione tramite OpenAI Responses API.
- `TestExecutor`: esecuzione dei test.
- `GitDiffCollector`: raccolta delle modifiche.
- `SessionLogger`: registrazione degli eventi in file JSONL.

Il workflow è utilizzabile programmaticamente tramite Python. **La CLI non espone ancora i comandi per avviare o gestire un workflow.**

### Validazione end-to-end

Una validazione reale è stata completata il 14 dicembre 2026:

- Planning e Plan Review: APPROVED.
- Implementazione: un test aggiunto al repository Bash Trainer.
- Test: 206 passed, 1 skipped.
- Code Review: APPROVED.
- Stato finale: COMPLETED.

I dettagli sono disponibili in [docs/e2e-validation.md](docs/e2e-validation.md).

Questa validazione documenta una specifica esecuzione. Non dimostra ancora la piena affidabilità dei cicli automatici di correzione o della ripresa dopo interruzioni.

## Requisiti

- Python 3.10 o superiore.
- Git disponibile nel PATH.
- Autenticazione Codex configurata.
- OpenAI API key per il Reviewer.

Lo sviluppo e i test sono stati eseguiti con Python 3.14.

## Installazione

Da PowerShell, nella directory del repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Configurazione

Creare il file `.env` partendo dal template:

```powershell
Copy-Item .env.example .env
```

Configurare le seguenti variabili:

| Variabile | Descrizione |
|---|---|
| `OPENAI_API_KEY` | Chiave API utilizzata dal Reviewer |
| `ADO_REVIEWER_MODEL` | Identificativo del modello per il Reviewer |

Non versionare né condividere il file `.env`.

### Autenticazione Codex

`CodexClient` utilizza il pacchetto `openai-codex`.

Il SDK riutilizza automaticamente una sessione Codex già autenticata. È possibile configurare l'autenticazione tramite login ChatGPT, device code o API key, secondo le modalità supportate dal SDK.

La configurazione di autenticazione di Codex è distinta dalle variabili `.env` del Reviewer.

Documentazione: [OpenAI Codex Python SDK](https://github.com/openai/codex/tree/main/sdk/python).

## CLI disponibile

```powershell
ado --version
ado check
```

- `ado --version`: visualizza la versione installata.
- `ado check`: verifica le versioni di Python e dei pacchetti principali.

`ado check` è un controllo dell'ambiente locale: non esegue chiamate API e non verifica le credenziali.

Non sono ancora disponibili comandi CLI per creare, avviare, monitorare, approvare, riprendere o interrompere workflow.

## Avviare un workflow

La CLI attuale (`ado check`) verifica l'ambiente, ma non avvia workflow.
Per eseguire un workflow è disponibile `scripts/run_workflow.py`, un launcher
generico che costruisce i componenti esistenti e invoca `WorkflowRunner`.

### Prerequisiti

- ADO installato nel proprio ambiente virtuale (`pip install -e ".[dev]"`).
- File `.env` nella directory principale di ADO, con `OPENAI_API_KEY` e
  `ADO_REVIEWER_MODEL` configurati.
- Autenticazione Codex già configurata per l'utente che esegue lo script.
- Workspace del progetto esistente e accessibile.
- Un comando di test valido per il progetto.

### Preparare i requisiti

Creare un file Markdown, per esempio `requirements/phase-1.md`, con obiettivi,
requisiti funzionali e vincoli del lavoro.
- Workspace inizializzato come repository Git, con almeno un commit.

### Esecuzione da PowerShell

Dalla directory principale del repository ADO:

```powershell
$project = "D:\Projects\my-project"
$requirements = "D:\Projects\my-project\requirements\phase-1.md"

python .\scripts\run_workflow.py `
    --workspace $project `
    --requirements $requirements `
    --test-timeout 900 `
    --test-command .venv\Scripts\python.exe -m pytest
```

`--test-command` deve essere l'ultimo parametro: tutti gli argomenti successivi
vengono passati al comando di test. Il comando viene eseguito nella directory
del workspace, senza usare una shell.

È possibile personalizzare la directory dei log e l'identificativo:

```powershell
python .\scripts\run_workflow.py `
    --workspace $project `
    --requirements $requirements `
    --log-dir ".\logs\workflows" `
    --workflow-id "phase-1-20261227" `
    --test-command .venv\Scripts\python.exe -m pytest
```

I percorsi relativi di `--workspace` e `--requirements` sono risolti rispetto
alla directory PowerShell da cui viene lanciato lo script. Il comando di test
è invece eseguito con la directory di lavoro impostata sul workspace.

### Risultato ed exit code

Lo script stampa identificativo, workspace, comando di test, stato finale,
eventuale feedback del Reviewer e percorso del log JSONL.

| Exit code | Significato |
|---:|---|
| `0` | Workflow `COMPLETED` |
| `1` | Workflow `FAILED`, `REJECTED` o errore del launcher |
| `2` | Workflow sospeso in `HUMAN_REVIEW` |

### Note operative

- Ogni esecuzione avvia un nuovo workflow; non riprende workflow precedenti.
- I log JSONL registrano eventi ma non sono uno State Store ripristinabile.
- Codex può modificare i file del workspace durante l'implementazione:
  verificare di aver selezionato il progetto corretto.
- È consigliabile utilizzare un branch o worktree Git dedicato e controllare
  le modifiche prima di integrarle.
- Lo script non crea branch, non esegue commit e non effettua push.
- `scripts/run_e2e.py` rimane il launcher storico specifico della validazione
  end-to-end di Bash Trainer.


## Test

Eseguire la suite dalla directory del repository:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

La suite ADO verifica componenti, transizioni e orchestrazione, prevalentemente tramite collaboratori fake. I test non richiedono necessariamente chiamate ai servizi AI reali.

Il risultato di 206 passed e 1 skipped citato nella validazione end-to-end si riferisce invece alla suite del repository Bash Trainer.

## Validazione end-to-end: progetto indipendente

Il 27 dicembre 2026 ADO è stato verificato su un progetto Python
indipendente da Bash Trainer (`ado-smoke-test`).

L'attività consisteva nell'aggiungere `multiply()` a un modulo
che implementava già `add()`.

Risultati:
- Planning e Plan Review: APPROVED.
- Implementation: completata.
- TestExecutor: 5 passed.
- GitDiffCollector: 2 file modificati.
- Code Review: APPROVED.
- Workflow: COMPLETED.
- Exit code: 0.

Il prompt utilizzato è stato conservato nel repository di test
in `requirements/smoke-test.md`.

Questa validazione conferma il funzionamento integrato del launcher
generico e dei componenti principali in un workflow completo.
Non verifica ancora i cicli automatici di correzione o la ripresa
di workflow interrotti.
### Configurazione

Il repository di test comprende:

- `calculator.py`: implementazione iniziale di `add()`.
- `tests/test_calculator.py`: test iniziali.
- `requirements/smoke-test.md`: requisiti forniti ad ADO.
- Git inizializzato con un commit iniziale.

Il prompt è stato conservato nel repository destinatario per poter essere riutilizzato come esempio.

### Risultati

| Fase | Risultato |
|---|---|
| Planning | Completato |
| Plan Review | APPROVED |
| Implementation | Completata |
| TestExecutor | 5 passed |
| GitDiffCollector | 2 file modificati |
| Code Review | APPROVED |
| Workflow finale | COMPLETED |

**Workflow ID:** `ado-ado-smoke-test-20261227-190455`

**Exit code:** `0`

Il Reviewer ha confermato che la modifica implementava il requisito, preservava il comportamento di `add()` e non introduceva problemi bloccanti.

### Verifica del risultato

Il diff finale comprendeva esclusivamente:

- `calculator.py`: aggiunta di `multiply()`.
- `tests/test_calculator.py`: tre nuovi test per moltiplicazione di numeri positivi, negativi e per zero.

La suite finale ha riportato `5 passed`.

Dopo la verifica, le modifiche generate da Codex sono state annullate, ripristinando il repository al commit iniziale. Il progetto è conservato come template per successive validazioni.

### Significato della validazione

Questa esecuzione dimostra il funzionamento integrato del launcher generico, Codex SDK, Reviewer, TestExecutor e GitDiffCollector in un workflow completo con approvazione al primo tentativo.

Non verifica ancora i cicli automatici di correzione, la gestione di `HUMAN_REVIEW` o la ripresa di workflow interrotti.


## Limiti conosciuti

ADO è un MVP locale e sperimentale. In particolare:

- I log JSONL registrano gli eventi ma non costituiscono uno State Store completo.
- Non è ancora disponibile una ripresa affidabile di workflow interrotti.
- `HUMAN_REVIEW` non dispone di un'interfaccia completa per riprendere il workflow.
- I cicli automatici di correzione richiedono ulteriore validazione end-to-end.
- La CLI non gestisce ancora l'esecuzione dei workflow.
- Il sandbox `workspace-write` di Codex non deve essere considerato una garanzia assoluta di isolamento del filesystem.
- L'MVP non è progettato per workflow concorrenti o orchestrazione distribuita.

## Documentazione

- [Architettura](docs/architecture.md)
- [Workflow programmatico](docs/workflow.md)
- [Roadmap e stato](docs/roadmap.md)
- [Decisioni e limiti dell'MVP](docs/mvp-decisions.md)
- [Validazione end-to-end](docs/e2e-validation.md)