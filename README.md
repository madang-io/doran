<p align="center">
  <img src=".github/assets/doran_github_140x140.png" width="140" alt="DORAN logo">
</p>

<h1 align="center">DORAN (도란)</h1>

<p align="center"><em>Where AIs Talk.</em></p>

<p align="center">DORAN is a proposed open protocol for exchanging task requests and results between cloud and edge AI nodes.</p>

<p align="center">
  <img src=".github/assets/madang_github_24x24.png" width="24" alt="">
  A project by Madang (마당)
</p>

The name comes from *doran-doran* (도란도란), a Korean expression for people talking quietly together.

Any node can ask a peer for help or carry out a task. A central node can coordinate several devices, and edge nodes can also work together directly.

**The project is at its first design review.** In the first scenario, one node asks another to summarize a short text and matches the result to its request. When it asks the same peer to translate the text, it should be able to tell that the peer rejected the request because it does not support translation.

The long-term goal is for a node to choose a peer based on what it can do, the resources it has available, and whether policy allows the input to be sent there. If the cloud connection drops, devices should be able to continue local work that their policies allow.

## Reading the design

| Document | Question it addresses |
| --- | --- |
| [Project vision](docs/VISION.md) | What problem does DORAN address, and what will the first test cover? |
| [Glossary](docs/GLOSSARY.md) | What do *model*, *node*, *capability*, and *task* mean here? |
| [Architecture](docs/ARCHITECTURE.md) | What happens inside a node, and what crosses the boundary as a message? |
| [Design principles](docs/DESIGN-PRINCIPLES.md) | How should we compare two design proposals? |

## Taking part in the first review

[Discuss the DORAN protocol on Discord →](https://discord.gg/rAFwq9yuxH)

1. For each example in section 3, write down the response executing node B would send and the response requesting node A expects. Walk through the capability query, successful summarization, and rejection of a translation request. [RFC-0001](rfcs/0001-protocol-foundation.md)
2. Compare the two responses. If they differ, identify the missing field, the difference in interpretation, or the rule that still needs a decision. [Draft messaging specification](spec/messaging.md)
3. Use the checklist in section 7 of the RFC to record agreements and deferred questions. Update the specification with agreed rules and record the reasoning behind technical choices. Then implement A and B and check the acceptance criteria in section 6.
