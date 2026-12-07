import { chapters } from "./scenes.js";

const scenes = chapters.flatMap((chapter, chapterIndex) =>
  chapter.steps.map((scene) => ({ ...scene, chapterIndex })),
);

const title = document.querySelector("#scene-title");
const sceneText = document.querySelector("#scene-text");
const reply = document.querySelector("#scene-reply");
const choiceList = document.querySelector("#choices");
const chapterName = document.querySelector("#chapter-name");
const chapterList = document.querySelector("#chapters");
const progress = document.querySelector("#story-progress");
const progressLabel = document.querySelector("#progress-label");

let index = 0;
let name = "Сотрудник";
const chapterItems = chapters.map(({ title }) => {
  const item = document.createElement("li");
  item.textContent = title;
  chapterList.append(item);
  return item;
});
progress.max = scenes.length;

function personalized(text) {
  return text.replaceAll("{{name}}", name);
}

function showReply(message = "") {
  reply.hidden = !message;
  reply.textContent = personalized(message);
}

function button(label, onClick) {
  const control = document.createElement("button");
  control.type = "button";
  control.textContent = personalized(label);
  control.addEventListener("click", onClick);
  return control;
}

function renderChoices(choices) {
  choiceList.replaceChildren(...choices.map((choice) =>
    button(choice.label, () => {
      if (choice.choices) {
        showReply(choice.reply);
        renderChoices(choice.choices);
        choiceList.firstElementChild.focus();
        return;
      }

      if (choice.name) name = choice.name;
      index++;

      if (index === scenes.length) {
        showEnding(choice.reply);
      } else {
        showScene(choice.reply);
      }
    }),
  ));
}

function showScene(message, moveFocus = true) {
  const scene = scenes[index];
  title.textContent = scene.title;
  sceneText.textContent = personalized(scene.text);
  chapterName.textContent = chapters[scene.chapterIndex].title;
  progressLabel.textContent = `Шаг ${index + 1} из ${scenes.length}`;
  progress.value = index + 1;

  chapterItems.forEach((item, chapterIndex) => {
    const current = chapterIndex === scene.chapterIndex;
    item.classList.toggle("is-done", chapterIndex < scene.chapterIndex);
    if (current) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });

  showReply(message);
  renderChoices(scene.choices);
  if (moveFocus) title.focus();
}

function showEnding(message) {
  chapterName.textContent = "Заявка закрыта";
  progressLabel.textContent = `${scenes.length} из ${scenes.length} пройдено`;
  chapterItems.at(-1).classList.add("is-done");
  chapterItems.at(-1).removeAttribute("aria-current");
  title.textContent = "Смена завершена";
  sceneText.textContent = `Выходной талон выдан. Подпись — «${name}».`;
  showReply(message);

  const back = document.createElement("a");
  back.href = "../#projects";
  back.textContent = "Вернуться на сайт";

  choiceList.replaceChildren(button("Начать заново", () => {
    index = 0;
    name = "Сотрудник";
    showScene();
  }), back);
  title.focus();
}

showScene(undefined, false);
