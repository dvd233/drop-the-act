"""Render the offline demo from the de-identified Codex comparisons."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from string import Template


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
    },
}


def render_reply(answer, lang, copy):
    condition = answer["condition"]
    original = answer["original"]
    translated = answer["language"].split("-")[0] != lang
    visible = answer[lang] if translated else original
    translation_label = f'<span>{copy["translated"]}</span>' if translated else ""
    exact_reply = (
        f'<details class="original"><summary>{copy["original"]}</summary>'
        f'<pre class="answer-text" lang="{escape(answer["language"])}">{escape(original)}</pre></details>'
        if translated else ""
    )
    style = "reply" if condition == "baseline" else "reply reply-rule"
    return (
        f'<figure class="{style}"><figcaption><strong>{copy[condition]}</strong>'
        f'<span>{escape(answer["run"])}</span>{translation_label}</figcaption>'
        f'<pre class="answer-text">{escape(visible)}</pre>{exact_reply}</figure>'
    )


def render_evidence(evidence, lang, copy, comparison):
    excerpt = escape(evidence.get("text") or "")
    evidence_file = evidence.get("href")
    file_link = f'<a href="{escape(evidence_file)}">{copy["file"]}</a>' if evidence_file else ""
    content = f'<pre class="evidence-text">{excerpt}</pre>' if excerpt else ""
    conclusion = f'<p class="comparison">{escape(comparison)}</p>' if comparison else ""
    return (
        f'<details class="proof"><summary>{copy["evidence"]}</summary>'
        f'<p>{escape(evidence[lang])}</p>{content}<div class="evidence-links">'
        f'{file_link}<a href="{REPO}replay/README.md">{copy["reproduce"]}</a></div>{conclusion}</details>'
    )


def render_case(case, lang, copy):
    case_id = case["id"]
    first = case_id == "changed-file"
    heading = "h3" if case_id.startswith("ship-") else "h2"
    before, after = (render_reply(answer, lang, copy) for answer in case["answers"])
    opening_reply = before if first else ""
    comparison = case.get("comparison", {}).get(lang)
    decision = f'<p class="decision">{copy["decision"]}</p>' if case_id.startswith("ship-") else ""
    style = "case case-lead" if first else "case"
    return (
        f'<article class="{style}" id="{case_id}" aria-labelledby="{case_id}-title">'
        f'<header class="case-heading"><{heading} id="{case_id}-title">'
        f'{escape(case["question"][lang])}</{heading}>'
        f'<a class="permalink" href="#{case_id}">{copy["permalink"]}</a></header>'
        f'<p class="context">{escape(case["context"][lang])}</p>{opening_reply}'
        f'<details class="reveal"><summary class="action">{copy["see"]}</summary>'
        f'<div class="reveal-content">{"" if first else before}{after}{decision}'
        f'{render_evidence(case["evidence"], lang, copy, comparison)}</div></details>'
        f'<p class="host">{escape(case["host"])}</p></article>'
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
        raise ValueError(f"{guide} has a different instruction block from rules/four-lines.md")
    return {"setup_prompt": escape(prompt.rstrip("\n")), "setup_rules": escape(marked.rstrip("\n"))}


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
    rule = (ROOT / "rules/four-lines.md").read_text(encoding="utf-8")
    for lang, copy in COPY.items():
        lead, normal, full, explain = (render_case(case, lang, copy) for case in cases)
        html = template.substitute(
            {field: escape(value) for field, value in copy.items()},
            **setup_blocks(copy["setup_guide"], rule),
            lead_case=lead, ship_cases=f"{normal}\n{full}", explain_case=explain,
        ).encode()
        write_or_check(DOCS / copy["page"], html, check)
    replay = render_markdown(cases)
    for name in ("replay.md", "replay.txt"):
        write_or_check(DOCS / name, replay, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the existing static pages to their source")
    build(parser.parse_args().check)
