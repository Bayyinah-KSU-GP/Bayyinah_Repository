# Bayyinah interface

React interface (Vite) for the Bayyinah API: the user attaches a contract (PDF or TXT) or pastes its text and receives the analysis on a results page. The interface has three pages (home, analysis, about) and uses an Arabic right-to-left layout in the brand colors (maroon on cream).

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

Open `http://localhost:5173`. During development, Vite forwards `/analyze`, `/health` and `/pdf` to the backend (`vite.config.js`), so the browser talks to a single origin. Set `BAYYINAH_API` to use a backend at another address.

`npm run build` produces a static build in `dist/` (not committed).

## Structure

| Path | Content |
|---|---|
| `src/App.jsx` | Page selection and analysis state: input, analysis in progress, result or error |
| `src/components/SiteHeader.jsx`, `SiteFooter.jsx` | Site header with the links to the three pages, and the footer |
| `src/components/Home.jsx` | Home page: what Bayyinah offers and how to start an analysis |
| `src/components/About.jsx` | About page: features and limits of the system |
| `src/components/UploadCard.jsx` | PDF or TXT attachment (also by drag and drop) or pasted text, one input at a time (PBI-01, PBI-02); file type and 20 MB size checked before sending. A TXT file is read in the browser (UTF-8, UTF-16, or the Windows Arabic encoding cp1256) and sent as text, so the server handles it like pasted text; an empty file or text over 200,000 characters is refused with a message |
| `src/components/Submission.jsx` | What was sent for analysis: the file name and size, or pasted text |
| `src/components/LoadingCard.jsx`, `ErrorCard.jsx` | Analysis steps while the request runs, and the error message returned by the API |
| `src/components/Result.jsx` | Results page: summary tiles, top risks, ambiguous clauses, parties, contract review, category analysis, unfilled fields, and report export |
| `src/components/ContractViewer.jsx` | Contract clauses with their categories, findings and ambiguity, filterable by category; the explanation of the selected clause; for a PDF, the clause highlighted on its page of the original file (`/pdf/highlight`) |
| `src/components/PartiesCard.jsx` | Contract parties (name, role, and which one is the service provider), title, date and city of conclusion; the quote from the contract appears on hover. Shown when the API returns `parties` |
| `src/components/CategoryCard.jsx` | One card per category from the API `analysis` field: fields, lists, risks with quoted evidence and their explanations, and status |
| `src/components/ReviewList.jsx` | Unclear wording list: vague expressions highlighted with why and a question to ask the client. Shown only when the API returns `review` |
| `src/components/Icons.jsx` | Interface icons |
| `src/lib/api.js` | Calls to `/analyze`, `/health` and `/pdf/highlight`; errors are shown with the Arabic message returned by the API |
| `src/lib/categories.js` | Category names and colors, risk kinds |
| `src/lib/findings.js`, `riskContext.js`, `notices.js`, `placeholder.js` | Findings attached to each clause, display context of risks, notices above the results, and the check for template values (such as 00,000) that are not agreed values |
| `src/lib/exportReport.js` | Printable report built from the analysis data |
| `src/lib/route.js`, `files.js`, `format.js` | Page routing by the URL hash, reading TXT files, and number, size and date formatting |

Categories are displayed from the API `analysis` field, so a category added to `extraction/registry.py` appears without interface changes.
