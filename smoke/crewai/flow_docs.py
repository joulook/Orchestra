# Smoke code, not part of the package. Run on crewai 1.15.47 (see docs/contracts/crewai-flow.md, Section 7).
# Runs the CrewAI "Flows" documentation examples (or_, and_, Router, Final Output; docs v1.15.47) with stub methods
# (no model, no state reads except where the example itself sets state) and prints the order in which methods start
# and the value kickoff() returns. Run with: python -I flow_docs.py (sockets blocked below).
import os
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")  # read by crewai_core/telemetry.py (1.15.47)
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
import socket

def _blocked(*a, **k):
    raise RuntimeError("network blocked by the smoke code")

socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked

from crewai.flow.flow import Flow, and_, listen, or_, router, start

TRACE = []


class OrExampleFlow(Flow):
    """The documentation's or_ example with stub methods."""
    @start()
    def start_method(self):
        """As in the documentation (plus a trace entry): a start method; returns its greeting."""
        TRACE.append("start_method")
        return "Hello from the start method"

    @listen(start_method)
    def second_method(self):
        """As in the documentation (plus a trace entry): listens to start_method; returns its greeting."""
        TRACE.append("second_method")
        return "Hello from the second method"

    @listen(or_(start_method, second_method))
    def logger(self, result):
        """As in the documentation (plus a trace entry): listens to or_(start_method, second_method)."""
        TRACE.append(f"logger({result})")


class AndExampleFlow(Flow):
    """The documentation's and_ example with stub methods."""
    @start()
    def start_method(self):
        """As in the documentation (plus a trace entry): a start method; returns nothing."""
        TRACE.append("start_method")

    @listen(start_method)
    def second_method(self):
        """As in the documentation (plus a trace entry): listens to start_method; returns nothing."""
        TRACE.append("second_method")

    @listen(and_(start_method, second_method))
    def logger(self):
        """As in the documentation (plus a trace entry): listens to and_(start_method, second_method)."""
        TRACE.append("logger")


def router_flow(label):
    """The documentation's router example, with the router returning `label`."""
    class RouterFlow(Flow):
        @start()
        def start_method(self):
            TRACE.append("start_method")

        @router(start_method, emit=["success", "failed"])
        def second_method(self):
            TRACE.append("second_method")
            return label

        @listen("success")
        def third_method(self):
            TRACE.append("third_method")

        @listen("failed")
        def fourth_method(self):
            TRACE.append("fourth_method")

    return RouterFlow()


class OutputExampleFlow(Flow):
    """The documentation's final-output example with stub methods."""
    @start()
    def first_method(self):
        """As in the documentation (plus a trace entry): a start method; returns its output string."""
        TRACE.append("first_method")
        return "Output from first_method"

    @listen(first_method)
    def second_method(self, first_output):
        """As in the documentation (plus a trace entry): listens to first_method; returns a string with its output."""
        TRACE.append("second_method")
        return f"Second method received: {first_output}"


def run(title, flow):
    """Kicks off a flow and prints the methods in start order and the value kickoff() returns."""
    TRACE.clear()
    try:
        out = flow.kickoff()
    except Exception as e:  # noqa: BLE001
        out = f"EXCEPTION {type(e).__name__}: {e}"
    print(f"{title}: trace={TRACE} kickoff={out!r}")


if __name__ == "__main__":
    run("or_", OrExampleFlow())
    run("and_", AndExampleFlow())
    run("router/success", router_flow("success"))
    run("router/failed", router_flow("failed"))
    run("final_output", OutputExampleFlow())
