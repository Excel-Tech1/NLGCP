# Build plan

One step at a time. Stop after each, show the owner, wait for "next".

### Step 0. Look, do not touch
Git status, baseline tests, type check, build. Compare these docs with the code. Report differences, the tests that will change, and your questions. No code.

### Step 1. Colours, type, logo
Token values, fonts served by the app, favicon, app icon. Update the token test on purpose.
**Done when** the old layout still works in the new colours and no page loads anything from another site.

### Step 2. Shared parts
Restyle the existing primitives from `docs/03-parts-and-states.md`: panel, pills, tags, buttons, tables, label and value rows, tabs, notices, empty states.
**Done when** every state in `docs/03-parts-and-states.md` can be seen. Classifier tests pass **unchanged**.

### Step 3. Shell
Safety strip on top, sidebar, top bar, collapse, slide out menu, not live band, visible names.
**Done when** it is right on every route at 1440, 1280, 1024 and 390, and navigation tests pass.

### Step 4. Overview
The most important screen. Order: lead card, stat strip, Health and Capability side by side, stations, then the four activity cards.
Health and Capability replace the four overlapping status panels. **Health** is what live probes say. **Capability** is what is proven and allowed. Use the existing classifiers for both, and make sure no fact from the old panels is lost. List where each one went.
**Done when** it is right with the API up, partly up and down.

### Step 5. The other workspaces
One at a time, stopping after each: Infrastructure, Correction Services, Historical Replay, Experiments & Research, Architecture, Security & Governance.
Leave the replay control logic alone. Only its look and messages change.

### Step 6. Sign in
All five versions. Use the server's real wait times. Return to the page the person was on, and only accept paths inside this app. Never say whether an account exists.

### Step 7. Phone pass
The four drawn screens, then every other page using the rules in `docs/05-accessibility-and-sizes.md`.

### Step 8. Customer Portal
Only when the owner says so. Read `docs/08-customer-portal.md`.

### Step 9. Final check
Every route, every size, API up, partly up and down. Keyboard only. Search the code for "Mission Control" in visible text, for example numbers from the design files, and for the banned phrases in `docs/04-wording.md`. Give the owner a short list of what is done, what is not and what still needs an answer.

## Known risks

| Risk | What to do |
|---|---|
| The design shows a field the API does not send. Likely: replay progress and gap count, why a finding matters, what an experiment does not prove, what each service is used for | Leave it out or show `N/A`, and report it |
| Tests check exact words or Fluent values | Update only what the design changes on purpose, and list each one |
| Merging four panels loses a fact | Make the list in step 4 |
| The new sizes are larger than Fluent, so less fits on screen | Expected. The owner approved the design. Do not shrink the type |
| The top bar is crowded at 1280 | Let it wrap |
| Old links break | Test every route in `docs/01-screens-and-routes.md` |
