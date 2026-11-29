# DORAN's vision

DORAN aims to be an open-source communication protocol that lets programs using different AI models exchange tasks between the cloud and edge devices.

## The problem

Suppose a central server asks an edge device to summarize a short passage. The server needs to know whether the device can summarize text, what input to send, and which request the result belongs to. Developers should be able to implement both sides from the same specification even when the device uses a different model or calls it through a different interface.

## Long-term goals

- A central node can discover the capabilities of multiple edge nodes and delegate tasks to them.
- Edge nodes can request work and return results directly, using the same rules without a central coordinator.
- Teams using different models, devices, and programming languages can build nodes that interoperate. Each node can apply its own policies for sending input and executing tasks.

## First milestone

Start with two nodes that already know each other's addresses. The requesting node discovers what its peer supports, requests and reads a summary, and identifies why the peer rejected an unsupported translation task. These three operations define the proposed scope of the first interoperability test. Model training and quality evaluation are outside that scope. Automatic node discovery and task allocation based on device resources are topics for later work. [RFC-0001](../rfcs/0001-protocol-foundation.md)
