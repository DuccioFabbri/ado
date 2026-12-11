
from pathlib import Path

from ado.infrastructure.codex_client import CodexClient


WORKSPACE = Path(
    r"D:\Documenti\chatgpt\bash-trainer"
)


def main():

    prompt = """
    Analizza brevemente la struttura di questo progetto.

    Identifica:
    1. Le principali directory.
    2. I moduli applicativi già implementati.
    3. Le fasi di sviluppo che sembrano ancora da completare.

    Non modificare, creare o eliminare alcun file.
    Non eseguire test.
    Non eseguire comandi che producano modifiche.

    Limita la risposta a una ricognizione sintetica.
    Non formulare ancora un piano di implementazione.
    """

    client = CodexClient()

    print("Avvio attività Codex...")
    print(f"Workspace: {WORKSPACE}")

    result = client.run_read_only(
        workspace=WORKSPACE,
        prompt=prompt,
    )

    print("\n=== RISULTATO ===")
    print(f"Thread ID: {result.thread_id}")
    print(f"Status: {result.status}")
    print(f"Durata: {result.duration_ms} ms")

    print("\n=== RISPOSTA CODEX ===")
    print(result.response or "Nessuna risposta")

    print("\n=== ITEMS ===")

    for index, item in enumerate(result.items):
        print(f"\nItem {index}")
        print("Type:", type(item).__name__)
        print("Content:", repr(item))

        if hasattr(item, "model_dump"):
            print("Data:", item.model_dump())

    print("\n=== TOKEN USAGE ===")
    print(repr(result.usage))

if __name__ == "__main__":
    main()
