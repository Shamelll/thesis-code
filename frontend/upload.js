import * as helpers from "./helpers.js";

const API_URL = "http://127.0.0.1:8000";

const form = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const newUploadButton = document.getElementById("newUploadButton");

// Backend result key -> card title. Order of the cards follows the backend.
const RESULT_LABELS = {
  stavning_Lärandemål: "Stavning - Lärandemål",
  stavning_Innehåll: "Stavning - Innehåll",
  stavning_Examination: "Stavning - Examination",
  formalia_Lärandemål: "Formalia - Lärandemål",
  verb_Lärandemål: "Verbgranskning - Lärandemål",
  formalia_Examination: "Formalia - Examination",
  formalia_Behörighetskrav: "Formalia - Behörighetskrav",
  formalia_Litteraturlista: "Formalia - Litteraturlista",
};

function isAllowedFile(file) {
  return Boolean(file && file.name && file.name.toLowerCase().endsWith(".pdf"));
}

// Reads the JSON body even when the server returns an error page instead of JSON
async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return {};
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  // Step 1: a file must be chosen
  if (fileInput.files.length === 0) {
    helpers.setErrorLabel("Välj en fil först.");
    return;
  }

  // Step 2: it must be a PDF
  const file = fileInput.files[0];
  if (!isAllowedFile(file)) {
    helpers.setErrorLabel("Endast PDF-filer stöds.");
    return;
  }

  helpers.setErrorLabel("");
  helpers.hideMain();
  helpers.showLoader();
  helpers.setLoaderStatus("Laddar upp dokument…");

  try {
    // Upload the PDF and get the extracted text back
    const formData = new FormData();
    formData.append("course", file, file.name);

    const uploadRes = await fetch(`${API_URL}/upload`, { method: "POST", body: formData });
    const uploadJson = await readJson(uploadRes);
    if (!uploadRes.ok) {
      throw new Error(uploadJson.detail || `Uppladdningsfel (${uploadRes.status})`);
    }

    helpers.showUploadedPDF(uploadJson.pdf_base64);

    // Run every check. This can take several minutes
    helpers.setLoaderStatus("Analyserar kursplan… Det kan ta några minuter.");

    const analyzeRes = await fetch(`${API_URL}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: uploadJson.raw_text }),
    });
    const analyzeJson = await readJson(analyzeRes);
    if (!analyzeRes.ok) {
      throw new Error(analyzeJson.detail || `Analysfel (${analyzeRes.status})`);
    }

    // Show one card per check
    helpers.clearFeedback();
    for (const [key, value] of Object.entries(analyzeJson.results)) {
      const label = RESULT_LABELS[key] || key;
      const hasErrors = Boolean(value) && !value.includes("Inga fel hittades");
      helpers.createFeedbackBlock(label, value, hasErrors);
    }

    helpers.hideLoader();
    helpers.showCanvas();
  } catch (err) {
    // fetch throws a TypeError when the backend can't be reached at all
    const message = err instanceof TypeError
      ? "Kunde inte nå servern. Körs backenden?"
      : err.message;

    helpers.clearPdf();
    helpers.setErrorLabel("Fel: " + message);
    helpers.hideLoader();
    helpers.showMain();
  }
});

// Back to the upload screen for a new course syllabus
newUploadButton.addEventListener("click", () => {
  helpers.hideCanvas();
  helpers.clearFeedback();
  helpers.clearPdf();
  form.reset();
  helpers.setErrorLabel("");
  helpers.showMain();
});
