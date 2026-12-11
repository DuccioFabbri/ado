
import inspect
import importlib.metadata
import openai_codex

from openai_codex import Codex

print("=== CODEX SDK INSPECTION ===")
print("Version:", importlib.metadata.version("openai-codex"))
print("Module:", openai_codex.__file__)

for name in (
    "Codex",
    "CodexConfig",
    "Sandbox",
    "ApprovalMode",
    "Thread",
    "TurnResult",
):
    obj = getattr(openai_codex, name, None)

    print(f"\n--- {name} ---")

    if obj is None:
        print("Not available")
        continue

    print("Signature:", inspect.signature(obj))

    if hasattr(obj, "__members__"):
        print("Available values:", list(obj.__members__.keys()))

for class_name, method_names in {
    "Codex": ["thread_start", "thread_resume"],
    "Thread": ["run", "turn"],
}.items():

    cls = getattr(openai_codex, class_name, None)

    if cls is None:
        continue

    for method_name in method_names:
        method = getattr(cls, method_name, None)

        if method:
            print(f"\n--- {class_name}.{method_name} ---")
            print("Signature:", inspect.signature(method))
            print("Documentation:", inspect.getdoc(method))
