/**
 * app.js — AI Document Summarizer frontend
 *
 * Handles:
 *  - Drag-and-drop and click-to-browse file selection
 *  - Client-side file type validation
 *  - POST /summarize via Fetch API (multipart/form-data)
 *  - Loading spinner and state management
 *  - Result display with copy-to-clipboard and download-as-TXT
 *  - Accessible error display
 *  - Keyboard navigation for the drop zone
 */

(function () {
  "use strict";

  // ── DOM References ─────────────────────────────────────────────────────
  const dropZone      = document.getElementById("drop-zone");
  const fileInput     = document.getElementById("file-input");
  const fileInfoEl    = document.getElementById("file-info");
  const fileNameEl    = document.getElementById("file-name");
  const clearFileBtn  = document.getElementById("clear-file");
  const summarizeBtn  = document.getElementById("summarize-btn");
  const loadingEl     = document.getElementById("loading");
  const errorBanner   = document.getElementById("error-banner");
  const errorMessage  = document.getElementById("error-message");
  const resultSection = document.getElementById("result-section");
  const summaryTextEl = document.getElementById("summary-text");
  const fileBadgeEl   = document.getElementById("file-badge");
  const downloadBtn   = document.getElementById("download-btn");
  const copyBtn       = document.getElementById("copy-btn");
  const copyLabel     = document.getElementById("copy-label");
  const metaFilename  = document.getElementById("meta-filename");
  const metaChars     = document.getElementById("meta-chars");

  // ── State ──────────────────────────────────────────────────────────────
  let selectedFile = null;

  // ── Helpers ────────────────────────────────────────────────────────────
  const show = (el) => el.classList.remove("hidden");
  const hide = (el) => el.classList.add("hidden");

  function setLoading(active) {
    if (active) {
      show(loadingEl);
      loadingEl.setAttribute("aria-busy", "true");
      hide(errorBanner);
      hide(resultSection);
      summarizeBtn.disabled = true;
      summarizeBtn.setAttribute("aria-disabled", "true");
    } else {
      hide(loadingEl);
      loadingEl.setAttribute("aria-busy", "false");
      summarizeBtn.disabled = !selectedFile;
      summarizeBtn.setAttribute("aria-disabled", String(!selectedFile));
    }
  }

  function showError(msg) {
    errorMessage.textContent = msg;
    show(errorBanner);
    errorBanner.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function hideError() {
    hide(errorBanner);
    errorMessage.textContent = "";
  }

  // ── File Selection ─────────────────────────────────────────────────────
  function setFile(file) {
    if (!file) return;

    const name = file.name.toLowerCase();
    if (!name.endsWith(".pdf") && !name.endsWith(".txt")) {
      showError(
        `"${file.name}" is not supported. Please upload a PDF (.pdf) or text (.txt) file.`
      );
      return;
    }

    selectedFile = file;
    fileNameEl.textContent = file.name;
    show(fileInfoEl);
    summarizeBtn.disabled = false;
    summarizeBtn.setAttribute("aria-disabled", "false");
    hideError();
    hide(resultSection);
  }

  function clearFile() {
    selectedFile = null;
    fileInput.value = "";
    fileNameEl.textContent = "";
    hide(fileInfoEl);
    summarizeBtn.disabled = true;
    summarizeBtn.setAttribute("aria-disabled", "true");
  }

  // ── Drag & Drop ────────────────────────────────────────────────────────
  ["dragenter", "dragover", "dragleave", "drop"].forEach((evt) => {
    dropZone.addEventListener(evt, (e) => { e.preventDefault(); e.stopPropagation(); });
    document.body.addEventListener(evt, (e) => { e.preventDefault(); });
  });

  ["dragenter", "dragover"].forEach((evt) => {
    dropZone.addEventListener(evt, () => dropZone.classList.add("drag-over"));
  });

  ["dragleave", "drop"].forEach((evt) => {
    dropZone.addEventListener(evt, () => dropZone.classList.remove("drag-over"));
  });

  dropZone.addEventListener("drop", (e) => {
    const files = e.dataTransfer?.files;
    if (files && files.length > 0) setFile(files[0]);
  });

  // ── Click & Keyboard ───────────────────────────────────────────────────
  dropZone.addEventListener("click", () => fileInput.click());

  dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files?.[0]) setFile(fileInput.files[0]);
  });

  clearFileBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    clearFile();
    hideError();
  });

  // ── Summarize ──────────────────────────────────────────────────────────
  summarizeBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    hideError();
    hide(resultSection);
    setLoading(true);

    const form = new FormData();
    form.append("file", selectedFile);

    try {
      const response = await fetch("/summarize", { method: "POST", body: form });
      const data = await response.json();

      if (!response.ok) {
        const detail = typeof data.detail === "string"
          ? data.detail
          : JSON.stringify(data.detail);
        showError(detail);
        return;
      }

      // Populate result panel
      summaryTextEl.textContent = data.summary;
      fileBadgeEl.textContent   = data.filename;
      metaFilename.textContent  = data.filename;
      metaChars.textContent     = data.char_count.toLocaleString();
      copyLabel.textContent     = "Copy";

      show(resultSection);
      resultSection.scrollIntoView({ behavior: "smooth", block: "start" });

    } catch (err) {
      showError(
        "Network error — could not reach the server. " +
        "Please check your connection and try again."
      );
      console.error("[summarizer] fetch error:", err);
    } finally {
      setLoading(false);
    }
  });

  // ── Copy to Clipboard ──────────────────────────────────────────────────
  copyBtn.addEventListener("click", async () => {
    const text = summaryTextEl.textContent;
    if (!text) return;

    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Fallback for non-HTTPS / older browsers
      const ta = Object.assign(document.createElement("textarea"), {
        value: text,
        style: "position:fixed;opacity:0",
      });
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }

    copyLabel.textContent = "Copied!";
    setTimeout(() => { copyLabel.textContent = "Copy"; }, 2000);
  });

  // ── Download as TXT ────────────────────────────────────────────────────
  downloadBtn.addEventListener("click", () => {
    const text = summaryTextEl.textContent;
    if (!text) return;

    const baseName = (selectedFile?.name ?? "document").replace(/\.[^.]+$/, "");
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url  = URL.createObjectURL(blob);

    const a = Object.assign(document.createElement("a"), {
      href: url,
      download: `${baseName}_summary.txt`,
      style: "display:none",
    });
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  });

})();
