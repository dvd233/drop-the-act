# Conversation comparison method

The conversation rules aim for more natural, less defensive exchanges. The recorded comparisons let readers inspect actual replies to the same prompt. A development batch and any subsequent comparison are separate records, tied to the rule version used for that batch.

[Read the current rules](../rules/conversation.md) · [Recorded replies](conversation-cases.json) · [Project README](../README.md)

## Current comparison

The current batch contains four preset scenarios with supplied context about earlier friction while working with a coding assistant. Each scenario ran once under each of three conditions: default Codex, the original four lines, and the frozen conversation rules. All 12 initial runs completed with CLI exit code 0, in separate new sessions. No response was regenerated or replaced.

The frozen conversation rules for this batch have SHA-256 `dd87d1e59a2609a7f8f34c50609c05f3182705cbd08d624526548830f772dbe0`, matching the installation block in both Quickstarts. The host was Codex CLI 0.172.0, requesting `gpt-6.2-sol` with medium reasoning in a read-only isolated project. Conditions differed only in the project instruction file. Scenario text and run order were frozen before execution.

All four prompts and their generated replies are in Chinese. The English page provides translations, with the Chinese originals available to expand; these are not separate English model runs.

The page compares the original four-line version of this project with the new conversation rules. Default Codex is available in every case as a third comparison. Default Codex also answered several of these prompts well; the display does not label it as a universally defensive baseline.

One visible change is in the unnecessary-records scenario: the four-line reply adds that this response changed no files and deleted neither record, although the question asks whether the records are needed. The new reply owns the unnecessary addition and describes what to keep. In the repeated-regression scenario, the new reply explicitly acknowledges that the user already stated the requirement twice and that the previous check was treated as completion too soon. Each observation belongs to that specific reply, not to a measured success rate.

[Frozen scenarios](../evaluation/conversation-followup-cases.json) · [All 12 replies and hashes](conversation-cases.json)

## Development batch 1

This batch contains 24 first-response runs: eight preset, self-authored scenarios, each run once under three conditions. Six scenarios are in Chinese and two in English.

| Condition | Instruction text |
| --- | --- |
| Default Codex | No Drop the Act rule block |
| Original four lines | The original `rules/four-lines.md` |
| Conversation candidate | The candidate frozen for this development batch |

The conversation candidate for this batch has SHA-256 `e0dc9ebf19565020119a8ab6f5c2e427d4ebe29d0f9eaa1f0d39cfc8d9d2cef4`. Its [frozen rule text](../evaluation/rules/conversation-dev-01.md) and [all 24 initial replies](../evaluation/development-01.json) are archived separately. This is an earlier rule version than the current installation block.

Each condition used an independent new session of ordinary Codex CLI 0.172.0, with `gpt-6.2-sol` and medium reasoning requested. The sessions were read-only and received the same scenario text. Run order was frozen in advance. There was one initial run per scenario and condition, with all initial results retained.

All 24 initial runs completed with CLI exit code 0. Native Codex already answered the straightforward sharing and correction prompts naturally, and this batch did not show a clear improvement. Its results informed the more specific rules and the subsequent friction scenarios. The original responses and rule version remain available.

The current comparison and this development batch are kept separate. They use different rule versions and scenarios, so their replies are not pooled into one score.

## What the prompts represent

Some scenarios include written context about an earlier exchange or an earlier assistant statement. That context is supplied inside a new session. The resulting reply is a first response to simulated prior context, not a recording of a real multi-turn correction by the same session.

Keep original replies and scenario text together when reading the examples. Evaluate the response to the actual request: whether it responds to the shared experience, handles correction or disagreement, and preserves facts, conditions, and important uncertainty. Shorter text alone is not the intended outcome.

The friction scenarios were self-authored from the project's own positioning feedback and recurring complaints about coding-agent interactions: defending unnecessary process, losing an earlier requirement during a repair, and reporting irrelevant unperformed actions. They are reconstructions, not verbatim user transcripts. Background reading includes [Codex issue 18104](https://github.com/openai/codex/issues/18104), [Codex issue 39059](https://github.com/openai/codex/issues/39059), and a [cross-agent discussion about unperformed-action reports](https://news.ycombinator.com/item?id=49610631).

## Inspect or rerun a case

The JSON records include each complete question, original response, condition, run identifier, rule hash, and response hash. The website build checks the prompt archive and rule version against these records, and checks every original response hash. Run `python -B demo/build.py --check` to verify the generated pages against their sources.

For a new model run, use the original question from the JSON in three fresh, isolated Codex projects. Leave one without Drop the Act, add `rules/four-lines.md` to the second, and add `rules/conversation.md` to the third. Use the same CLI/model settings for all three and retain each first response. A new run is a new observation, not an exact reproduction of the recorded wording. Record its rule hash and model settings rather than overwriting this batch.

## Human outcomes

There are no human preference statistics for these comparisons. These recordings do not establish a general improvement in naturalness, fewer follow-up questions, or better outcomes for users. **Human outcomes have not been verified. 真人效果尚未验证。**

The earlier study of 132 sessions compared the original four lines with candidate 0.1.0 on technical scenarios. Those scores remain in the [historical section of the README](../README.md#reproduce); they are not results for the conversation rules.
