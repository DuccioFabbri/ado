# Decisioni, compromessi e limiti noti dell'MVP

## 1. Scopo del documento

Questo documento conserva il contesto progettuale che altrimenti
rischierebbe di andare perso quando ADO verrà ripreso, corretto o
esteso.

ADO è un MVP intenzionale. Le scelte descritte qui non sono tutte
soluzioni ideali o definitive: alcune sono compromessi consapevoli,
accettati per ridurre complessità e arrivare rapidamente a uno strumento
utile per Bash Trainer.

Quando si riprenderà il progetto, questo documento dovrà essere letto
prima di modificare l'architettura. Un limite registrato non implica che
debba essere risolto subito: occorre prima verificare se il caso d'uso
lo rende davvero rilevante.

## 2. Contesto e priorità

-   Obiettivo primario: completare Bash Trainer.
-   Obiettivo secondario: imparare a progettare e utilizzare sistemi
    agentici, iniziando da Codex SDK e valutando in seguito Codex
    app-server.
-   ADO è un mezzo per raggiungere questi obiettivi, non un prodotto da
    generalizzare prematuramente.
-   Ambiente previsto: uso personale, locale, su una macchina
    controllata.
-   Il progetto deve evitare collegamenti con dati e sistemi aziendali.

## 3. Decisioni e compromessi accettati

### 3.1 Workflow statico e deterministico

**Decisione attuale:** il flusso è definito nel codice attraverso stati,
transizioni e condizioni. Gli agenti eseguono compiti assegnati, ma non
scelgono autonomamente l'architettura del workflow.

**Motivazione:** comportamento più semplice da comprendere, testare e
diagnosticare. È anche un modo concreto per imparare i meccanismi di
orchestrazione senza introdurre subito un framework agentico.

**Compromesso:** modificare il processo richiede modifiche al codice
dell'orchestratore; non esiste un motore di workflow configurabile o
dinamico.

**Rivalutare quando:** il numero di workflow o di varianti cresce,
oppure le modifiche alla sequenza diventano frequenti e difficili da
mantenere.

### 3.2 Codex SDK come Developer Agent

**Decisione attuale:** utilizzare Codex SDK per le attività di
pianificazione e implementazione. La pianificazione usa una modalità
read-only; l'implementazione usa workspace-write.

**Motivazione:** imparare a utilizzare l'SDK e sfruttare Codex come
agente di sviluppo.

**Compromesso:** l'integrazione dipende dalle API, dal ciclo di vita e
dalle modalità di esecuzione dell'SDK. L'uso di workspace-write non
costituisce da solo una garanzia di isolamento assoluto: le directory
scrivibili effettive dipendono anche dalla configurazione dell'ambiente
Codex.

**Rivalutare quando:** cambiano le capacità o i limiti dell'SDK, serve
un controllo più preciso delle autorizzazioni oppure si valuta il
passaggio a Codex app-server.

### 3.3 Reviewer separato tramite OpenAI API

**Decisione attuale:** il Reviewer è un client distinto che valuta piano
e codice tramite OpenAI Responses API e restituisce una risposta
strutturata.

**Motivazione:** separare il ruolo di implementazione da quello di
verifica e rendere sostituibile il Reviewer nei test.

**Compromesso:** la separazione è architetturale e di ruolo, non
equivale a indipendenza organizzativa o a una garanzia che il giudizio
sia privo di bias. Il Reviewer può commettere errori, interpretare male
il contesto o produrre valutazioni incoerenti.

**Rivalutare quando:** il rischio delle modifiche aumenta, servono
modelli o provider distinti, oppure si richiede una revisione più
robusta e tracciabile.

### 3.4 Dependency injection e fake nei test

**Decisione attuale:** i client e gli strumenti sono collaboratori
iniettati nel Runner; i test unitari usano fake per controllarne le
risposte.

**Motivazione:** testare la logica di orchestrazione in modo rapido,
ripetibile e senza consumare chiamate API.

**Compromesso:** i test con fake verificano il comportamento del codice
rispetto ai contratti simulati, ma non dimostrano che SDK, API,
credenziali, rete e configurazioni reali funzionino insieme.

**Rivalutare quando:** cambiano i contratti dei client, si aggiornano
gli SDK o si prepara un rilascio operativo. In tali casi aggiungere test
di integrazione mirati.

