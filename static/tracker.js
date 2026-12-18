// Enhance the existing form only when the browser supports fetch.
const feedback = document.querySelector("#feedback");
let timer;

function notify(message, failed = false) {
  clearTimeout(timer);
  feedback.classList.toggle("failed", failed);
  feedback.textContent = message;
  timer = setTimeout(() => { feedback.textContent = ""; }, failed ? 6500 : 2500);
}

function enableAutosave(form) {
  const select = form.querySelector("select");
  const company = form.closest("tr").querySelector(".company div").firstChild.textContent;
  let saved = select.value;
  form.querySelector("button").hidden = true;

  select.addEventListener("change", async () => {
    const next = select.value;
    select.disabled = true;
    try {
      const response = await fetch(form.dataset.api, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": form.elements.csrf_token.value
        },
        body: JSON.stringify({status: next})
      });
      const result = await response.json();
      if (!response.ok) {
        select.value = saved;
        notify(result.error, true);
        return;
      }
      select.classList.replace(saved, result.status);
      saved = result.status;
      notify(company + " · " + saved + " saved");

      // A row that changed stage no longer belongs in a filtered list.
      const active = new URLSearchParams(location.search).get("status");
      if (active && active !== saved) {
        form.closest("tr").remove();
        if (!document.querySelector("tbody tr")) location.reload();
      }
    } catch {
      select.value = saved;
      notify("Could not confirm the update. Reload to check the saved status.", true);
    } finally {
      select.disabled = false;
    }
  });
}

if (window.fetch) {
  document.querySelectorAll("form[data-api]").forEach(enableAutosave);
  document.querySelector("#save-hint").textContent = "Status changes save automatically.";
}
