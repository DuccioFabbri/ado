
import inspect

from openai_codex import Codex
from openai_codex.client import CodexClient
from openai_codex import TurnHandle

print("=== 1. Codex lifecycle ===")

for name in ("close", "__enter__", "__exit__"):
    method = getattr(Codex, name, None)
    print(f"\n--- Codex.{name} ---")
    if method:
        try:
            print(inspect.getsource(method))
        except (OSError, TypeError):
            print("Source not available")
    else:
        print("Not available")


print("\n=== 2. Internal client write ===")

method = getattr(CodexClient, "_write_message", None)
if method:
    print(inspect.getsource(method))
else:
    print("_write_message not found")


print("\n=== 3. Internal client close ===")

for name in ("close", "__enter__", "__exit__"):
    method = getattr(CodexClient, name, None)
    print(f"\n--- CodexClient.{name} ---")
    if method:
        try:
            print(inspect.getsource(method))
        except (OSError, TypeError):
            print("Source not available")
    else:
        print("Not available")


print("\n=== 4. MessageRouter ===")

router_class = type(CodexClient.__new__(CodexClient)._router) \
    if hasattr(CodexClient, "_router") else None

# Individua MessageRouter nel modulo del client.
import openai_codex.client as client_module

for name, obj in inspect.getmembers(client_module, inspect.isclass):
    if name == "MessageRouter":
        print(inspect.getsource(obj))


print("\n=== 5. TurnHandle lifecycle ===")

for name in ("stream", "interrupt", "run"):
    method = getattr(TurnHandle, name, None)
    print(f"\n--- TurnHandle.{name} ---")
    if method:
        print(inspect.getsource(method))
