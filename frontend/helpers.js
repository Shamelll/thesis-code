const loader = $("#screen-loader");
const upload = $("#screen-upload");
const split = $("#screen-split");

let currentPdfUrl = null;

// The screens start hidden with Bootstrap's d-none. To fade in, remove d-none,
// hide with jQuery, then fade. To fade out, add d-none once the fade is done.
function fadeInScreen(el) {
    el.removeClass("d-none").hide().fadeIn("slow");
}

function fadeOutScreen(el) {
    el.fadeOut("slow", () => el.addClass("d-none"));
}

export const showLoader = () => fadeInScreen(loader);
export const hideLoader = () => fadeOutScreen(loader);
export const showMain = () => fadeInScreen(upload);
export const hideMain = () => fadeOutScreen(upload);
export const showCanvas = () => fadeInScreen(split);
export const hideCanvas = () => fadeOutScreen(split);

export function setLoaderStatus(text) {
    document.getElementById("loader-status").textContent = text;
}

export function setErrorLabel(text) {
    document.getElementById("errorText").textContent = text || "Format som stöds: PDF";
}

export function clearFeedback() {
    document.getElementById("feedback-container").innerHTML = "";
}

/**
 * Creates a feedback card in the left panel.
 * @param {string} title      Card heading, e.g. "Formalia - Lärandemål"
 * @param {string} body       The model's output
 * @param {boolean} hasErrors Red card if true, green otherwise
 */
export function createFeedbackBlock(title, body, hasErrors = false) {
    const block = document.createElement("div");
    block.className = "split-block " + (hasErrors ? "has-errors" : "no-errors");

    const h = document.createElement("h3");
    h.textContent = title;

    const p = document.createElement("p");
    p.textContent = body;

    block.appendChild(h);
    block.appendChild(p);
    document.getElementById("feedback-container").appendChild(block);
}

// Shows the uploaded PDF through a blob URL. Data URLs get slow or
// blocked in some browsers for larger files.
export function showUploadedPDF(pdfBase64) {
    clearPdf();

    const bytes = Uint8Array.from(atob(pdfBase64), (c) => c.charCodeAt(0));
    const blob = new Blob([bytes], { type: "application/pdf" });
    currentPdfUrl = URL.createObjectURL(blob);

    const pdfObject = document.createElement("object");
    pdfObject.id = "pdf-viewer";
    pdfObject.type = "application/pdf";
    pdfObject.data = currentPdfUrl;
    pdfObject.width = "100%";
    pdfObject.height = "100%";

    document.getElementById("pdf-div").appendChild(pdfObject);
}

export function clearPdf() {
    document.getElementById("pdf-div").innerHTML = "";
    if (currentPdfUrl) {
        URL.revokeObjectURL(currentPdfUrl);
        currentPdfUrl = null;
    }
}
