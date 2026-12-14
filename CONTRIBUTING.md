# Contributing to DORAN

DORAN is reviewing its first exchange between two nodes. You can contribute by reviewing a request and its response, even before writing an implementation. [Project overview](README.md)

## License and contributions

DORAN licenses its RFCs, protocol specifications, examples, and SDKs under the Apache License, Version 2.0 (`Apache-2.0`). [Full license text](LICENSE)

Under section 5, contributions you intentionally submit for inclusion in DORAN are licensed under Apache 2.0 unless you explicitly state otherwise. This applies to external contributions, including proposed RFC text and SDK patches. Any separate license agreement you have with the project for those contributions continues to apply.

## Review or propose a change

A question, a problem or a small example is enough to [start a discussion in an issue](https://github.com/madang-io/doran/issues/new). You can take part without writing code, owning hardware or drafting an RFC. Opening a proposal doesn't commit you to implementing or testing it.

- **Report an ambiguity.** A section reference or an example of two possible interpretations helps. For a bug, share what you expected and what happened. If you already have steps to reproduce it, include them. Use fictional inputs in shared examples.
- **Correct the documentation.** English is the default language for DORAN documentation. A small PR that fixes wording, links or examples is welcome.
- **Propose a protocol change.** Describe what you want a node to do and why. For example, what should a requester learn if a connection closes before a reply arrives?

### How a proposal moves forward

A maintainer will summarize the problem and explain which decision is open. Together we’ll agree on the evidence needed before adoption and who is available to help. If a check needs an independent implementation or a particular board, it can stay open until someone volunteers.

When we agree on a direction, a maintainer or volunteer drafts the request and expected response in the relevant RFC and links back to the original contribution. See [RFC-0001 §7.3](rfcs/0001-protocol-foundation.md#73-review-decision-log) for an example of a decision log. Agreed rules go in `spec/`, the reasoning behind technical choices goes in `adr/`, and deferred questions stay in the RFC. The maintainer summarizes the decision and any remaining work in the original issue.

## Verify the change locally

For a wording or link edit, read the changed passage and open the affected links. For a protocol change, work through the affected examples in RFC-0001 §3. Write the response the executing node would send, then use the field tables to determine how the requesting node would interpret it. [RFC examples](rfcs/0001-protocol-foundation.md) · [Messaging specification](spec/messaging.md)

For example, in the rejected translation task (`t-02`), check that the response echoes `requestId`, has type `task.response`, and has status `rejected`. The requester should still recognize `error.code` as `unsupported_capability` if the human-readable message changes.

## Branch names and pull request flow

Use `<branch-type>/<short-description>` for work branches. Choose a prefix from the table and write the description in lowercase English, separating words with hyphens.

| Prefix | Purpose | Example |
| --- | --- | --- |
| `feature/*` | New functionality | `feature/capability-discovery` |
| `fix/*` | Bug fix | `fix/request-id-matching` |
| `hotfix/*` | Urgent bug fix | `hotfix/restore-task-replies` |
| `docs/*` | Documentation, RFC proposals, and clarifications to protocol specifications | `docs/protocol-foundation` |
| `release/*` | Release preparation | `release/prepare-preview` |

For a new feature, use `feature/` in the branch name and `feat` in the feature's commit and PR titles. For example, the PR for `feature/capability-discovery` could be titled `feat(messaging): add capability discovery`.

1. **Start from DORAN's latest `develop`.** External contributors create and push their work branch in their own fork. Developers with write access can create and push a work branch in the DORAN repository.
2. **Open a PR into DORAN's `develop`.** Select your work branch under **compare** and the DORAN repository's `develop` under **base**. Merge after review. `develop` integrates changes for the next release.
3. **Release from `develop` to `main`.** Once the integrated changes are ready, maintainers open a release PR with `develop` as the source and `main` as the base. Merge after review. `main` holds the official stable version.

Direct pushes to `develop` and `main` are prohibited. Release preparation on a `release/*` branch follows the same review path into `develop` before the release PR.

## Commit and pull request titles

Write commit and pull request (PR) titles in English. Use the same format for both. [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)

```text
type(scope): summary
```

Use a lowercase type to describe the purpose of the change. Include a scope when it helps readers identify the affected area, such as `messaging` or `rfc`. For a repository-wide change, drop the parentheses and write `type: summary`. Start the summary with a verb in the imperative, such as `add`, `clarify`, or `reject`.

| Change | Example title |
| --- | --- |
| Propose a design for review in an RFC | `docs(rfc): propose the initial task exchange` |
| Clarify an existing protocol rule | `docs(messaging): clarify how responses match requests` |
| Adopt a new protocol capability in the specification | `feat(messaging): add capability discovery` |
| Fix an implementation that accepts a task it should reject | `fix(messaging): reject tasks with unsupported capabilities` |
| Document a repository-wide convention | `docs: define commit and pull request title conventions` |

Choose the type by the effect on a node. In `spec/messaging.md`, use `docs` for an example explaining an existing rule and `feat` for a newly adopted capability.

## Breaking changes

When a change breaks compatibility with existing nodes, put `!` immediately before the colon in the title. After a blank line, add a `BREAKING CHANGE:` footer to the commit message explaining what implementers must change. For example, if earlier versions allowed responses to omit the request ID, the commit could read as follows.

```text
feat(messaging)!: require a request ID in every response

BREAKING CHANGE: Responding nodes must copy the requestId from the request
into every response, including task rejections.
```

## Prepare a pull request

Keep each commit small enough to review and revert as one change. A specification rule and its example belong together. Put an unrelated glossary correction in its own commit.

Use the PR body to answer three questions for the reviewer.

- What problem does this solve? Link the relevant issue or RFC section if one exists.
- What changes for readers or nodes? If existing peers need an update, explain how to migrate.
- How did you check it? Name the example you walked through or the test you ran, and give the result. Note any part that still needs verification.

Give the PR a title that covers the whole change. A fix for task rejection and its regression test can share the title `fix(messaging): reject tasks with unsupported capabilities`. When squash merging, use the PR title as the final commit title and preserve any `BREAKING CHANGE:` footer.
