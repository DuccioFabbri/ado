
import inspect

from openai_codex.client import CodexClient as InternalCodexClient
from openai_codex.generated.v2_all import TurnInterruptResponse
from openai_codex import Codex

with Codex() as codex:
    internal_client = codex._client

    print("\n=== _request_raw ===")
    print(inspect.signature(internal_client._request_raw))
    print(inspect.getsource(internal_client._request_raw))

    print("\n=== Client initialization ===")
    print(inspect.getsource(type(internal_client).__init__))

    print("\n=== Client synchronization attributes ===")
    print([
        name for name in vars(internal_client)
        if any(word in name.lower() for word in (
            "lock", "mutex", "connection", "transport",
            "process", "socket", "subscription"
        ))
    ])

print("\n=== ===============================")

print("\n=== TurnInterruptResponse ===")
print(inspect.signature(TurnInterruptResponse))
print(getattr(TurnInterruptResponse, "model_fields", None))

print("\n=== TurnInterruptResponse implementation ===")
print(inspect.getsource(TurnInterruptResponse))

print("\n=== Internal CodexClient.request ===")
print(inspect.signature(InternalCodexClient.request))
print(inspect.getsource(InternalCodexClient.request))


from openai_codex import Codex, TurnHandle


with Codex() as codex:
    internal_client = codex._client

    print("\n=== Internal client type ===")
    print(type(internal_client))

    print("\n=== Methods containing interrupt ===")
    methods = [
        name for name in dir(internal_client)
        if "interrupt" in name.lower()
    ]
    print(methods)

    for name in methods:
        method = getattr(internal_client, name)

        print(f"\n=== {name} signature ===")
        print(inspect.signature(method))

        print(f"\n=== {name} implementation ===")
        print(inspect.getsource(method))


print("\n=== TurnHandle.run implementation ===")
print(inspect.getsource(TurnHandle.run))

print("\n=== TurnHandle.interrupt implementation ===")
print(inspect.getsource(TurnHandle.interrupt))

print("\n=== TurnHandle constructor ===")
print(inspect.signature(TurnHandle))

print("\n=== Internal client class ===")
print(type(Codex()).__name__)

print("\n=== Codex methods containing 'interrupt' ===")
print([
    name for name in dir(Codex)
    if "interrupt" in name.lower()
])



from openai_codex import Thread, Codex, TurnHandle

from openai_codex.types import TurnStatus

print("=== SDK ===")
import openai_codex
print(openai_codex.__version__)

print("\n=== Thread.turn ===")
print(inspect.signature(Thread.turn))

print("\n=== Thread.run ===")
print(inspect.signature(Thread.run))

print("\n=== TurnHandle.stream ===")
print(inspect.signature(TurnHandle.stream))

print("\n=== TurnHandle.interrupt ===")
print(inspect.signature(TurnHandle.interrupt))

print("\n=== TurnHandle.run ===")
print(inspect.signature(TurnHandle.run))

print("\n=== TurnStatus ===")
print(list(TurnStatus))

print("\n=== Implementation: TurnHandle.stream ===")
print(inspect.getsource(TurnHandle.stream))

print("\n=== Implementation: TurnHandle.interrupt ===")
print(inspect.getsource(TurnHandle.interrupt))
