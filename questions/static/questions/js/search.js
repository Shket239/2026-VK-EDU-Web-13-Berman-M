(() => {
  const form = document.querySelector("[data-suggestions]");
  const input = form.elements.q;
  const results = document.querySelector("#search-suggestions");
  let timer;
  let request;

  function clear() {
    results.replaceChildren();
    results.hidden = true;
    input.setAttribute("aria-expanded", "false");
  }

  input.addEventListener("input", () => {
    clearTimeout(timer);
    request?.abort();
    clear();
    const query = input.value.trim();
    if (query.length < 2) return;

    timer = setTimeout(async () => {
      request = new AbortController();
      try {
        const params = new URLSearchParams({q: query});
        const response = await fetch(form.dataset.suggestions + "?" + params, {signal: request.signal});
        if (!response.ok) return;
        const {suggestions} = await response.json();
        if (input.value.trim() !== query) return;
        for (const item of suggestions) {
          const link = document.createElement("a");
          link.href = item.url;
          link.textContent = item.title;
          link.className = "list-group-item list-group-item-action";
          results.append(link);
        }
        if (!suggestions.length) {
          const message = document.createElement("p");
          message.className = "list-group-item mb-0";
          message.textContent = "Ничего не найдено.";
          results.append(message);
        }
        results.hidden = false;
        input.setAttribute("aria-expanded", "true");
      } catch (error) {
        if (error.name !== "AbortError") clear();
      }
    }, 300);
  });

  function dismiss() {
    clearTimeout(timer);
    request?.abort();
    clear();
  }

  form.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      dismiss();
      input.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (!form.contains(event.target)) dismiss();
  });
})();
