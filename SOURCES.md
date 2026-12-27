# Sources

The people and repos behind this setup, and what I took from each. Ideas are credited here. Code from others is copied only where [LICENSES.md](LICENSES.md) says so. Everything else is a link.

## People to follow

| Who | Where | What I took |
|---|---|---|
| Lauren Tan | [@poteto](https://x.com/poteto) | The order of fixes: code shape, then checks, then verification, prose last. Turn each correction into a check. Review proof, not promises |
| Matt Pocock | [@mattpocockuk](https://x.com/mattpocockuk) | Deep modules and the deletion test. A glossary of a repo's own words |
| Boris Cherny | [@bcherny](https://x.com/bcherny) | Let the agent test its own work by using it. Riskier changes get more review. [`/checkup`](https://x.com/bcherny/status/2074997570317779038), the idea behind step 10 |
| Thariq Shihipar | [@trq212](https://x.com/trq212) | Mockups and reference boards first. One thread can carry a big task |
| Addy Osmani | [@addyosmani](https://x.com/addyosmani) | Specs with a clear done line. Change a pattern everywhere at once. Write down only what the code can't say |
| Andrej Karpathy | [@karpathy](https://x.com/karpathy) | Agents get better where results can be checked |
| Salvatore Sanfilippo (antirez) | [@antirez](https://x.com/antirez) | How far to trust agent-written code without reading every line |
| Tibo Sottiaux | [@thsottiaux](https://x.com/thsottiaux) | How the Codex team itself works |
| Garry Tan | [@garrytan](https://x.com/garrytan) | A look at a much larger setup. I kept mine small |

## Repos

| Repo | Licence | What I took |
|---|---|---|
| [cursor/plugins, pstack folder](https://github.com/cursor/plugins/tree/main/pstack) | MIT | `sharpen` and `correct` are changed copies. The best single pack to read |
| [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Ideas: codebase design, glossary format |
| [omaribrahim6/ostack](https://github.com/omaribrahim6/ostack) | MIT | The idea behind `bites.py`: a fix's test must fail on the old code. Also its six bugs, as a model test |
| [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude) | MIT | pstack carried over to Claude Code, Codex, Gemini, Grok Build and more. For anyone who wants the whole pack in another tool. Nothing copied |
| [chhoumann/t3-pstack](https://github.com/chhoumann/t3-pstack) | MIT | pstack for T3 Code, made from pstack-claude. Nothing copied |
| [pingdotgg/t3code](https://github.com/pingdotgg/t3code) | MIT | The app that t3-pstack runs in, and the code ostack's six bugs come from. Nothing copied |
| [RinDig/icm-architect](https://github.com/RinDig/icm-architect) | MIT | Ideas in `map-repo`: folders as the architecture, and the cold walk test |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | MIT | Read and compared. Nothing copied |
| [garrytan/gstack](https://github.com/garrytan/gstack) | MIT | Read and compared. Nothing copied |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT | Less is more, as a review step. Used for a while, then dropped for pstack |
| [georgewangyu/GeorgeCodingAgent](https://github.com/georgewangyu/GeorgeCodingAgent) | MIT | The question "would a much smarter model still need this rule?" |
| [agentsmd/agents.md](https://github.com/agentsmd/agents.md) | MIT | The `AGENTS.md` format |
| [openai/codex](https://github.com/openai/codex) | Apache 2.0 | Codex itself, and its hook and session formats |
| [astral-sh/ruff](https://github.com/astral-sh/ruff) | MIT | The Python linter in `check.sh` |
| [Yelp/detect-secrets](https://github.com/Yelp/detect-secrets) | Apache 2.0 | The secret scan in `check.sh` |

**How the pstack family fits together:** Lauren Tan's pstack came first. pstack-claude carries it to other tools, and t3-pstack builds on that for T3 Code. ostack is a much smaller take on pstack, with its review brief adapted from t3-pstack.

## Worth reading in full
- Lauren Tan, [All Code Is Slop (Except Mine)](https://www.youtube.com/watch?v=O_zcc6Xl12g), Nov 11, 2026. If you watch one thing, watch this.
- Anthropic, [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/), Dec 8, 2026: which rules to delete as models improve.
- Addy Osmani, [How to write a good spec](https://addyosmani.com/blog/good-spec/), Jan 13, 2026, and [Brownfield agentic engineering](https://addyosmani.com/blog/brownfield-agentic-engineering/), Sep 14, 2026.
- Matt Pocock, [AI coding workflow](https://ai.engineer/talks/ai-coding-workflow).
- [Boris Cherny's workflow](https://www.infoq.com/news/2026/01/claude-code-creator-workflow/), Jan 2026.
- Andrej Karpathy, [2025 year in review](https://karpathy.bearblog.dev/year-in-review-2025/).
- antirez, [news 154](https://antirez.com/news/154) and [news 169](https://antirez.com/news/169).
- Math checks, for and against: [Martin Kleppmann](https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html), Dec 8, 2025, and [Hillel Wayne](https://buttondown.com/hillelwayne/archive/llms-are-bad-at-vibing-specifications), Mar 10, 2026.
- Van Clief and McDermott, [the folder method](https://arxiv.org/abs/2603.16021).

## Codex documentation this relies on (read Dec 26, 2026)
[AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Skills](https://learn.chatgpt.com/docs/build-skills) · [Hooks](https://learn.chatgpt.com/docs/hooks) · [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Models](https://learn.chatgpt.com/docs/models)

## Where they disagree, and my pick
- **Rules in words or in checks?** Boris Cherny adds each mistake to the instructions file. Lauren Tan turns it into a check. I pick the check.
- **Questions one at a time or in a batch?** Matt Pocock goes one at a time. I batch them, with the agent's pick first.
- **Read the code or the proof?** antirez read every line in 2025. By 2026 he and Lauren Tan review ideas and proof. I review proof, unless a team's rules say otherwise.
- **Keep the plan or delete it?** Addy Osmani keeps a living spec. I delete plans once the work ships.
- **One agent or many?** Lauren Tan races rival versions. I use one focused agent, and rivals only for a genuinely hard part.
