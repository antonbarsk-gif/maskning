# Lokal maskeringstjänst

MVP för lokal dokumentmaskering med FastAPI, React/Vite, PyMuPDF och lokal Ollama-modell.

Systemet är ett tekniskt beslutsstöd. Det gör inte en juridiskt bindande sekretessprövning. Kontrollera alltid maskeringen innan utlämnande.

## Funktioner i MVP

- Uppladdning av PDF, DOCX och bildfiler.
- Textutvinning från text-PDF.
- Visuell granskning sida för sida.
- Regex- och kontextbaserade förslag för personuppgifter och skyddsvärda uppgifter.
- OpenAI Privacy Filter som lokalt extra PII-lager när modellen finns installerad.
- Lokalt Ollama-anrop till `qwen3:8b` när Ollama är igång.
- Manuell godkännande/avvisning av träffar.
- Manuell maskeringsruta direkt på sidan.
- Export med riktig PyMuPDF-redaction, inte bara svart overlay.
- Efterkontroll som extraherar text ur exporten och letar efter maskerade termer.
- Audit trail utan full dokumenttext.
- Lokal kunskapsbank i `knowledge/`.
- NeMo-inspirerad post-processing som konsoliderar dubbletter/överlappande träffar.
- Text-preview med strategierna `redact`, `annotate` och `hash` för testdata/granskning.

## Installera och starta

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Öppna sedan `http://127.0.0.1:5173`.

## Ollama

Starta Ollama lokalt och säkerställ att modellen finns:

```powershell
ollama pull qwen3:8b
ollama serve
```

Om Ollama inte är igång fortsätter MVP:n med regex- och kontextregler och visar en varning.

## OpenAI Privacy Filter

OpenAI Privacy Filter installeras via `backend/requirements.txt` från OpenAI:s GitHub-repo och körs lokalt via CPU i MVP:n.

Första gången filtret används kan modellvikter behöva hämtas till `~/.opf/privacy_filter`. Det skickar inte dokumenttext till OpenAI, men själva modellhämtningen kräver internet. Efter nedladdning kan filtret köras lokalt.

Filtret är ett extra detektionslager, inte anonymisering, certifiering eller juridisk bedömning.

## Testdata

Skapa syntetisk PDF:

```powershell
python sample_docs/create_sample_pdf.py
```

Filen hamnar i `sample_docs/syntetiskt_arende.pdf`.

## Tester

```powershell
cd backend
pytest ..\tests
```

## Text-preview

Utöver säker PDF-export finns ett text-preview-endpoint för testdata och granskning:

```text
GET /api/documents/{document_id}/text-preview?strategy=redact
GET /api/documents/{document_id}/text-preview?strategy=annotate
GET /api/documents/{document_id}/text-preview?strategy=hash
```

Detta påverkar inte PDF-exporten. PDF-exporten använder fortfarande riktig redaction.

## Säkerhets- och integritetsbegränsningar

- Dokumentinnehåll skickas inte till externa API:er av appen. Ollama-anropet går mot lokal `localhost`.
- Original, arbetskopia och export separeras i `data/documents/<id>/`.
- Audit-loggen innehåller händelser och metadata, inte full dokumenttext.
- Max filstorlek är 25 MB i MVP.
- OCR för skannade PDF:er/bilder är avgränsad som varning/stub i MVP. Manuell maskering fungerar ändå på sidbilderna.
- DOCX-konverteringen är enkel textkonvertering för MVP och bevarar inte layout.
- Appen använder en enkel lokal token i headern, inte full användarhantering.
- En verksamhet måste själv komplettera OSL-regler per område och införa rutiner för mänsklig prövning.

## Källor

Se `knowledge/sources.md`.
