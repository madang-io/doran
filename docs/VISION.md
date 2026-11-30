# DORAN's vision

DORAN aims to be an open-source protocol for distributed AI coordination. Nodes using different models should be able to decide where a task can run and exchange the request and result across cloud and edge devices.

## The problem

Suppose two edge devices can summarize a document. One has little memory available. The other has memory to spare, but the document's policy keeps the source on the first device. To choose where the work can run, the requester needs to know which options its policy permits and whether those nodes have the capability and resources for this task. Once it has chosen a peer, both sides should be able to exchange the request and result using the same specification, even if they call different models.

## Long-term goals

- A central node can distribute work across devices. An edge node can also initiate a request to a cloud or edge peer. Edge nodes can use the same rules to cooperate directly without a central coordinator.
- When selecting a peer, a requester can consider its advertised capabilities, current resources such as memory and battery level, and the policies governing input transfer and task execution.
- If the cloud connection drops, an edge node can continue work it can perform locally with the data and permissions it already has.
- Teams using different models, devices, and programming languages can build nodes that interoperate.

## First milestone

Start with two independently implemented nodes that already know each other's addresses. Two processes on one machine can exercise all three proposed checks. The requester reads its peer's capabilities, obtains a summary, and identifies why the peer rejected an unsupported translation task. A fixed summary is sufficient to check message interoperability. Model training and quality evaluation are outside this test. [RFC-0001](../rfcs/0001-protocol-foundation.md)

## Proposed steps after the first test

1. Connect one node using a large language model and two local nodes using small language models. With test data permitted on all three, demonstrate a centrally delegated task and a local node initiating a request for help.
2. Extend the demonstration to peer selection. Let two nodes advertise the same capability, then vary their available resources and the input's transfer policy. Check whether the requester can select a capable peer with sufficient resources when the transfer is permitted. Automatic discovery of candidate nodes is a related design question.
