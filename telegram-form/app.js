const form = document.getElementById("message-form");
const textarea = document.getElementById("message");
const fileInput = document.getElementById("files");
const preview = document.getElementById("preview");
const counter = document.getElementById("counter");
const status = document.getElementById("status");
const button = document.getElementById("submit");

const MAX_FILES = 5;
const MAX_SIZE = 10 * 1024 * 1024;
const allowed = new Set([
  "image/jpeg", "image/png", "image/webp",
  "video/mp4", "video/quicktime", "video/webm"
]);

let selectedFiles = [];

textarea.addEventListener("input", () => {
  counter.textContent = `${textarea.value.length} / 4000`;
});

fileInput.addEventListener("change", () => {
  const incoming = Array.from(fileInput.files || []);
  const combined = [...selectedFiles, ...incoming];

  if (combined.length > MAX_FILES) {
    showError(`Можна додати не більше ${MAX_FILES} файлів.`);
    fileInput.value = "";
    return;
  }

  for (const file of incoming) {
    if (!allowed.has(file.type)) {
      showError(`Формат файлу «${file.name}» не підтримується.`);
      fileInput.value = "";
      return;
    }
    if (file.size > MAX_SIZE) {
      showError(`Файл «${file.name}» більший за 10 МБ.`);
      fileInput.value = "";
      return;
    }
  }

  selectedFiles = combined;
  status.textContent = "";
  status.className = "status";
  renderPreview();
  fileInput.value = "";
});

function renderPreview() {
  preview.innerHTML = "";
  selectedFiles.forEach((file, index) => {
    const item = document.createElement("div");
    item.className = "preview-item";

    let media;
    if (file.type.startsWith("image/")) {
      media = document.createElement("img");
      media.alt = file.name;
      media.src = URL.createObjectURL(file);
    } else if (file.type.startsWith("video/")) {
      media = document.createElement("video");
      media.src = URL.createObjectURL(file);
      media.muted = true;
      media.playsInline = true;
    } else {
      media = document.createElement("div");
      media.className = "file-label";
      media.textContent = file.name;
    }
    item.appendChild(media);

    const remove = document.createElement("button");
    remove.type = "button";
    remove.setAttribute("aria-label", `Видалити ${file.name}`);
    remove.textContent = "×";
    remove.addEventListener("click", () => {
      selectedFiles.splice(index, 1);
      renderPreview();
    });
    item.appendChild(remove);
    preview.appendChild(item);
  });
}

function showError(message) {
  status.textContent = message;
  status.className = "status error";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = textarea.value.trim();
  if (!message && selectedFiles.length === 0) {
    showError("Додайте текст або фото/відео.");
    return;
  }

  button.disabled = true;
  status.className = "status";
  status.textContent = "Надсилаємо…";

  const body = new FormData();
  body.append("message", message);
  body.append("website", document.getElementById("website").value);
  selectedFiles.forEach(file => body.append("files", file, file.name));

  try {
    const response = await fetch("/api/submit", { method: "POST", body });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Не вдалося надіслати повідомлення.");

    status.textContent = "Повідомлення опубліковано.";
    textarea.value = "";
    counter.textContent = "0 / 4000";
    selectedFiles = [];
    renderPreview();
  } catch (error) {
    showError(error.message || "Помилка з'єднання. Спробуйте ще раз.");
  } finally {
    button.disabled = false;
  }
});
