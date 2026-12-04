## Version 2.5.4 — Motivational notifications

- Added a bilingual in-app notification center in the sidebar with unread count, mark-all-read, and clear actions.
- Added one-time profile completion encouragement at 25%, 50%, 75%, and 100%.
- Added achievement messages for completed journey tasks and progress milestones at 20%, 40%, 60%, 80%, and 100%.
- Added notices when a profile is saved, matching analysis is ready, a scholarship is saved, a comparison contains at least two opportunities, or the student updates an application status.
- Deduplicated events to avoid repeating the same motivational message on every Streamlit rerun.
- Included notification history in the workspace JSON backup and sanitized restored notification content.
- Clarified that notifications are in-app and session-scoped; they are not browser push notifications or messages delivered while the app is closed.

## v2.5.3 – Arabic scholarship discovery
- Added Arabic scholarship titles and Arabic eligible-major labels for all 40 catalog records.
- Added bilingual category metadata and a category filter in Discover scholarships.
- Added Arabic-aware search across scholarship titles, majors, categories, descriptions and catalog metadata, while retaining English search.
- Added Arabic normalization and common Arabic/English major synonyms.
- Scholarship cards and detail pages now display Arabic names, majors and descriptions in Arabic mode.
- Added automated tests for Arabic and English catalog search and completeness of bilingual metadata.


## 2.5.2 — Guided UX and 100-point academic averages

- Reworked the six-step academic profile wizard to use autosaving session-backed fields instead of submit-only forms, preserving partially completed data when users move between pages.
- Added stable field keys, short contextual help, required/optional labels, clear examples, and a visible step-progress indicator.
- Improved page navigation with an RTL-aware in-app Back action, a real in-app history stack, and URL-based browser Back/Forward synchronization. The Back action is hidden when no prior in-app page exists.
- Renamed the academic-average field to **المعدل الدراسي** and made it a direct numeric input from 0 to 100, with decimal support and no GPA-scale selection.
- Kept matching strict: student averages are compared only to scholarship thresholds recorded on the same basis. No score conversion is performed.
- Preserved the original 20 catalog records and added 20 clearly synthetic records (`M021`–`M040`) with minimum averages recorded on a 100-point basis.
- Fixed a pre-existing syntax error in `local_assistant.py` that prevented the app's local assistant module and the test suite from importing.
- Updated matching, validation, catalog, workspace and audit regression tests. Automated suite: **88 passed**.
- Streamlit UI/browser/device tests remain pending because Streamlit is not installed in the build environment.

## 2.5.1 — Assistant QA and conversational UX

- Tightened platform-only question detection so mentioning “MASAR” does not make unrelated questions eligible for an answer.
- Added separate responses for unrelated questions and for MASAR-related features that are not implemented or documented in this prototype.
- Improved coverage for colloquial Arabic questions about missing matches, profile editing, account/session limits, application submission, and document uploads.
- Improved catalog answer formatting so JSON-backed document and major lists display as readable text.
- Added explicit safeguards against claiming that a synthetic scholarship is currently open or verified.
- Added guided starter prompts and contextual follow-up buttons to make the chat easier to explore.
- Added 17 boundary, data-grounding, session-state, and guided-prompt regression checks; full automated suite: 72 passed.
- Streamlit browser/mobile smoke test remains pending because Streamlit is not installed in the build environment.

## 2.5.0 — Local MASAR assistant

- Removed all Gemini, Groq, and Ollama runtime integrations and the associated API-key setup UI.
- Added a bilingual local knowledge assistant powered by the existing scikit-learn dependency and a reviewed MASAR FAQ knowledge base.
- Added live lookups against the current scholarship catalog, user session profile, eligibility matches, saved scholarships, comparison selection, and journey progress.
- Added context-aware scholarship follow-ups and safe fallback responses for unsupported questions.
- Removed the `google-genai` dependency; no new external package or model download is required.
- Updated deployment and project documentation to describe the no-API architecture and its prototype boundaries.

