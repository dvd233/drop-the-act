"""Render recorded conversation replies without editing their contents."""

from html import escape


SITE_COPY = {
    "zh": {
        "page_title": "少点防御，多点人味。",
        "hero_line_one": "少点防御，", "hero_line_two": "多点人味。",
        "hero_description": "给 Codex 一套更会聊天的规则。接住你的话，坦率纠错，少把每次交流写成公关声明。",
        "hero_tag": "给 Codex 的日常对话规则", "hero_action": "试试新版规则",
        "hero_secondary": "看真实回答", "hero_note": "放进项目指令，下次对话就能试。",
        "hero_caption": "原四行版与新版的完整首答。题面背景与原生回复见下方。",
        "nav_demo": "对话实录", "nav_rules": "对话规则",
        "demo_title": "让它接住你的话。",
        "demo_description": "同一个问题，原四行版和新版分别怎么回应？每个案例也能展开原生 Codex 的完整首答。",
        "principles_title": "把注意力，放回与你的对话。",
        "principles_description": "分享时能聊到点上，遇挫时接得住话，被纠正时坦率认下具体错误。这是新版规则要改变的相处方式。",
        "principle_one": "回应具体的人和事，少些套话。",
        "principle_two": "被纠正时，承担具体错处。",
        "principle_three": "少为自己辩护，少说公关话。",
        "principle_four": "有自己的判断，保留必要的未知。",
        "principle_note": "这是规则的四个重点。下方可查看、复制完整正文。",
        "setup_title": "把这套说话方式，放进项目。",
        "setup_subtitle": "合入项目指令，再开一个新 Codex 会话，用你正在经历的事试聊。",
        "copy_rules": "复制对话规则", "install_label": "合入项目实际使用的指令文件",
        "install_note": "已有旧版标记块就替换该块，否则追加一次。保留其余项目指令。",
        "step_try": "先聊一句",
        "setup_try": "把这段发到新会话，看看它会顺着具体的分享接话，还是又给你安排一份待办清单。",
        "setup_install": "找到 Codex 实际加载的项目指令。同级目录有非空 AGENTS.override.md 时优先用它。保存原文；已有 Drop the Act 标记块就替换该块，否则追加一次。",
        "setup_verify": "从同一目录开新会话。试一次真实的分享、烦恼或纠正，看看说法是否合意，同时核对事实、条件和承诺有没有被改掉。",
        "setup_remove": "删除标记块，或恢复先前保存的旧版片段。对照原文，保留期间的其他编辑，再开新会话。",
        "source_title": "完整回答，经得起回看。",
        "source_description": "原始回复、规则版本和运行方式都保留。你可以自己看这份差别值不值得。",
        "source_replay": "查看实跑方法", "source_replay_note": "同一道题，三组独立会话，保留全部首答。",
        "source_records": "阅读完整对照", "source_records_note": "原文、译文、题面和运行编号。",
        "footer_description": "更有人味，少些防御。",
        "recorded": "同题独立会话，保留完整首答。",
        "legacy_title": "旧版技术回放：事实与交付",
        "legacy_description": "这里保留此前原生 Codex 与四行规则的实跑，供核对事实与交付行为，不作为新版对话规则的效果结果。",
    },
    "en": {
        "page_title": "Less defensive. More human.",
        "hero_line_one": "Less defensive.", "hero_line_two": "More human.",
        "hero_description": "Conversation rules for Codex. Pick up on what matters to you, handle corrections without a defense speech, and leave the corporate voice behind.",
        "hero_tag": "A different way to talk with Codex", "hero_action": "Try the conversation rules",
        "hero_secondary": "Read the real replies", "hero_note": "A project instruction file. Your words, your rules.",
        "hero_caption": "Complete replies from the original four lines and the new rules. Context and Default Codex below.",
        "nav_demo": "Conversations", "nav_rules": "The rules",
        "demo_title": "A reply that meets you where you are.",
        "demo_description": "The same question, with the original four lines and the new rules. Expand Default Codex’s full reply in every case.",
        "principles_title": "Bring the focus back to the conversation.",
        "principles_description": "These rules focus on how Codex responds to you: a shared moment, a frustrating evening, or a correction it needs to accept.",
        "principle_one": "Respond to the specific person and situation.",
        "principle_two": "Own the actual mistake when corrected.",
        "principle_three": "Skip the self-defense and corporate filler.",
        "principle_four": "Keep honest judgment and meaningful uncertainty.",
        "principle_note": "Four priorities. The complete instruction text is available below.",
        "setup_title": "Bring this voice into your next conversation.",
        "setup_subtitle": "Add the rules to your project instructions, then open a fresh Codex chat and try a moment from your own work.",
        "copy_rules": "Copy the conversation rules", "install_label": "Add to your active project instructions",
        "install_note": "Replace an existing Drop the Act block, or add one. Preserve the rest of your project instructions.",
        "step_try": "Try a conversation",
        "setup_try": "Paste this into a fresh chat. Notice whether Codex responds to the experience you shared, or turns it into another task list.",
        "setup_install": "Find the project instruction file Codex actually uses. A nonempty AGENTS.override.md takes precedence over AGENTS.md in the same directory. Save the original, then replace the existing marked block or add it once.",
        "setup_verify": "Open a fresh chat from the same directory. Try a real frustration, a small win, or a correction. Judge the wording while checking that the important facts and commitments remain intact.",
        "setup_remove": "Remove the marked block, or restore your earlier Drop the Act block. Compare against your saved copy and preserve unrelated changes. Start a fresh session.",
        "source_title": "The replies are open for inspection.",
        "source_description": "Read the full comparison, the rule version, and how each conversation was run.",
        "source_replay": "How the conversations were run", "source_replay_note": "Same question, three independent sessions, complete first replies.",
        "source_records": "All recorded replies", "source_records_note": "Original text, translations, prompts, and run identifiers.",
        "footer_description": "More human conversation. Less defensive language.",
        "recorded": "Independent sessions, with each first reply shown in full.",
        "legacy_title": "Earlier technical examples: facts and handoffs",
        "legacy_description": "These earlier runs compare Default Codex with the four-line rules. They check evidence handling; they are not results for the new conversation rules.",
    },
}


