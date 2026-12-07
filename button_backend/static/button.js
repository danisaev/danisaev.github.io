"use strict";

const game = document.querySelector("#game");
const message = document.querySelector("#message");
const trigger = document.querySelector("#trigger");
const label = document.querySelector("#trigger-label");
const progress = document.querySelector("#progress");
const progressValue = document.querySelector("#progress-value");
const challenge = document.querySelector("#challenge");
const error = document.querySelector("#error");
const restart = document.querySelector("#restart");

let state;
let busy = false;

function render(next) {
  state = next;
  message.textContent = state.message;
  label.textContent = state.button.label;
  if (state.button.label === "•") trigger.setAttribute("aria-label", "Нажать");
  else trigger.removeAttribute("aria-label");
  trigger.dataset.color = state.button.color;
  trigger.dataset.position = state.button.position;
  trigger.dataset.size = state.button.size;
  if (state.effect) game.dataset.effect = state.effect;
  else delete game.dataset.effect;

  progress.max = state.total_steps;
  progress.value = state.step;
  progressValue.textContent = `${String(state.step).padStart(3, "0")} / ${state.total_steps}`;
  if (state.challenge) {
    const { red_presses, target, status } = state.challenge;
    challenge.textContent = status === "reset"
      ? "Счётчик красных нажатий сброшен"
      : `Красные нажатия · ${red_presses} / ${target}`;
  }
  challenge.hidden = !state.challenge;
  restart.hidden = !state.complete;
}

async function update(url, options) {
  if (busy) return;

  busy = true;
  trigger.setAttribute("aria-disabled", "true");
  restart.setAttribute("aria-disabled", "true");
  error.hidden = true;

  let focusTarget;
  try {
    const response = await fetch(url, options);
    if (!response.ok) {
      const problem = await response.json().catch(() => null);
      if (problem?.error === "invalid_progress_token") {
        error.textContent = "Номер нажатия устарел. Начни заново.";
        restart.hidden = false;
        focusTarget = restart;
      } else {
        error.textContent = "Кнопка потеряла связь. Попробуй ещё раз.";
      }
      error.hidden = false;
      return;
    }

    const next = await response.json();
    if (!next.authenticated) {
      window.location.replace(game.dataset.page);
      return;
    }

    const restarting = !restart.hidden && next.step === 0;
    render(next);
    if (restarting) focusTarget = trigger;
    if (next.complete) focusTarget = restart;
  } catch {
    error.textContent = "Кнопка потеряла связь. Попробуй ещё раз.";
    error.hidden = false;
  } finally {
    busy = false;
    trigger.disabled = state?.button.enabled === false;
    trigger.removeAttribute("aria-disabled");
    restart.removeAttribute("aria-disabled");
    focusTarget?.focus({ preventScroll: true });
  }
}

trigger.addEventListener("click", () => {
  if (!state) {
    update(game.dataset.start);
    return;
  }
  if (state.complete) return;
  update(game.dataset.press, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ progress_token: state.progress_token }),
  });
});

restart.addEventListener("click", () => update(game.dataset.start));
update(game.dataset.start);
