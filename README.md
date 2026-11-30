# DORAN (도란)

```text
 .d8888888888b.            88888b.   .d8888b.  88888b.     d88b    88b   88
d8'          '8b 88888b.   88   Y8b  88'  '88  88   Y8b   d8''8b   888b  88
88            88      88   88    88  88    88  88   d8P  d8'  '8b  88Y8b 88
'8b  .d8888888P'      88   88    88  88    88  88888P'   88888888  88 Y8b88
  8dP'   'Y888888b.  d8P   88   d8P  88.  .88  88  '8b   88    88  88  Y888
                  'Yd8     88888P'   'Y8888P'  88   '8b  88    88  88   Y88
```

The name comes from *doran-doran* (도란도란), a Korean expression for people talking quietly together.

DORAN aims to be an open-source protocol for coordinating work across cloud and edge AI nodes. Any node can ask a peer for help or carry out a task. A central node can coordinate several devices, and edge nodes can also work together directly.

The long-term goal is for a node to choose a peer based on what it can do, the resources it has available, and whether policy allows the input to be sent there. If the cloud connection drops, devices should be able to continue local work that their policies allow.

**The project is at its first design review.** In the first scenario, one node asks another to summarize a short text and matches the result to its request. When it asks the same peer to translate the text, it should be able to tell that the peer rejected the request because it does not support translation.

## Reading the design

| Document | Question it addresses |
| --- | --- |
| [Project vision](docs/VISION.md) | What problem does DORAN address, and what will the first test cover? |
| [Glossary](docs/GLOSSARY.md) | What do *model*, *node*, *capability*, and *task* mean here? |
| [Architecture](docs/ARCHITECTURE.md) | What happens inside a node, and what crosses the boundary as a message? |
| [Design principles](docs/DESIGN-PRINCIPLES.md) | How should we compare two design proposals? |

## Taking part in the first review

1. For each example in section 3, write down the response executing node B would send and the response requesting node A expects. Walk through the capability query, successful summarization, and rejection of a translation request. [RFC-0001](rfcs/0001-protocol-foundation.md)
2. Compare the two responses. If they differ, identify the missing field, the difference in interpretation, or the rule that still needs a decision. [Draft messaging specification](spec/messaging.md)
3. Use the checklist in section 7 of the RFC to record agreements and deferred questions. Update the specification with agreed rules and record the reasoning behind technical choices. Then implement A and B and check the acceptance criteria in section 6.

## Documentation languages and file layout

English is the default language of the official documentation. When adding or revising a document, update both the English edition and its Korean counterpart. Keep the English file at the repository root or in the relevant subject directory. Mirror that path under `ko/` for the Korean record and append `_ko` before the extension. For example, `spec/messaging.md` is paired with `ko/spec/messaging_ko.md`.

The repository's Git ignore rules keep the Korean record local. Its starting page is `ko/README_ko.md`.