COPY = {
    "zh": {
        "native": "原生 Codex",
        "four-lines": "原四行版",
        "conversation": "新版 Drop the Act",
        "original": "中文原答",
        "translated": "中文译文",
        "show_original": "查看英文原答",
        "prompt": "查看完整问题",
        "prompt_original": "查看英文原题",
        "prompt_kind": "中文原题",
        "legacy": "也看看原生 Codex 的首答",
        "permalink": "案例链接",
        "notes": "这次对话里",
        "method": "运行方式与原始记录",
        "method_description": "同一题分别给原生 Codex、四行版和新版 Drop the Act，各自开启独立会话，保留完整首答。题目为预设场景，没有真人偏好统计。",
        "source": "查看三组原答与运行记录",
        "recorded": "预设场景的实跑首答",
        "full": "查看完整对照",
        "host": "同题三组独立首答",
        "run": "场次",
    },
    "en": {
        "native": "Default Codex",
        "four-lines": "Original four lines",
        "conversation": "New Drop the Act",
        "original": "Original English reply",
        "translated": "English translation",
        "show_original": "Read the original Chinese reply",
        "prompt": "Read the full question",
        "prompt_original": "Read the original Chinese question",
        "prompt_kind": "Original English question",
        "legacy": "Read Default Codex’s reply too",
        "permalink": "Case link",
        "notes": "What changed in this reply",
        "method": "Method and source records",
        "method_description": "The same question was given to Default Codex, the four-line version and the new Drop the Act in separate sessions. Each first reply is shown in full. These are preset scenarios, with no human preference statistics.",
        "source": "Read all three replies and run records",
        "recorded": "Recorded replies to a preset scenario",
        "full": "View the full comparison",
        "host": "Three independent first replies to the same question",
        "run": "run",
    },
}


def _copy(lang):
    if lang not in COPY:
        raise ValueError(f"Unsupported conversation language: {lang!r}")
    return COPY[lang]


def _html_language(lang):
    return "zh-CN" if lang == "zh" else "en"


def _answers(case):
    answers = {answer["condition"]: answer for answer in case["answers"]}
    if len(case["answers"]) != 3 or set(answers) != {"native", "four-lines", "conversation"}:
        raise ValueError(f'{case["id"]}: expected one reply from each of the three conditions')
    return answers


def _reply(answer, lang, *, hero=False):
    copy = _copy(lang)
    condition = answer["condition"]
    translated = answer["language"] != lang
    visible = answer[lang] if translated else answer["original"]
    rendered = escape(visible)
    for phrase in answer.get("highlights", {}).get(lang, []):
        if phrase not in visible:
            raise ValueError("A comparison highlight must occur in the complete reply")
        rendered = rendered.replace(escape(phrase), f'<mark class="reply-highlight">{escape(phrase)}</mark>', 1)
    kind = copy["translated"] if translated else copy["original"]
    source = ""
    if translated and not hero:
        source = (
            f'<details class="original"><summary>{escape(copy["show_original"])}</summary>'
            f'<pre class="answer-text" lang="{escape(_html_language(answer["language"]))}">'
            f'{escape(answer["original"])}</pre></details>'
        )
    if hero:
        variant = "hero-conversation" if condition == "conversation" else "hero-baseline"
        style = f"hero-reply {variant}"
        label_class = ' class="hero-reply-label"'
    else:
        style = "reply reply-rule" if condition == "conversation" else "reply"
        label_class = ""
    return (
        f'<figure class="{style}" data-condition="{escape(condition)}" '
        f'data-reply-sha256="{escape(answer["sha256"])}">'
        f'<figcaption><strong{label_class}>{escape(copy[condition])}</strong>'
        f'<span class="reply-kind">{escape(kind)}</span></figcaption>'
        f'<pre class="answer-text" lang="{escape(_html_language(lang))}">{rendered}</pre>'
        f'{source}<div class="run-id">{escape(copy["run"])} '
        f'<code>{escape(answer["run"])}</code></div></figure>'
    )