### 3.5 Nessun database o State Store dedicato

**Decisione attuale:** lo stato del workflow vive in memoria durante
l'esecuzione; gli eventi vengono registrati in JSONL append-only.

**Motivazione:** evitare infrastruttura e complessità non necessarie per
un orchestratore locale e inizialmente usato da una sola persona.

**Compromesso/limite:** il log registra eventi, ma non è di per sé un
meccanismo completo di serializzazione, ricostruzione e ripresa dello
stato. Un arresto del processo può lasciare un workflow incompleto senza
una procedura automatica di recovery.

**Rivalutare quando:** diventa necessario riprendere sessioni dopo un
crash, mantenere più workflow, consultare lo storico in modo strutturato
o garantire maggiore robustezza.

### 3.6 Human in the Loop minimale

**Decisione attuale:** il Runner si arresta in `HUMAN_REVIEW` e
restituisce lo stato al chiamante. Il motore definisce le transizioni
ammesse da quello stato.

**Motivazione:** non automatizzare decisioni che richiedono giudizio
umano e mantenere semplice l'MVP.

**Compromesso/limite:** non è ancora definita o verificata
un'interfaccia completa per presentare il report, raccogliere la
decisione dell'utente e riprendere in modo persistente il workflow.

**Rivalutare quando:** il workflow reale raggiunge `HUMAN_REVIEW` e
occorre gestire concretamente l'approvazione o il rifiuto e la ripresa.

### 3.7 Test Executor essenziale

**Decisione attuale:** il TestExecutor esegue un comando di test
configurato e raccoglie esito e output.

**Motivazione:** mantenere l'esecuzione dei test indipendente dal Runner
e semplice da simulare.

**Compromesso/limite:** non va presunto che esistano già gestione
avanzata di più suite, classificazione semantica dei fallimenti, retry
selettivi o isolamento di sicurezza dedicato. L'esecuzione effettiva
dipende dall'ambiente e dal comando configurato.

**Rivalutare quando:** Bash Trainer richiede più comandi, test
differenziati, limiti di risorse o isolamento ulteriore.

### 3.8 GitDiffCollector pragmatico

**Decisione attuale:** il collector raccoglie il diff dei file tracciati
rispetto a `HEAD` e i contenuti testuali dei file non tracciati non
ignorati; esclude binari e contenuti fuori dalla workspace.

**Motivazione:** fornire al Reviewer il contesto delle modifiche senza
introdurre una gestione Git più complessa.

**Compromesso/limite:** il perimetro della revisione dipende dallo stato
del repository e dalle regole Git. File ignorati, contenuti binari e
informazioni non rappresentate dal diff testuale non sono forniti come
normale contenuto al Reviewer. Non è previsto un sistema di selezione
semantica delle modifiche.

**Rivalutare quando:** il repository contiene modifiche estranee, file
grandi o binari rilevanti, submodule, rename complessi o quando occorre
garantire che la revisione copra un insieme preciso di file.

### 3.9 Logging JSONL locale

**Decisione attuale:** gli eventi sono scritti in file JSONL locali con
timestamp UTC e modalità append-only.

**Motivazione:** semplicità, leggibilità e facilità di diagnosi.

**Compromesso/limite:** non sono previsti nell'MVP un database di
consultazione, rotazione/retention avanzata, dashboard o un sistema
generale di redazione dei dati. Occorre evitare di inserire nei log
segreti o contenuti che non si desidera conservare.

**Rivalutare quando:** i log crescono, diventano difficili da consultare
o contengono informazioni che richiedono politiche esplicite di
conservazione e redazione.

### 3.10 CLI limitata

**Decisione attuale:** la CLI espone i controlli di base `ado --version`
e `ado check`.

**Motivazione:** validare prima componenti e orchestrazione, senza
anticipare un'interfaccia operativa non ancora definita.

**Compromesso/limite:** non è ancora disponibile un'interfaccia CLI
completa per creare, avviare, monitorare, approvare, riprendere e
interrompere workflow.

**Rivalutare quando:** il workflow end-to-end è stabile e serve
utilizzarlo ripetutamente senza invocare direttamente il codice Python.

### 3.11 Uso personale e singolo workflow