## 2.4.4
- Changed the cloud assistant priority to Gemini first; Groq is now an optional fallback.
- Updated the default Gemini model to `gemini-3.8-flash`, with override support through `GEMINI_MODEL`.
- Added an in-app **Test Gemini connection** action that verifies the configured key and model using a small live request.
- Added safe, short provider diagnostics for invalid keys, unavailable models, quotas and connection failures; API key values are redacted.
- Updated Windows and Streamlit Community Cloud setup instructions and the `secrets.toml.example` template.
- Avoided trying a local Ollama server unless its configured model is detected as available.
- Live Gemini request: not tested in this build environment because no user API key was provided.

## 2.4.3
- Reworked the assistant prompt for natural multi-turn conversation and understanding of colloquial Arabic and English follow-ups.
- Added question-relevant scholarship retrieval so the model receives pertinent catalog records and matching evidence instead of only the first records in a list.
- Expanded conversation context and adjusted generation settings for more expressive, less repetitive answers.
- Removed the silent keyword-based fallback from the chat experience; the interface now clearly explains when the model provider is not configured or temporarily unavailable.
- Kept provider credentials server-side; end users do not need an API key or local model installation.

## 2.4.2
- Made all six student-journey stations actionable and connected them to their related app pages or checklist controls.
- Added a return path from scholarship details to the selected journey station.
- Linked academic-profile completion to actual profile validation; the first station no longer relies on manual checkboxes.
- Automatically records actual discovery/filter use, eligibility-detail review, document-list access, and comparison of two or more scholarships.
- Added an explicit action to confirm which scholarship the journey is following.

# MASAR AI — Visual & AI Integration Update

- Preserved the existing bilingual scholarship discovery, eligibility, profile, compare, saved-items, journey and workspace features.
- Refreshed the visual identity with aubergine/violet and emerald/mint, glass-like surfaces, responsive cards, calmer spacing and updated typography.
- Added MASAR-branded Gemini provider integration using Google's official `google-genai` SDK.
- Gemini is optional and requires the user's own private API key. Local deterministic fallback remains available without a key or when provider access fails.
- Added direct dashboard shortcuts to the profile, discovery, journey and assistant pages.
- Added setup instructions and secret-file examples; actual secret files are ignored by Git.

## Verification

- Python syntax compilation: passed.
- Existing automated test suite: 35 passed.
- Streamlit browser/device visual testing: not performed in this build environment.
- Live Gemini request: not tested because no API key was supplied.
- Bundled scholarship catalog remains synthetic demo data, not verified live opportunities.


## Visual release — MASAR FUTURE

- Reworked the application into a futuristic dark interface with deep violet and emerald lighting.
- Added glass-like panels, depth shadows, hover lift, illuminated controls and animated hero sweep.
- Replaced the book illustration with a custom SVG AI core, orbital rings and floating particles.
- Added responsive hero behavior and reduced-motion accessibility handling.
- Preserved the existing navigation, profile, scholarship, matching, journey, comparison, saved-items and assistant logic.


## 2.3.0 — Local generative assistant

- Added optional Ollama provider for genuine local language-model responses without an API key.
- Provider priority: configured Gemini, available local Ollama, then the existing deterministic fallback.
- Added bounded conversation history and academic/catalog context to Ollama requests.
- Added setup guide for Windows and transparent in-app provider status.
- The local language model must be installed and running separately; it is not bundled in the ZIP.


## 2.4.0 — Cloud assistant
- Added Groq OpenAI-compatible cloud inference as the primary assistant provider.
- Reads `GROQ_API_KEY` from environment or Streamlit secrets; key stays server-side.
- Keeps Gemini and local Ollama as optional fallbacks.
- Updated UI provider status and added cloud deployment guide for Streamlit Community Cloud.
- Free-tier and hosting quotas apply; live cloud inference requires the owner to configure a valid secret.


## 2.4.1 — Navigation and profile-flow fix

- Fixed dashboard hero buttons and quick shortcuts so they reliably open the requested page.
- Fixed scholarship-card detail buttons to open the selected scholarship's details page.
- Added a safe queued-navigation mechanism: page changes are applied before Streamlit creates the keyed sidebar navigation widget.
- After the final academic-profile save, MASAR now opens **My matches / المنح المناسبة لي** automatically and displays a save confirmation.
- Kept both Arabic and English navigation labels supported by the same page-index routing.
- Verification: Python syntax compilation passed and 39 automated tests passed. Streamlit browser interaction testing was not available in this environment because Streamlit is not installed here.