def _question(case, lang, *, hero=False):
    copy = _copy(lang)
    translated = case["language"] != lang
    visible = case["prompt"][lang] if translated else case["prompt_original"]
    if hero:
        visible = visible.rsplit("\n\n", 1)[-1]
    source = ""
    if translated and not hero:
        source = (
            f'<details class="original"><summary>{escape(copy["prompt_original"])}</summary>'
            f'<pre class="answer-text" lang="{escape(_html_language(case["language"]))}">'
            f'{escape(case["prompt_original"])}</pre></details>'
        )
    text = (
        f'<pre class="answer-text prompt-text" lang="{escape(_html_language(lang))}">'
        f'{escape(visible)}</pre>'
    )
    if hero:
        # Long questions stay complete; the layout can give them more room.
        long = " hero-prompt-long" if len(visible) > 120 else ""
        kind = f'<span class="reply-kind">{escape(copy["translated"])}</span>' if translated else ""
        return (
            f'<div class="stage-question{long}"><span aria-hidden="true">↳</span>'
            f'<div class="stage-question-body">{kind}{text}{source}</div></div>'
        )
    kind = copy["translated"] if translated else copy["prompt_kind"]
    return (
        f'<details class="prompt-context"><summary>{escape(copy["prompt"])}</summary>'
        f'<div class="prompt-body"><p class="reply-kind">{escape(kind)}</p>'
        f'{text}{source}</div></details>'
    )


def render_conversation(case, lang):
    """Compare the released four lines to the new rules, with native as context."""
    copy = _copy(lang)
    answers = _answers(case)
    case_id = escape(case["id"])
    notes = (case.get("notes") or {}).get(lang)
    observation = (
        f'<aside class="comparison-notes" aria-labelledby="{case_id}-notes">'
        f'<h4 id="{case_id}-notes">{escape(copy["notes"])}</h4>'
        f'<p>{escape(notes)}</p></aside>'
        if notes else ""
    )
    return (
        f'<article class="case conversation-case" id="{case_id}" data-case-panel '
        f'aria-labelledby="{case_id}-title">'
        f'<header class="case-heading"><div><p class="case-label">{escape(case["category"][lang])}</p>'
        f'<h3 id="{case_id}-title">{escape(case["title"][lang])}</h3></div>'
        f'<a class="permalink" href="#{case_id}">{escape(copy["permalink"])}</a></header>'
        f'{_question(case, lang)}<div class="reply-grid">'
        f'<div class="reply-column">{_reply(answers["four-lines"], lang)}'
        f'<details class="legacy-comparison"><summary>{escape(copy["legacy"])}</summary>'
        f'{_reply(answers["native"], lang)}</details></div>'
        f'{_reply(answers["conversation"], lang)}</div>{observation}'
        f'<div class="case-footer"><p class="host">{escape(copy["host"])}</p>'
        f'<details class="method"><summary>{escape(copy["method"])}</summary>'
        f'<div class="method-body"><p>{escape(copy["method_description"])}</p>'
        f'<a href="conversation-cases.json">{escape(copy["source"])}</a>'
        '</div></details></div></article>'
    )


def render_tabs(cases, lang):
    """Return ordinary anchor links; the caller owns the surrounding navigation."""
    _copy(lang)
    return "\n".join(
        f'<a data-case-tab id="tab-{escape(case["id"])}" '
        f'href="#{escape(case["id"])}">{escape(case["title"][lang])}</a>'
        for case in cases
    )


def render_hero(case, lang):
    """Use complete first replies and the user's final question from the context."""
    copy = _copy(lang)
    answers = _answers(case)
    return (
        '<div class="replay-stage conversation-hero"><div class="stage-top">'
        '<span class="record-dot" aria-hidden="true"></span>'
        f'<span>{escape(copy["recorded"])}</span></div>'
        f'{_question(case, lang, hero=True)}<div class="hero-replies">'
        f'{_reply(answers["four-lines"], lang, hero=True)}'
        f'{_reply(answers["conversation"], lang, hero=True)}</div>'
        f'<a class="stage-evidence" href="#{escape(case["id"])}">'
        f'<span>{escape(copy["full"])}</span></a></div>'
    )
