# Paste this to your agent

Copy everything under the line.

---

You are putting an approved design into this repo. The design is in `design/L40-design-handoff`.

First, read these fully before you change anything:

1. `design/L40-design-handoff/AGENTS.md`
2. `design/L40-design-handoff/docs/06-build-plan.md`
3. Every other file in `design/L40-design-handoff/docs/`

Then do **step 0 of the build plan only**:

- Run `git status`. If there are uncommitted changes, stop and ask me what to do with them.
- Run the existing tests, type check and build. Write down what passes and what already fails.
- Compare the docs with the real code: routes, components, CSS variable names, endpoints and tests.
- Tell me, in plain words: what matches, what does not, which tests will need to change and why, and the questions you need me to answer.

Do not write any code yet. Wait for me to say "next".

After that, do one step at a time. At the end of each step, tell me what changed, show me how to look at it, give the test results, and wait.

Rules that never bend:

- This is a change to the look and layout. Do not touch the backend, the API, the GNSS code or the server control proxy.
- Never invent data. If the API does not send a value, show `N/A` or the right state. The numbers in the design files are examples, so do not copy them into the app.
- The safety strip and the not live labels are always visible, at every size, word for word.
- Keep every existing URL working.
- Do not add packages, connect payments, push, deploy or commit without asking me.
- Never open, print or copy `.env` files, passwords, tokens or keys.

If the design and the code disagree, stop and ask. Do not guess.
