# Bayyinah interface

React interface (Vite) for the Bayyinah API: the user attaches a contract (PDF or TXT) or pastes its text, and the analysis is displayed as a conversation. The design follows the approved mockup (brand maroon on cream, Arabic right-to-left layout).

## Requirements

- Node.js LTS (includes npm)
- The backend running on `http://127.0.0.1:8000` (see `app/backend/README.md`)

On Windows, use Command Prompt; PowerShell may block the `npm` script.

## Setup and run

From `app/frontend`:

```
npm install
npm run dev
```

Open `http://localhost:5173`. During development, Vite forwards `/analyze` and `/health` to the backend (`vite.config.js`), so the browser talks to a single origin. Set `BAYYINAH_API` to use a backend at another address.

`npm run build` produces a static build in `dist/` (not committed).

## Structure

| Path | Content |
|---|---|
| `src/App.jsx` | Conversation state: user message, analysis in progress, result or error |
| `src/components/Composer.jsx` | PDF or TXT attachment (also by drag and drop) or pasted text, one input at a time (PBI-01, PBI-02); file type and 20 MB size checked before sending. A TXT file is read in the browser (UTF-8, UTF-16, or the Windows Arabic encoding cp1256) and sent as text, so the server handles it like pasted text; an empty file or text over 200,000 characters is refused with a message |
| `src/components/Result.jsx` | Result: summary tiles, top risks, clauses by category, category analysis, unfilled fields, missing important categories |
| `src/components/ClauseList.jsx` | Units with their predicted categories and confidence, filterable by category |
| `src/components/PartiesCard.jsx` | Contract parties (name, role, and which one is the service provider), title, date and city of conclusion; the quote from the contract appears on hover. Shown when the API returns `parties` |
| `src/components/ReviewList.jsx` | Clauses that need review (PBI-06): vague expressions highlighted with why and a question to ask the client, and the risks found in each clause. Shown only when the API returns `review` |
| `src/components/CategoryCard.jsx` | One card per category from the API `analysis` field: fields, lists, risks with quoted evidence, and status |
| `src/lib/api.js` | Calls to `/analyze` and `/health`; errors are shown with the Arabic message returned by the API |
| `src/lib/categories.js` | Category names and colors, risk kinds |

Categories are displayed from the API `analysis` field, so a category added to `extraction/registry.py` appears without interface changes.
