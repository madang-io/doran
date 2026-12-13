<p align="center">
  <img src=".github/assets/doran_github_140x140.png" width="140" alt="DORAN logo">
</p>

<h1 align="center">DORAN (도란)</h1>

<p align="center"><em>Where AIs Talk.</em></p>

<p align="center">DORAN is a proposed open protocol that lets cloud and edge AI nodes delegate tasks and exchange results across models and providers.</p>

<p align="center">
  <img src=".github/assets/madang_github_24x24.png" width="24" alt="">
  A project by Madang (마당)
</p>

The name comes from *doran-doran* (도란도란), a Korean expression for people talking quietly together.

Any node can ask a peer for help or carry out a task. A central node can coordinate several devices, and edge nodes can also work together directly.

The first proof of concept runs over loopback TCP. The Python requester can exchange messages with the Python, Rust, or Node.js executor. The [Node.js requester](implementations/javascript/README.md#run-the-nodejs-requester) is also tested against the Python and Rust executors.

The long-term goal is for a node to choose a peer based on what it can do, the resources it has available, and whether policy allows the input to be sent there. If the cloud connection drops, devices should be able to continue local work that their policies allow.

## Try the first exchange

From the repository root, start either executor in a terminal:

```sh
# Node.js
node implementations/javascript/tcp-executor.js

# Or Rust
cargo run --manifest-path implementations/rust/Cargo.toml --bin executor
```

The executor prints its local port. In a second terminal, replace `PORT` with that number and run:

```sh
python3 implementations/python/requester.py --port PORT
```

The requester discovers the summarization capability, receives a fixed Korean summary, and gets an `unsupported_capability` rejection for translation. This example checks protocol interoperability without calling a model.

See [RFC-0001, Section 6](rfcs/0001-protocol-foundation.md#6-interoperability-acceptance-criteria) for the expected outcomes and the [Python](implementations/python/README.md), [Rust](implementations/rust/README.md), or [Node.js](implementations/javascript/README.md) guide for more examples.

## Try task delegation

The [standalone task-delegation example](examples/mock-delegation/README.md)
covers backend errors, late replies, and unsupported tasks with a mock backend.
On `develop`, it also shows how to opt into a local model. The protocol
conformance CI does not run this standalone example or a model.

## Reading the design

| Document | Question it addresses |
| --- | --- |
| [Project vision](docs/VISION.md) | What problem does DORAN address, and what will the first test cover? |
| [Glossary](docs/GLOSSARY.md) | What do *model*, *node*, *capability*, and *task* mean here? |
| [Architecture](docs/ARCHITECTURE.md) | What do the five layers cover in the local test and in the first AI prototype? |
| [Design principles](docs/DESIGN-PRINCIPLES.md) | How should we compare two design proposals? |

## Implementing the first exchange

[Discuss the DORAN protocol on Discord →](https://discord.gg/SgnCJUbUGv)

1. Use the six example messages and the three acceptance criteria to implement the requester and executor independently. [RFC-0001](rfcs/0001-protocol-foundation.md)
2. Exchange one line of UTF-8 JSON per message and match each reply by ID and expected response kind. [Messaging specification](spec/messaging.md)
3. Check that the receiver handles a line split across reads and several lines received together. [TCP binding decision](adr/0002-tcp-local-test.md)
