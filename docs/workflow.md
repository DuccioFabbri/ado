# Workflow di ADO

## 1. Scopo

Il workflow è una sequenza deterministica di fasi. `WorkflowEngine`
applica le regole di transizione; `WorkflowRunner` coordina le
operazioni e i collaboratori.

## 2. Fasi

  -----------------------------------------------------------------------
  Fase                    Stato                   Operazione
  ----------------------- ----------------------- -----------------------
  Avvio                   `INITIALIZED`           Stato iniziale.

  Pianificazione          `PLANNING`              Codex genera un piano
                                                  in modalità read-only.

  Revisione piano         `PLAN_REVIEW`           Reviewer valuta il
                                                  piano rispetto ai
                                                  requisiti.

  Implementazione         `IMPLEMENTING`          Codex realizza il piano
                                                  approvato.

  Test                    `TESTING`               TestExecutor esegue il
                                                  comando configurato.

  Revisione codice        `CODE_REVIEW`           Reviewer valuta
                                                  implementazione, test e
                                                  diff.

  Correzione              `CORRECTING`            Codex applica le
                                                  modifiche richieste.

  Intervento umano        `HUMAN_REVIEW`          Il workflow si arresta
                                                  e restituisce il
                                                  controllo all'utente.
  -----------------------------------------------------------------------

Stati terminali: `COMPLETED`, `REJECTED`, `FAILED`, `CANCELLED`.
`HUMAN_REVIEW` è uno stato di sospensione per decisione umana, non un
completamento automatico.

## 3. Transizioni ammesse

  ---------------------------------------------------------------------
  Stato corrente                     Stati successivi
  ---------------------------------- ----------------------------------
  `INITIALIZED`                      `PLANNING`

  `PLANNING`                         `PLAN_REVIEW`

  `PLAN_REVIEW`                      `PLANNING`, `IMPLEMENTING`,
                                     `HUMAN_REVIEW`, `REJECTED`

  `IMPLEMENTING`                     `TESTING`

  `TESTING`                          `CODE_REVIEW`

  `CODE_REVIEW`                      `CORRECTING`, `HUMAN_REVIEW`,
                                     `COMPLETED`, `REJECTED`

  `CORRECTING`                       `TESTING`

  `HUMAN_REVIEW`                     `PLANNING`, `IMPLEMENTING`,
                                     `CORRECTING`, `COMPLETED`,
                                     `REJECTED`
  ---------------------------------------------------------------------

Gli stati terminali non possono essere riaperti attraverso le normali
transizioni. `FAILED` e `CANCELLED` possono essere raggiunti da
qualsiasi stato non terminale.

## 4. Decisioni del Reviewer

-   `APPROVED`: da `PLAN_REVIEW` porta a `IMPLEMENTING`; da
    `CODE_REVIEW` porta a `COMPLETED`.
-   `CHANGES_REQUIRED`: da `PLAN_REVIEW` riporta a `PLANNING`; da
    `CODE_REVIEW` porta a `CORRECTING`. Se il contatore della fase ha
    già raggiunto il limite, porta a `HUMAN_REVIEW`.
-   `HUMAN_DECISION_REQUIRED`: porta a `HUMAN_REVIEW`.
-   `REJECTED`: porta a `REJECTED`.

## 5. Limite dei cicli di revisione

Il limite è di **tre cicli di correzione** per ciascuna fase, con
contatori indipendenti `plan_revision_count` e `code_revision_count`.

Il contatore viene incrementato quando una decisione `CHANGES_REQUIRED`
autorizza un ulteriore ciclo. Quando il contatore è già pari al limite,
una nuova decisione `CHANGES_REQUIRED` porta a `HUMAN_REVIEW`.

Quattro decisioni consecutive `CHANGES_REQUIRED` producono quindi questo
comportamento:

1.  prima valutazione: autorizza il primo ciclo, contatore 1;
2.  seconda valutazione: autorizza il secondo ciclo, contatore 2;
3.  terza valutazione: autorizza il terzo ciclo, contatore 3;
4.  quarta valutazione: non autorizza un altro ciclo e attiva
    `HUMAN_REVIEW`.

La quarta valutazione verifica quindi l'esito del terzo ciclo. Il limite
riguarda i cicli di correzione, non il numero totale di valutazioni.

## 6. Comportamento del Runner

`WorkflowRunner.run()` coordina le fasi fino a uno stato terminale. Se
una fase porta a `HUMAN_REVIEW`, il Runner restituisce immediatamente lo
stato. Se si verifica un errore, il workflow viene portato a `FAILED`.

Dopo ogni fase il Runner controlla lo stato risultante: in questo modo
non avvia fasi successive dopo un'escalation umana o dopo il
completamento.

## 7. Test e revisione del codice

Il risultato di `TestExecutor` viene conservato nello stato e reso
disponibile al Reviewer. La revisione del codice riceve requisiti, piano
approvato, riepilogo dell'implementazione, risultati dei test e diff.

Il Reviewer restituisce una decisione strutturata con riepilogo,
findings e modifiche richieste.

## 8. Intervento umano

Quando lo stato diventa `HUMAN_REVIEW`, `run()` si arresta e restituisce
il controllo al chiamante. Il motore prevede transizioni successive da
questo stato, ma un processo completo di interazione, approvazione e
ripresa tramite CLI/API è una funzionalità separata finché non viene
implementata e verificata.

## 9. Verifica

I test unitari del Runner verificano coordinamento, approvazioni, cicli
di revisione, escalation e gestione degli errori. La validazione E2E
registrata in [e2e-validation.md](e2e-validation.md) ha riportato 206
passed e 1 skipped nella suite del repository Bash Trainer; quel conteggio
non è il risultato della suite ADO. L'esecuzione ha avuto esito
COMPLETED, ma non ha validato cicli automatici di correzione reali.

## 10. Confini operativi dell'MVP

Il workflow è coordinato in memoria durante l'esecuzione. La presenza di
log JSONL non equivale a una persistenza completa dello stato: non si
deve presumere che un processo interrotto possa essere ricostruito e
ripreso automaticamente.

`HUMAN_REVIEW` rappresenta attualmente un punto di arresto e
restituzione del controllo al chiamante. La gestione interattiva della
decisione e la ripresa sono ancora da realizzare e verificare.

Ulteriori limiti e compromessi sono descritti in
[mvp-decisions.md](mvp-decisions.md).
