# Frontend

Plain HTML, CSS and JavaScript in [app/static](../app/static), served by FastAPI. No framework, no build step,
no external requests (icons are inlined), so the UI works offline.

| File | Content |
|------|---------|
| `index.html` | Layout: app bar, side column ("Now showing", connection), tabs and panels, transfer sheet, toasts |
| `app.css` | Design tokens (CSS variables), dark theme with a `prefers-color-scheme: light` variant, components |
| `app.js` | Icons, API helpers, reusable controls, status polling, rendering |

## State and polling

`poll()` fetches `GET /api/status` every 2.5 s, and every 300 ms while a job runs. `renderStatus()` updates the
chips, connection facts, "Now showing" preview and the transfer sheet from that single object. Several browser
tabs therefore show the same progress, whoever started the job.

Actions go through `act(button, path, body, okMessage)`: the button shows a spinner, errors become toasts, and the
status is polled right after.

## Transfer sheet

Shown while `status.job.media` is set:

- steps `connecting → preparing → transferring`, an indeterminate bar until the transfer starts;
- the percentage combines packets (`done/total`) with the time estimate, so the bar keeps moving between two
  packet reports but never passes the next packet (`jobProgress()`);
- remaining time from the measured rate once more than 8 % is done, from the estimate before;
- the library tile shows a progress ring, the document title shows the percentage;
- after the job ends the sheet shows 100 % for 1.4 s, then hides.

## Gallery

Loaded when the tab is opened for the first time. The browser gets the list and the pictures from our server
(`/api/gallery`), never from the gallery itself. Search and filters run in the browser, 60 tiles at a time. Clicking
a picture imports and shows it, the small button only imports it. The tab is hidden if `GALLERY_URL` is empty.

## Controls

| Helper | Used for |
|--------|----------|
| `radioGroup(container, onChange)` | Segmented controls, chips, option cards (`aria-checked` buttons) |
| `swatchPicker(container, initial)` | Color palette plus a custom color input |
| `optionCards(...)` | Clock styles and effects, with a small CSS "art" preview each |
| `chipSelect(...)` | Text animations and color modes |

Option names come from `GET /api/options` and are prettified (`RGBSwipeOutline` → "RGB swipe outline").

## Caching

UI files are sent with `Cache-Control: no-cache` (revalidated by ETag), so a new image is picked up on reload.

## Conventions

- All text in English.
- New colors and sizes go into the CSS variables in `:root`.
- Keep the `[hidden] { display: none !important; }` rule: component styles set `display` and would otherwise
  override the attribute.
- Escape anything user-provided with `escapeHtml()` before putting it into `innerHTML`.
