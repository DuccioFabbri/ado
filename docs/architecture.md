# Architettura di ADO

## 1. Obiettivo

ADO è un orchestratore locale per un workflow di sviluppo software
assistito da agenti AI. La sua responsabilità principale non è generare
codice, ma coordinare agenti e strumenti mantenendo il controllo sul
flusso di esecuzione.

Il primo caso d'uso è il completamento di Bash Trainer. L'architettura
deve restare proporzionata a questo obiettivo.

## 2. Principi

-   **Orchestratore deterministico:** fasi e condizioni di passaggio
    sono definite nel codice.
-   **Agenti come collaboratori:** Codex e Reviewer svolgono compiti
    circoscritti; non governano autonomamente il workflow.
-   **Separazione tra decisione ed esecuzione:** il motore valida stati
    e transizioni; il Runner invoca i collaboratori.
-   **Dependency injection:** le dipendenze possono essere sostituite
    con fake nei test.
-   **Human in the Loop:** il workflow si arresta quando è necessaria
    una decisione umana.
-   **Persistenza leggera:** eventi registrati in JSONL; nessun database
    nell'MVP.

## 3. Componenti

### WorkflowEngine --- `src/ado/workflow/engine.py`

Definisce le transizioni ammesse, impedisce passaggi non validi, applica
le decisioni del Reviewer e gestisce contatori separati per le revisioni
del piano e del codice. Non invoca agenti o strumenti.

### WorkflowRunner --- `src/ado/workflow/runner.py`

Coordina le fasi, invoca i collaboratori, aggiorna lo stato tramite
WorkflowEngine, gestisce gli errori e interrompe l'esecuzione in caso di
stato terminale o `HUMAN_REVIEW`.

### CodexClient --- `src/ado/infrastructure/codex_client.py`

Interagisce con Codex SDK. Genera il piano in modalità read-only ed
esegue le attività di implementazione in modalità workspace-write.
Gestisce timeout e interruzioni e restituisce i dati dell'esecuzione. La
modalità workspace-write non va considerata una garanzia di confinamento
assoluto senza verificare le eventuali writable roots configurate
nell'ambiente Codex.

### ReviewerClient --- `src/ado/infrastructure/reviewer_client.py`

Richiede revisioni indipendenti del piano e del codice tramite OpenAI
Responses API. La risposta è vincolata a uno schema strutturato. Le
decisioni previste sono `APPROVED`, `CHANGES_REQUIRED`,
`HUMAN_DECISION_REQUIRED` e `REJECTED`. Il Reviewer valuta, ma non
modifica direttamente il repository.

### TestExecutor --- `src/ado/infrastructure/test_executor.py`

Esegue il comando di test configurato e restituisce stato, return code,
output e durata.

### GitDiffCollector --- `src/ado/infrastructure/git_diff_collector.py`

Raccoglie il diff dei file tracciati rispetto a `HEAD` e il contenuto
leggibile dei file non tracciati. Esclude file binari e contenuti fuori
dalla workspace. Non modifica il repository.

### SessionLogger --- `src/ado/infrastructure/session_logger.py`

Registra eventi in file JSONL locali, con timestamp UTC e scrittura
append-only.

## 4. Modello di stato

Il modello è definito in `src/ado/workflow/models.py`.

`WorkflowState` contiene identificativo, requisiti, workspace, stato
corrente, piano, feedback del Reviewer, contatori di revisione,
riepilogo dell'implementazione, risultati dei test ed eventuale
motivazione del fallimento.

`WorkflowResult` rappresenta il risultato del workflow. Stati e
decisioni sono modellati con enum.

## 5. Flusso logico

Il flusso principale comprende pianificazione read-only, revisione del
piano, implementazione, test, raccolta del diff, revisione del codice ed
eventuali cicli di correzione. Il dettaglio delle transizioni è in
[workflow.md](workflow.md).

## 6. Errori e testabilità

Gli errori delle fasi vengono convertiti in `FAILED` con una
motivazione. Il Runner intercetta anche gli errori di orchestrazione.

Le dipendenze sono iniettate: nei test possono essere sostituite da fake
per simulare risposte del Reviewer, esiti di Codex, risultati dei test e
diff senza invocare servizi reali.

## 7. Decisioni rinviate

Fuori ambito per l'MVP, salvo necessità dimostrata:

-   database o State Store dedicato;
-   LangGraph;
-   Event Bus;
-   dashboard;
-   framework multi-agent general-purpose;
-   orchestrazione distribuita.

## 8. Confini dell'MVP

L'architettura descritta è una baseline sperimentale, non una soluzione
definitiva. È stata scelta per un singolo utente, un orchestratore
locale e un primo repository destinatario. Non garantisce ancora
persistenza e ripresa affidabile di sessioni interrotte, isolamento di
sicurezza completo, operatività non presidiata o supporto a più workflow
concorrenti.

Le decisioni e i compromessi sono registrati in
[mvp-decisions.md](mvp-decisions.md). Prima di introdurre nuovi
componenti, verificare se i limiti descritti si manifestano realmente
nel caso d'uso Bash Trainer.
