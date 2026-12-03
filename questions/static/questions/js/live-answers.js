(() => {
  const live = document.querySelector("[data-answers-channel]");
  if (!live || typeof Centrifuge === "undefined") return;

  const url = new URL(live.dataset.websocket, window.location.href);
  if (url.protocol === "http:") url.protocol = "ws:";
  if (url.protocol === "https:") url.protocol = "wss:";

  const client = new Centrifuge(url.href, {
    async getToken() {
      const response = await fetch(live.dataset.tokenUrl);
      if (!response.ok) throw new Error("Не удалось подключить обновления.");
      return (await response.json()).token;
    },
  });
  const subscription = client.newSubscription(live.dataset.answersChannel);
  const notice = document.querySelector("#new-answer-notice");
  let update;

  async function refreshAnswers() {
    update?.abort();
    update = new AbortController();
    try {
      const response = await fetch(live.dataset.answersUrl, {signal: update.signal, cache: "no-store"});
      if (!response.ok) throw new Error();
      const html = await response.text();
      const fragment = new DOMParser().parseFromString(html, "text/html").querySelector("#answer-list");
      if (!fragment) throw new Error();
      document.querySelector("#answer-list").replaceWith(fragment);
      document.dispatchEvent(new Event("answers:updated"));
      notice.hidden = true;
    } catch (error) {
      if (error.name !== "AbortError") notice.hidden = false;
    }
  }

  subscription.on("publication", ({data}) => {
    if (live.dataset.page !== "1") {
      notice.hidden = false;
    } else if (!document.getElementById("answer-" + data.answer_id)) {
      refreshAnswers();
    }
  });
  subscription.on("subscribed", () => {
    if (live.dataset.page === "1") refreshAnswers();
  });

  subscription.subscribe();
  client.connect();
})();
