# Repo Manager

A local desktop app to manage your markdown files and run your scripts.

## Setup

**1. Install dependencies**
```bash
cd repo-manager
npm install
```

**2. Run the app**
```bash
npm start
```

That's it. On first launch, click **Open Repo Folder** and point it at your repo root.

---

## What it does

- **File tree** — browse your entire repo. `.md` files are highlighted as editable, script files are dimmed as read-only.
- **Editor** — click any file to open it. `.md` files are fully editable with a Save button. `.py`/`.js` files open as read-only — you can inspect them but not change them.
- **Run Scripts** — buttons in the bottom-left sidebar run `Clean-Structure.py` and `generate_readme.py` directly from the app. Output streams live into the terminal panel.
- **Terminal** — shows real-time stdout/stderr from any script run.

## Adding more scripts

Open `main.js` and add your script name to the `run-script` handler (no changes needed there — it accepts any filename).

Then add a button in `index.html` inside the `#scripts-panel` div:

```html
<button class="script-btn" data-script="Your-Script.py">
  <span class="dot"></span> Your-Script.py
</button>
```

## File protection

The write guard lives in `main.js`:

```js
const EDITABLE_EXTENSIONS = ['.md'];
```

Only files with extensions in this list can be written to. Any attempt to save a `.py` or `.js` file through the app throws an error — this is enforced in the main process, not just the UI.
