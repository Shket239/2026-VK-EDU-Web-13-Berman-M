const csrf = document.querySelector("input[name=csrfmiddlewaretoken]");
const feedback = document.querySelector("#action-error");

async function submit(url, data) {
  feedback.hidden = true;
  const response = await fetch(url, {
    method: "POST",
    headers: {"X-CSRFToken": csrf.value},
    body: new URLSearchParams(data),
    mode: "same-origin",
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "Запрос завершился с ошибкой.");
  }
  return result;
}

function bindActions(root) {
  root.querySelectorAll("[data-votes]").forEach((group) => {
    const buttons = [...group.querySelectorAll("[data-vote]")];
    buttons.forEach((button) => {
      button.addEventListener("click", async () => {
        const wasDisabled = buttons.map((item) => item.disabled);
        buttons.forEach((item) => { item.disabled = true; });
        try {
          const result = await submit(group.dataset.url, {id: group.dataset.id, value: button.dataset.vote});
          group.querySelector(".likes__count").textContent = result.rating;
          buttons.forEach((item) => { item.disabled = Number(item.dataset.vote) === result.vote; });
        } catch (error) {
          buttons.forEach((item, index) => { item.disabled = wasDisabled[index]; });
          feedback.textContent = error.message;
          feedback.hidden = false;
        }
      });
    });
  });

  const correctInputs = [...root.querySelectorAll("[data-correct]:enabled")];
  correctInputs.forEach((input) => {
    input.addEventListener("change", async () => {
      correctInputs.forEach((item) => { item.disabled = true; });
      try {
        const result = await submit(input.dataset.correct, {
          question_id: input.dataset.question,
          answer_id: input.dataset.answer,
          correct: input.checked,
        });
        correctInputs.forEach((item) => {
          item.checked = item.dataset.answer === result.correct_answer;
          item.closest("article").classList.toggle("answer-card--correct", item.checked);
        });
      } catch (error) {
        input.checked = !input.checked;
        feedback.textContent = error.message;
        feedback.hidden = false;
      } finally {
        correctInputs.forEach((item) => { item.disabled = false; });
      }
    });
  });
}

bindActions(document);
document.addEventListener("answers:updated", () => bindActions(document.querySelector("#answer-list")));
