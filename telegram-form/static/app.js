const form = document.getElementById("message-form");
const textarea = document.getElementById("message");
const counter = document.getElementById("counter");
const status = document.getElementById("status");
const button = document.getElementById("submit");

textarea.addEventListener("input", () => {
  counter.textContent = `${textarea.value.length} / 4000`;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = textarea.value.trim();
  if (!message) return;

  button.disabled = true;
  status.className = "status";
  status.textContent = "Надсилаємо…";

  try {
    const response = await fetch("/api/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        website: document.getElementById("website").value
      })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Не вдалося надіслати повідомлення.");
    status.textContent = "Повідомлення опубліковано.";
    textarea.value = "";
    counter.textContent = "0 / 4000";
  } catch (error) {
    status.className = "status error";
    status.textContent = error.message || "Помилка з'єднання. Спробуйте ще раз.";
  } finally {
    button.disabled = false;
  }
});
