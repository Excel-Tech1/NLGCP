# Accessibility and screen sizes

Target: WCAG 2.2 AA. Keep everything the app already does: skip link, landmarks, `aria-current`, `aria-pressed`, Escape to close, reduced motion.

## Sizes

| Width | What happens |
|---|---|
| 1440 | The main design |
| 1280 | Same layout. The top bar may wrap to two rows |
| 1024 | Cards that sit side by side stack. Sidebar stays |
| 960 and under | Sidebar becomes the slide out menu |
| 760 and under | One column. Phone layout, pill buttons |
| 390 | See `screens/phone` |

Check that the page never scrolls sideways. Wide tables scroll inside their own card.

## Phone rules

Four phone screens are drawn. Use these rules for the rest.

- The safety strip is sticky with **every** label showing. It is about 122px tall. The not live band sticks right under it. Measure the strip in code, since it can wrap differently.
- Header: menu button, wordmark, refresh button. Buttons are 44px white circles.
- Then the page title at 28/34, the API and fault pills, and the auto refresh switch. The three times go under them.
- Tables become lists. Title and detail on the left, status on the right, 64px rows. Tapping a row opens its details in place.
- Tabs fill the width and are 44px tall.
- Page background `#F7F7F7`, cards white with a 20px radius and no line, 16px side padding.
- Anything you can tap is at least 44px tall.

## Slide out menu

- Opens **under** the safety strip, never over it.
- `role="dialog"`, `aria-modal="true"`, named "Menu". Focus moves in, stays in, and returns to the menu button on close.
- Closes with the button, a tap outside, or Escape. The page behind does not scroll or take focus.

## Keyboard order

1. Skip link
2. Sidebar: collapse button, seven nav links, sign out
3. Top bar: fault pill, auto refresh, Refresh
4. Tabs
5. Page, top to bottom, left to right

The safety strip has nothing to focus. It is a `note`, read once. Do not make it a live region.

## Parts that need care

| Part | Behaviour |
|---|---|
| Map | A picture with a text summary. The station list does the same job, so nobody has to use the map. If markers can be focused, Tab moves between them and Enter selects |
| Station rows | A real `button` in the first cell. Mark the row `aria-selected` |
| Phone station rows | `button` with `aria-expanded` |
| Recordings | A radio group. Arrow keys move, Space selects |
| Tabs | Links with `aria-current="page"`. Not `role="tab"`, because each is its own page |
| Progress | `role="progressbar"` with a name and value |
| Polling | Do not announce every refresh. Announce only a change to offline, partial or back, politely |
| Sign in error | `role="alert"`. Focus goes back to the password field |
| Slowed down or paused | Say how long to wait in words. Do not announce each second |

Focus ring: 2px `#121212`, 2px gap. White on black surfaces.
