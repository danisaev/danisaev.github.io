"use strict";

const game = document.querySelector("#game");
const message = document.querySelector("#message");
const topbar = document.querySelector(".topbar");
const stage = document.querySelector("#stage");
const trigger = document.querySelector("#trigger");
const label = document.querySelector("#trigger-label");
const choices = document.querySelector("#choices");
const error = document.querySelector("#error");
const restart = document.querySelector("#restart");
const endingPhoto = document.querySelector("#ending-photo");
const endingLink = document.querySelector("#ending-link");

let state;
let busy = false;
let stepClicks = 0;
let dismissedChoiceCount = 0;

function choiceSlot(choice) {
  const colors = { red: "красная", green: "зелёная", blue: "синяя", yellow: "жёлтая" };
  const slot = document.createElement("div");
  slot.className = "choice-slot";
  slot.dataset.position = choice.position;
  slot.dataset.row = choice.row ?? 1;

  const button = document.createElement("button");
  button.type = "button";
  button.className = "trigger choice-trigger";
  button.dataset.color = choice.color;
  if (choice.grows) button.dataset.grows = "true";
  button.setAttribute("aria-label", `${choice.label} (${colors[choice.color]})`);

  const cap = document.createElement("span");
  cap.className = "trigger-cap";
  cap.textContent = choice.label;
  button.append(cap);
  slot.append(button);

  button.addEventListener("click", () => {
    if (busy) return;
    stepClicks++;
    if (choice.dismiss) {
      button.remove();
      dismissedChoiceCount++;
      choices.style.setProperty("--dismissed-count", String(dismissedChoiceCount));
      choices.querySelector("[data-grows]")?.focus({ preventScroll: true });
      return;
    }
    if (!choice.feedback) {
      press(choice.id ?? choice.color);
      return;
    }
    if (choice.feedback_target === "message") {
      message.textContent = choice.feedback;
      return;
    }

    const feedback = document.createElement("span");
    feedback.className = "choice-feedback";
    feedback.tabIndex = -1;
    feedback.textContent = choice.feedback;
    slot.replaceChildren(feedback);
    feedback.focus({ preventScroll: true });
  });

  return slot;
}

function render(next) {
  state = next;
  stepClicks = 0;
  message.textContent = state.message;
  message.classList.toggle("message--multiline", state.message.includes("\n"));
  topbar.hidden = state.complete;
  stage.hidden = state.complete;
  endingPhoto.hidden = !state.complete;
  endingLink.hidden = !state.complete;
  restart.hidden = true;
  label.textContent = state.button.label;
  if (!state.button.label) trigger.setAttribute("aria-label", "Нажать");
  else trigger.removeAttribute("aria-label");
  trigger.dataset.color = state.button.color;
  trigger.dataset.position = state.button.position;
  trigger.dataset.size = state.button.size;

  trigger.hidden = Boolean(state.choices);
  choices.hidden = !state.choices;
  const options = state.choices ?? [];
  choices.classList.toggle(
    "choices--pair",
    options.length === 2 && options.every((choice) => choice.position !== "center"),
  );
  choices.classList.toggle("choices--two-rows", options.some((choice) => choice.row === 2));
  dismissedChoiceCount = 0;
  choices.style.removeProperty("--dismissed-count");
  choices.replaceChildren(...options.map(choiceSlot));
}

async function update(url, options) {
  if (busy) return;

  busy = true;
  const controls = [trigger, restart, ...choices.querySelectorAll("button")];
  for (const control of controls) control.setAttribute("aria-disabled", "true");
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
    const leavingChoices = state?.choices && !next.choices;
    render(next);
    if (next.complete) focusTarget = endingLink;
    else if (next.choices) focusTarget = choices.querySelector("button");
    else if (restarting || leavingChoices) focusTarget = trigger;
  } catch {
    error.textContent = "Кнопка потеряла связь. Попробуй ещё раз.";
    error.hidden = false;
  } finally {
    busy = false;
    trigger.disabled = state?.button.enabled === false;
    for (const control of controls) control.removeAttribute("aria-disabled");
    focusTarget?.focus({ preventScroll: true });
  }
}

function press(choice) {
  update(game.dataset.press, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ progress_token: state.progress_token, choice, step_clicks: stepClicks }),
  });
}

trigger.addEventListener("click", () => {
  if (busy) return;
  if (!state) {
    update(game.dataset.start);
    return;
  }
  if (!state.complete && !state.choices) {
    stepClicks++;
    press();
  }
});

restart.addEventListener("click", () => update(game.dataset.start));
update(game.dataset.start);