**Decisione attuale:** progettazione per uso personale locale e per il
caso d'uso Bash Trainer.

**Motivazione:** ridurre requisiti di autenticazione, multi-tenancy,
concorrenza, distribuzione e gestione utenti.

**Compromesso/limite:** non sono obiettivi verificati la concorrenza di
workflow, l'accesso multiutente, la gestione di permessi per utente o
l'esecuzione distribuita.

**Rivalutare quando:** ADO dovrà essere usato da altre persone, su più
repository o come servizio condiviso.

## 4. Limiti trasversali da ricordare

1.  **La validazione E2E ha un perimetro specifico.** Il run registrato
    in [e2e-validation.md](e2e-validation.md) ha completato il flusso su
    Bash Trainer con 206 passed e 1 skipped. Questo risultato non
    sostituisce la suite ADO, in larga parte basata su collaboratori fake,
    e non valida i cicli automatici di correzione.
2.  **Il workflow non è ancora un servizio resiliente.** Non presumere
    recovery automatico dopo crash o riavvio.
3.  **La sicurezza è proporzionata all'ambiente personale previsto.**
    Prima di usare repository o dati più sensibili, rivedere sandbox,
    autorizzazioni, segreti, log e perimetro dei file.
4.  **Il Reviewer non è un'autorità infallibile.** Le sue decisioni
    devono restare verificabili e, nei casi dubbi, soggette a giudizio
    umano.
5.  **La documentazione descrive il checkpoint, non sostituisce il
    codice.** Quando si riprende il progetto, verificare che nomi,
    firme, transizioni e comportamenti siano ancora allineati
    all'implementazione effettiva.

## 5. Validazione end-to-end registrata

Il 14 dicembre 2026 il workflow `bash-trainer-e2e-20261214-213618` sul
repository Bash Trainer e branch `test/ado-e2e` è terminato COMPLETED.
Codex ha completato la pianificazione; Plan Review e Code Review sono
state APPROVED. È stato aggiunto un test, con esito di suite 206 passed,
1 skipped. È stato modificato soltanto
`tests/unit/test_evaluator.py` e `git diff --check` non ha segnalato
errori. Il dettaglio è in [e2e-validation.md](e2e-validation.md).

Questo run non ha verificato cicli automatici di correzione in un E2E
reale. Restano inoltre i limiti già descritti: JSONL non consente il
recovery completo del workflow; `HUMAN_REVIEW` non dispone di
un'interfaccia completa di ripresa; workspace-write non garantisce
isolamento assoluto; la CLI non espone l'esecuzione del workflow.

## 6. Questioni da non risolvere anticipatamente

Non introdurre solo per completezza teorica:

-   LangGraph o un altro framework di orchestrazione;
-   Event Bus;
-   database o State Store;
-   dashboard;
-   multi-agent planning;
-   esecuzione distribuita;
-   sistema generalizzato di autorizzazioni;
-   framework di plugin o agenti intercambiabili oltre le interfacce già
    necessarie.

Ogni proposta deve essere collegata a un problema osservato o a un
requisito concreto di Bash Trainer.

## 7. Checklist per riprendere il progetto in futuro

Prima di intervenire:

-   [ ] Leggere README, architettura, workflow, roadmap e questo
    registro.
-   [ ] Verificare lo stato effettivo del repository e la versione del
    codice.
-   [ ] Eseguire la suite di test e registrare il risultato aggiornato.
-   [ ] Verificare se i limiti elencati si sono manifestati nel
    frattempo.
-   [ ] Distinguere i problemi reali dalle possibili estensioni.
-   [ ] Modificare una sola area alla volta e aggiornare test e
    documentazione.
-   [ ] Conservare le decisioni che si scelgono di mantenere e motivare
    quelle che si cambiano.

## 8. Regola di manutenzione del documento

Quando una scelta viene modificata:

1.  aggiornare la sezione corrispondente;
2.  indicare se il compromesso è stato rimosso, ridotto o sostituito;
3.  annotare la motivazione e l'eventuale impatto sulle altre
    componenti;
4.  aggiornare architettura, workflow e roadmap se necessario.

Questo registro deve aiutare a riprendere il lavoro a distanza di tempo
senza dover ricostruire da zero le motivazioni delle decisioni.
