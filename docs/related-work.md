# Related work

Question: what tests or analyses the coordination layer of multi-agent LLM systems (frameworks, agent protocols,
coordination protocols) against a specification, and what is known about the bugs of that layer? Each entry gives
the bibliographic data and one sentence on what the work does; a closing paragraph per group states how Orchestra
differs.

## Bugs in agent frameworks

- "Understanding Bugs in Modern Agentic Frameworks", ASE 2026. The paper collects 409 bugs reported and fixed in
  LangChain, LangGraph, CrewAI, AutoGen and SmolAgents and classifies them by symptom, root cause and the component
  of the framework they occur in.

The study counts and classifies bugs that were found and fixed; Orchestra checks an orchestration engine against
its documented scheduling rules on enumerated workflows, and reports where the documentation is silent.

## Specifications and model checking for agent protocols and coordination

- "AgentRFC: Security Design Principles and Conformance Testing for Agent Protocols", arXiv 2603.23801, and its
  archival version, Zheng, Zhang, Zhang, Li, Hauser, "Formal Security Analysis of Agent Protocol Composition",
  arXiv 2606.28690. The authors extract the normative sentences of agent protocol specifications (MCP, A2A and
  others) into TLA+ models, check security principles with the TLC model checker, and replay counterexamples
  against the protocols' SDKs through hand-written adapters.
- Lotfi, Rahman, Karim, Bertino, "A2ABreak: Systematic Security Analysis of the A2A Protocol", ACSAC 2026,
  arXiv 2609.10871. An LLM pipeline turns the A2A specification text into a state machine and proposes attacks
  that exploit what the text leaves undefined; no implementation is run.
- Xia, Li, Ehsan, Ortiz, "TraceFix: Repairing Agent Coordination Protocols with TLA+ Counterexamples", ACM CAIS 2026,
  arXiv 2605.07935. An LLM writes the coordination protocol of an agent team, TLC checks it for lock conflicts,
  deadlocks and unread messages, and the LLM repairs it from the counterexamples.
- Khan, "Verified Detection and Prevention of Concurrency Anomalies in Multi-Agent Large Language Model Systems",
  arXiv 2606.17182. The paper defines four anomalies of agents that share memory and act concurrently as predicates
  over traces, with model-checker witnesses and checkers and prevention disciplines proved in Verus.
- Parakhin, "Token Coherence: Adapting MESI Cache Protocols to Minimize Synchronization Overhead in Multi-Agent LLM
  Systems", arXiv 2603.15183. Shared documents are treated as cache lines under a MESI-style protocol, with a TLA+
  model of its safety properties.
- Sikaroudi, "Concordat: Typed Sessions for LLM Agents", arXiv 2610.37461v2. A Python library declares an agent's
  tools as the transitions of a finite protocol, checks the protocol when the class is defined, and offers the model
  only the tools that are legal in the current state.

These works analyse models of a protocol, built from its specification text (AgentRFC, A2ABreak) or written for
the purpose (TraceFix, Khan, Token Coherence); AgentRFC also replays counterexamples against SDKs, and Concordat
enforces a protocol at run time. Orchestra takes the specification from the prose documentation of an orchestration
engine, keeps the documentation's silences as a family of readings, and compares the real engine with every reading
on all answers and completion orders within bounds.

## Fault injection and verification in multi-agent systems

- Jia, Deng, Chen, Wang, Zheng, "MAS-FIRE: Fault Injection and Reliability Evaluation for LLM-Based Multi-Agent
  Systems", arXiv 2602.19843. The authors inject fifteen kinds of faults into runs of three multi-agent systems and
  record which layer of each system reacts and whether the task still succeeds.
- Venkataramani et al., "MAS-ProVe: Do Multi-Agent Systems Benefit from Process Verification?", ICML 2026,
  arXiv 2602.03053v2. The paper adds a judge that ranks several candidate answers at each stage of six multi-agent
  systems and measures the effect on task success.

These works measure the behaviour of whole systems with models in the loop; Orchestra calls no model and isolates
the orchestration engine with stub agents.
