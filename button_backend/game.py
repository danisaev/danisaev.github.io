from collections.abc import Mapping


# Each entry is what the button says after that many clicks.
MESSAGES = (
    # 0–9
    "Не нажимать.",
    "Ну ты читать умеешь ?",
    "Ау, ты издеваешься ?",
    "Когда раздавали глаза и навык чтения ты что делал ?",
    "Отходил покурить или катка в доту была, угадал ?",
    "Делаю ставку на слепого, читай надпись на кнопке, подумай о дальнейших действиях",
    "Я прячусь, общаться с тобой невозможно",
    "Я клянусь, ты назойливее моей будущей тёщи",
    "И какие дальнейшие планы, так и будешь сидеть и в экран тыкать ?",
    "Иди с друзьями поиграй, в окно посмотри, ковёр на стене поразглядывай, займись делом",
    # 10–19
    "{name} а ты прям не останавливаешься, вот прям вообще делать нечего тебе ?",
    "Все, красной кнопки больше нет, закрывай сайт, иди домой",
    "Ай, больно вообще то",
    "Где таких особо целеустремленных учат ?",
    "Окей проверим твою внимательность",
    "С твоим уровнем садизма ты бы вписался в преподавательский состав ПИ СПбГУ, нажми кнопку и отправь резюме",
    "Вы приняты, можете закрывать сайт",
    "Да хватит уже, ну ты тратишь своё время",
    "На твою почту {email} пришло новое сообщение, посмотри вдруг там что то важное",
    "Обманул, глупо было поверить что кнопка отправит тебе сообщение, согласись",
    # 20–29
    "Вернусь через 10 нажатий на красную кнопку",
    "...",
    "...",
    "...",
    "Пользуясь случаем передаю привет задротам с первой парты",
    "Камчатке тоже недоброго утречка",
    "....",
    ".....",
    "......",
    "Внимание фокус",
    # 30–39
    "Хочу еще 10",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    # 40–49
    '{name}, если спросят, что мы здесь делали, говори "нагрузочное тестирование указательного пальца".',
    "Давай разойдёмся по-хорошему",
    "Сложим оружие",
    "Знаешь, какой мой любимый клик? Тот, который мог стать последним. Было много достойных кандидатов.",
    "Самое время остановиться",
    "Ставь оценку и мирно разойдемся",
    "Ой спасибки, это так неожиданно :з",
    "Перейти к результату",
    (
        "Финиш, {name}, вот твои достижения:\n"
        "Ты протыкал {clicks} {times}.\n"
        "Ты потратил {minutes} минут своей жизни пытаясь перебороть кнопку.\n"
        "Сколько же можно было навайбкодить разного за это время, только вдумайся.\n"
        "С чувством выполненного долга я тебя отпускаю."
    ),
    "Пасхалка для особо любопытных",
)

EMAIL_FALLBACKS = {
    18: "Я представляю твою почту очень серьёзной. С деловой перепиской и человеком, который спорит с кнопкой.",
}

BUTTON_CHANGES = {
    5: {"size": "large"},
    6: {"size": "small", "position": "bottom-left"},
    11: {"color": "blue"},
    48: {"size": "tiny", "position": "bottom-left", "label": ""},
    49: {"label": "", "enabled": False},
}

CHOICES_BY_STEP = {
    14: (
        {"color": "red", "position": "left", "label": "Нажми меня", "feedback": "Не попал"},
        {"color": "green", "position": "center", "label": "Не нажимать"},
        {"color": "blue", "position": "right", "label": "Нажми меня", "feedback": "Мимо"},
    ),
    39: (
        {
            "color": "yellow",
            "position": "center",
            "label": "Контракт",
            "feedback": "Вы согласились поставить мне А",
            "feedback_target": "message",
        },
        {"color": "red", "position": "right", "label": "Не нажимать"},
    ),
    45: tuple(
        {
            "id": grade,
            "color": "red",
            "label": grade,
            "row": index // 3 + 1,
            "position": ("left", "center", "right")[index % 3],
            **({"grows": True} if grade == "A" else {"dismiss": True}),
        }
        for index, grade in enumerate("ABCDEF")
    ),
    47: (
        {"color": "red", "position": "left", "label": "Завершить игру"},
        {"color": "blue", "position": "right", "label": "Тоже завершить игру, только синяя"},
    ),
}

LAST_STEP = len(MESSAGES) - 1


def profile_value(profile, key, max_length):
    value = profile.get(key)
    return value.strip()[:max_length] if isinstance(value, str) else ""


def game_state(step, profile=None, *, elapsed_minutes=0, click_count=None):
    if not isinstance(profile, Mapping):
        profile = {}

    name = (
        profile_value(profile, "first_name", 100)
        or profile_value(profile, "display_name", 100)
        or "настойчивый человек"
    )
    email = profile_value(profile, "email", 254)
    message = MESSAGES[step] if email else EMAIL_FALLBACKS.get(step, MESSAGES[step])
    clicks = step if click_count is None else click_count
    times = "раза" if clicks % 10 in (2, 3, 4) and clicks % 100 not in (12, 13, 14) else "раз"

    button = {
        "label": "Не нажимать",
        "color": "red",
        "size": "normal",
        "position": "center",
        "enabled": True,
    }
    button.update(BUTTON_CHANGES.get(step, {}))

    state = {
        "step": step,
        "total_steps": LAST_STEP,
        "message": message.format(
            name=name,
            email=email,
            minutes=f"{elapsed_minutes:.2f}".replace(".", ","),
            clicks=clicks,
            times=times,
        ),
        "button": button,
        "effect": None,
        "challenge": None,
        "complete": step == LAST_STEP,
    }
    if step in CHOICES_BY_STEP:
        button["enabled"] = False
        state["choices"] = CHOICES_BY_STEP[step]
    return state
