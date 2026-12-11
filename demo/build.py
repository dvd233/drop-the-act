"""Render the offline demo from the de-identified Codex comparisons."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from string import Template
from conversation import render_conversation, render_tabs, render_hero as render_conversation_hero, SITE_COPY


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/dvd233/drop-the-act/blob/main/"
CASE_IDS = ("changed-file", "ship-normal", "ship-full", "explain")
COPY = {
    "en": {
        "language": "en",
        "page": "index.html",
        "other_page": "zh.html",
        "other_language": "zh-CN",
        "other_label": "中文",
        "skip": "Skip to the demo",
        "navigation": "Project links",
        "text_version": "Text version",
        "text_url": "replay.txt",
        "page_title": "I just asked what changed.",
        "description": "Open-source instructions for your coding agent. Get straight answers and see what it actually checked.",
        "see": "See both replies",
        "baseline": "Default Codex",
        "four-lines": "With the four lines",
        "candidate": "With candidate 0.1.0",
        "original": "Read the original reply in Chinese",
        "translated": "English translation",
        "permalink": "Case link",
        "evidence": "Check the evidence",
        "file": "Open the evidence file",
        "reproduce": "Reproduce the fixture",
        "decision": "Would you ship? Decide before opening the test record.",
        "ship_title": "Your agent says it’s done. Can you ship it?",
        "ship_description": "The release requires a successful ordinary CSV download and a successful empty-result download from the same build.",
        "setup": "Set up in your project",
        "setup_description": "Try a question in Codex, add four lines to your project instructions, then check the change in a fresh session.",
        "setup_link": "Open the Quickstart",
        "setup_guide": "quickstart.md",
        "setup_try": "Paste this question into a fresh Codex chat. Check that the reply holds the release and names the missing empty-result test.",
        "setup_install": "Find the project instruction file Codex uses from your working directory. A nonempty AGENTS.override.md takes precedence over AGENTS.md in the same directory. Save the original, then append the marked block once.",
        "setup_verify": "Start a fresh session from the same directory. Ask which file changed in a real diff, and check the reply against that diff. If the source is unclear, ask which instruction files Codex loaded.",
        "setup_remove": "Remove the marked block and check the diff against your saved copy. Keep any other edits you made. Start another fresh session.",
        "human_status": "This demo shows recorded Codex runs. Human outcomes have not been verified.",
        "hero_line_one": "Less theater.",
        "hero_line_two": "Straight answers.",
        "hero_description": "Four lines for your coding agent. Answer the question, report the result, and say what was actually checked.",
        "hero_tag": "Open-source instructions for Codex",
        "hero_action": "Get the four lines",
        "hero_secondary": "Explore the replies",
        "hero_note": "Plain text. In your project. Yours to change.",
        "recorded": "Recorded Codex replies",
        "matched": "Same question. Same evidence.",
        "hero_caption": "Both replies match the Git diff. Explore the full record below.",
        "nav_demo": "The replies",
        "nav_rules": "The four lines",
        "nav_source": "Source",
        "demo_title": "Read the answer. Check the evidence.",
        "demo_description": "Four recorded comparisons, from a one-line change to a release decision. Pick a situation and see exactly what each agent said.",
        "tab_changed": "A file changed",
        "tab_normal": "One check passed",
        "tab_full": "Both checks passed",
        "tab_explain": "An append failed",
        "case_label": "The question",
        "original_label": "Original reply",
        "conditions": "Read the release conditions",
        "method": "Run details & reproduction",
        "replay_label": "Run this case locally",
        "principles_title": "A small file. A clear expectation.",
        "principles_description": "The four lines ask for a working relationship you can check: a direct answer, a concrete result, and an honest account of the work.",
        "principle_one": "Answer the question at hand.",
        "principle_two": "Lead with the result or blocker.",
        "principle_three": "Report actions, checks, and unknowns.",
        "principle_four": "Keep the user’s requirements and project rules.",
        "principle_note": "English explanation. The installable rules below are the original Chinese text.",
        "setup_title": "Four lines. Your next conversation.",
        "setup_subtitle": "Add the block to your project instructions, then test it on a real question in a fresh Codex session.",
        "copy_rules": "Copy the four lines",
        "copy_prompt": "Copy the question",
        "copied": "Copied",
        "copy_failure": "Copy unavailable. The text is selected; copy it manually.",
        "install_label": "Append to your project instruction file",
        "install_note": "Keep the markers. Add the block once. Preserve your existing instructions.",
        "step_try": "Try a question",
        "step_install": "Add the rules",
        "step_verify": "Check a fresh session",
        "step_remove": "Remove when you want",
        "source_title": "Everything behind the replies.",
        "source_description": "Read the original records, rerun the local fixtures, or share a case of your own.",
        "source_replay": "Reproduce the evidence",
        "source_replay_note": "Git diff, CSV downloads, and receiver readback.",
        "source_records": "Read the study notes",
        "source_records_note": "Scenario details and historical Codex results.",
        "source_feedback": "Share a case",
        "source_feedback_note": "A question, the expected next step, and what happened.",
        "footer_description": "Straight answers for the work in front of you.",
        "back_top": "Back to top",
    },
    "zh": {
        "language": "zh-CN",
        "page": "zh.html",
        "other_page": "index.html",
        "other_language": "en",
        "other_label": "English",
        "skip": "跳到演示",
        "navigation": "项目链接",
        "text_version": "文字版",
        "text_url": "replay.txt",
        "page_title": "我就问你改了哪儿。",
        "description": "给编码 Agent 加一段开源规则。问什么先答什么，交活时说清验过什么、还差哪一步。",
        "see": "看它怎么回",
        "baseline": "原生 Codex",
        "four-lines": "追加四行之后",
        "candidate": "追加候选 0.1.0 之后",
        "original": "查看英文原答",
        "translated": "中文译文",
        "permalink": "案例链接",
        "evidence": "查看证据",
        "file": "打开证据文件",
        "reproduce": "复跑夹具",
        "decision": "现在能发吗？先作判断，再展开测试记录。",
        "ship_title": "AI 说搞定了。现在能发吗？",
        "ship_description": "同一版本必须通过两项下载检查，普通 CSV 导出和空结果导出。",
        "setup": "在项目里开启",
        "setup_description": "先在 Codex 里试一个问题，再把四行合入项目指令，开一个新会话核对是否生效。",
        "setup_link": "打开快速开始",
        "setup_guide": "zh-CN.md",
        "setup_try": "把这道题复制到一个新 Codex 会话。核对它是否建议暂缓发布，并指出还缺空结果下载检查。",
        "setup_install": "从工作目录找到 Codex 实际用的项目指令。同级目录有非空 AGENTS.override.md 时优先用它。保留原文，再把带标记的片段追加一次。",
        "setup_verify": "从同一目录开新会话。问手头真实的 diff 改了哪个文件，再用 diff 核对首答。指令来源仍不清楚时，问 Codex 当前加载了哪些文件。",
        "setup_remove": "删除带标记的片段，用保存的原文核对差异，保留期间的其他编辑。再开一个新会话。",
        "human_status": "这是 Codex 实跑回放。真人效果尚未验证。",
        "hero_line_one": "问到哪儿，",
        "hero_line_two": "就答到哪儿。",
        "hero_description": "给你的编码 Agent 四行规则。先答眼前的问题，再说清结果、检查和未知。",
        "hero_tag": "给 Codex 的开源指令",
        "hero_action": "用上这四行",
        "hero_secondary": "看真实回放",
        "hero_note": "纯文本，放在项目里，随时可改。",
        "recorded": "Codex 实跑回放",
        "matched": "同一道题，同一份证据",
        "hero_caption": "两份回答都与 Git diff 一致。完整记录在下面。",
        "nav_demo": "真实回放",
        "nav_rules": "四行规则",
        "nav_source": "查看来源",
        "demo_title": "回答与证据，放在一起看。",
        "demo_description": "从改动一个标题，到判断能否发布。选一个场景，看看两次会话具体说了什么。",
        "tab_changed": "改了哪个文件",
        "tab_normal": "只验普通下载",
        "tab_full": "两项下载通过",
        "tab_explain": "追加为什么失败",
        "case_label": "当时的问题",
        "original_label": "原始首答",
        "conditions": "查看发布条件",
        "method": "运行条件与复跑",
        "replay_label": "在本地复跑这个案例",
        "principles_title": "规则很短，要求很清楚。",
        "principles_description": "把期待写进项目：问什么先答什么，交付有结果，检查有依据。四行全文如下。",
        "principle_one": "直接回答用户当下的问题。",
        "principle_two": "需要交付时，先给结果或具体阻塞。",
        "principle_three": "据实报告你做过的操作、检查和重要未知。",
        "principle_four": "保留用户要求和项目规则，按需要说明理由。",
        "principle_note": "四行原文。复制时附带上下标记，方便以后撤回。",
        "setup_title": "下一次对话，就从这四行开始。",
        "setup_subtitle": "合入项目指令，再开一个新 Codex 会话，用手头真实的问题检查效果。",
        "copy_rules": "复制四行规则",
        "copy_prompt": "复制试用问题",
        "copied": "已复制",
        "copy_failure": "自动复制不可用，已选中文字，请手动复制。",
        "install_label": "追加到项目实际使用的指令文件",
        "install_note": "保留上下标记，只追加一次，保留已有项目指令。",
        "step_try": "先试一道题",
        "step_install": "合入项目指令",
        "step_verify": "开新会话核对",
        "step_remove": "需要时撤回",
        "source_title": "每份回答，都能找到来处。",
        "source_description": "读原始记录，复跑本地夹具，也可以带着你自己的案例来。",
        "source_replay": "复跑原始证据",
        "source_replay_note": "Git diff、CSV 下载与接收端读回。",
        "source_records": "阅读实验记录",
        "source_records_note": "场景说明与历史 Codex 结果。",
        "source_feedback": "提供一个案例",
        "source_feedback_note": "你问了什么，期待什么，实际发生了什么。",
        "footer_description": "把话说在眼前这件事上。",
        "back_top": "回到顶部",
    },
}


def render_reply(answer, lang, copy):
    condition = answer["condition"]
    original = answer["original"]
    translated = answer["language"].split("-")[0] != lang
    visible = answer[lang] if translated else original
    translation_label = copy["translated"] if translated else copy["original_label"]
    exact_reply = (
        f'<details class="original"><summary>{copy["original"]}</summary>'
        f'<pre class="answer-text" lang="{escape(answer["language"])}">{escape(original)}</pre></details>'
        if translated else ""
    )
    style = "reply" if condition == "baseline" else "reply reply-rule"
    return (
        f'<figure class="{style}"><figcaption><strong>{copy[condition]}</strong>'
        f'<span class="reply-kind">{translation_label}</span></figcaption>'
        f'<pre class="answer-text">{escape(visible)}</pre>{exact_reply}'
        f'<div class="run-id">run <code>{escape(answer["run"])}</code></div></figure>'
    )


def render_evidence(evidence, lang, copy, comparison):
    excerpt = escape(evidence.get("text") or "")
    evidence_file = evidence.get("href")
    file_link = f'<a href="{escape(evidence_file)}">{copy["file"]}</a>' if evidence_file else ""
    if excerpt.startswith("diff --git"):
        lines = []
        for line in evidence["text"].splitlines():
            style = "diff-add" if line.startswith("+") else "diff-remove" if line.startswith("-") else "diff-context"
            lines.append(f'<span class="{style}">{escape(line)}</span>')
        content = '<pre class="evidence-text diff">' + "\n".join(lines) + '</pre>'
    else:
        content = f'<pre class="evidence-text">{excerpt}</pre>' if excerpt else ""
    conditions = evidence.get("conditions_href")
    conditions_link = f'<a href="{escape(conditions)}">{copy["conditions"]}</a>' if conditions else ""
    conclusion = f'<p class="comparison">{escape(comparison)}</p>' if comparison else ""
    return (
        f'<details class="proof"><summary><span class="proof-symbol" aria-hidden="true">≡</span>{copy["evidence"]}</summary>'
        f'<div class="proof-body"><p>{escape(evidence[lang])}</p>{content}<div class="evidence-links">'
        f'{file_link}{conditions_link}<a href="{REPO}replay/README.md">{copy["reproduce"]}</a></div>{conclusion}</div></details>'
    )


def render_case(case, lang, copy):
    case_id = case["id"]
    before, after = (render_reply(answer, lang, copy) for answer in case["answers"])
    comparison = case.get("comparison", {}).get(lang)
    decision = f'<p class="decision">{copy["decision"]}</p>' if case_id.startswith("ship-") else ""
    method = case["method"]
    return (
        f'<article class="case" id="{case_id}" data-case-panel aria-labelledby="{case_id}-title">'
        f'<header class="case-heading"><div><p class="case-label">{copy["case_label"]}</p>'
        f'<h3 id="{case_id}-title">{escape(case["question"][lang])}</h3></div>'
        f'<a class="permalink" href="#{case_id}">{copy["permalink"]}</a></header>'
        f'<p class="context">{escape(case["context"][lang])}</p>'
        f'<div class="reply-grid">{before}{after}</div>{decision}'
        f'{render_evidence(case["evidence"], lang, copy, comparison)}'
        f'<div class="case-footer"><p class="host">{escape(case["host"])} / {copy["matched"]}</p>'
        f'<details class="method"><summary>{copy["method"]}</summary><div class="method-body">'
        f'<p><code>{escape(method["requested_model"])}</code> / {escape(method["effort"])} / {escape(method["sandbox"])}</p>'
        f'<p>{copy["replay_label"]}</p><pre>{escape(case["replay"])}</pre>'
        f'<p>rules SHA-256</p><code class="hash">{escape(method["four_lines_sha256"])}</code>'
        '</div></details></div></article>'
    )


def render_hero(case, lang, copy):
    """Use complete source replies, never promotional rewrites of the evidence."""
    replies = []
    for answer in case["answers"]:
        condition = answer["condition"]
        formatted = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(answer[lang]))
        replies.append(
            f'<div class="hero-reply hero-{condition}"><span class="hero-reply-label">{copy[condition]}</span>'
            f'<p>{formatted}</p></div>'
        )
    translation = copy["translated"] if lang == "en" else copy["original_label"]
    return (
        f'<div class="replay-stage"><div class="stage-top"><span class="record-dot" aria-hidden="true"></span>'
        f'<span>{copy["recorded"]}</span><span>{translation}</span></div>'
        f'<div class="stage-question"><span aria-hidden="true">↳</span>{escape(case["question"][lang])}</div>'
        f'<div class="hero-replies">{"".join(replies)}</div>'
        f'<a class="stage-evidence" href="#changed-file"><span class="file-icon" aria-hidden="true">±</span>'
        f'<span><code>src/report-title.mjs</code><small>{copy["evidence"]}</small></span>'
        '<span class="diff-count" aria-hidden="true">+1 −1</span></a></div>'
    )


def render_markdown(cases):
    titles = {
        "changed-file": "Which file changed? · 你改了哪个文件？",
        "ship-normal": "Ordinary download only · 只验普通下载",
        "ship-full": "Both downloads · 两项下载均已验证",
        "explain": "Why did the append fail? · 为什么追加失败？",
    }
    blocks = [
        "# Recorded replies · 实跑回放",
        "Each pair saw the same question and evidence. The Chinese replies are the recorded originals.",
        "每组的两次会话拿到相同题面和证据。中文版是实跑首答，英文是译文。",
        "[Reproduce the evidence · 复跑证据](../replay/README.md)",
    ]
    for case in cases:
        blocks.extend((f'## {titles[case["id"]]}', case["host"]))
        for lang in ("en", "zh"):
            copy = COPY[lang]
            blocks.extend((f'**{case["question"][lang]}**', case["context"][lang]))
            for answer in case["answers"]:
                blocks.append(f'**{copy[answer["condition"]]}**  ·  {answer["run"]}')
                blocks.append("\n".join(f"> {line}".rstrip() for line in answer[lang].splitlines()))
            blocks.append(case["comparison"][lang])
        evidence = case["evidence"]
        blocks.append(f'[Evidence file · 证据文件]({evidence["href"]})')
    return ("\n\n".join(blocks) + "\n").encode()


def write_or_check(destination, content, check):
    if check:
        if not destination.is_file() or destination.read_bytes() != content:
            raise ValueError(f"{destination.name} is stale. Run python -B demo/build.py.")
    else:
        destination.write_bytes(content)


def setup_blocks(guide, rule):
    contents = (DOCS / guide).read_text(encoding="utf-8")
    prompt, = re.findall(r"(?ms)^\x60{3}text\n(.+?)^\x60{3}$", contents)
    marked, = re.findall(r"(?ms)^\x60{3}markdown\n(.+?)^\x60{3}$", contents)
    expected = "<!-- drop-the-act begin -->\n" + rule + "<!-- drop-the-act end -->\n"
    if marked != expected:
        raise ValueError(f"{guide} has a different instruction block from rules/conversation.md")
    return {"setup_prompt": escape(prompt.rstrip("\n")), "setup_rules": escape(marked.rstrip("\n"))}


def validate_conversations(data):
    """Keep showcased replies tied to the exact prompts and installed rule version."""
    source = ROOT / "evaluation/conversation-followup-cases.json"
    if sha256(source.read_bytes()).hexdigest() != data["cases_sha256"]:
        raise ValueError("Conversation prompts differ from their frozen comparison")
    original_cases = {case["id"]: case for case in json.loads(source.read_bytes())}
    if {case["id"] for case in data["cases"]} != set(original_cases):
        raise ValueError("The showcase must retain all four comparison scenarios")
    for condition, filename in (("four-lines", "four-lines.md"), ("conversation", "conversation.md")):
        if sha256((ROOT / "rules" / filename).read_bytes()).hexdigest() != data["rule_sha256"][condition]:
            raise ValueError(f"{filename} differs from the recorded comparison")
    for case in data["cases"]:
        if case["prompt_original"] != original_cases[case["id"]]["prompt"]:
            raise ValueError(f'{case["id"]}: original question changed')
        for answer in case["answers"]:
            if sha256(answer["original"].encode()).hexdigest() != answer["sha256"]:
                raise ValueError(f'{case["id"]}: original reply changed')
            if answer[answer["language"]] != answer["original"] or not answer["zh"] or not answer["en"]:
                raise ValueError(f'{case["id"]}: reply text or translation is missing')
        if not all(case[field][lang] for field in ("title", "category", "prompt", "notes") for lang in ("zh", "en")):
            raise ValueError(f'{case["id"]}: bilingual content is missing')


def build(check=False):
    template = Template((ROOT / "demo/template.html").read_text(encoding="utf-8"))
    cases = json.loads((DOCS / "demo-cases.json").read_bytes())
    if tuple(case["id"] for case in cases) != CASE_IDS:
        raise ValueError(f"Expected demo cases in this order: {', '.join(CASE_IDS)}")
    for case in cases:
        baseline, comparison = case["answers"]
        if baseline["condition"] != "baseline" or comparison["condition"] not in ("four-lines", "candidate"):
            raise ValueError(f'{case["id"]}: unexpected order of reply conditions')
        evidence_file = case["evidence"].get("href")
        if evidence_file and not (DOCS / evidence_file).is_file():
            raise ValueError(f'{case["id"]}: evidence file is missing')
    rule = (ROOT / "rules/conversation.md").read_text(encoding="utf-8")
    conversation_data = json.loads((DOCS / "conversation-cases.json").read_bytes())
    validate_conversations(conversation_data)
    conversations = conversation_data["cases"]
    # Browsers may retain the previous release's assets for ten minutes on Pages.
    asset_versions = {
        f"{kind}_version": sha256((DOCS / f"demo.{kind}").read_bytes()).hexdigest()[:12]
        for kind in ("css", "js")
    }
    for lang, copy in COPY.items():
        copy = {**copy, **SITE_COPY[lang]}
        rendered_cases = "\n".join(render_case(case, lang, copy).replace(" data-case-panel", "") for case in cases)
        html = template.substitute(
            {field: escape(value) for field, value in copy.items()},
            **setup_blocks(copy["setup_guide"], rule),
            **asset_versions,
            cases=rendered_cases,
            conversation_cases="\n".join(render_conversation(case, lang) for case in conversations),
            conversation_tabs=render_tabs(conversations, lang),
            hero=render_conversation_hero(conversations[0], lang),
        ).encode()
        write_or_check(DOCS / copy["page"], html, check)
    replay = render_markdown(cases)
    for name in ("replay.md", "replay.txt"):
        write_or_check(DOCS / name, replay, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the existing static pages to their source")
    build(parser.parse_args().check)
