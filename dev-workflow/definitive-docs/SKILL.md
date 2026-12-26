---
name: definitive-docs
description: Write and repair docs so that they state what holds for a reader who arrives later instead of narrating how they were edited, without losing evidence, decisions, warnings or open questions. Use when writing, changing or reviewing reference docs, READMEs, runbooks, project, household or finance docs, code comments, docstrings, or agent instruction files (CLAUDE.md, AGENTS.md, SKILL.md), and when asked to clean up, tighten, "definitize", de-hedge, or remove AI-generated cruft from docs. Typical signs are change narration ("now uses...", "should be X instead of Y"), research narration ("based on a search of..."), hedging ("this probably handles..."), rot-prone words ("currently", "the new API") and chat residue ("as requested"). Not for changelogs, handoffs, plans, logs, minutes, decision records, post-mortems, commit messages, PR descriptions, contracts, quotes or prompt templates, and not for how strict a rule should be (right-sized-rules).
---

# Definitive Docs

Documentation tells a later reader what holds: how something is, how it must be, what was decided, what is planned, what is not known. Each stays recognisable as what it is. It does not tell the story of the document, the search, or the conversation that prompted the edit.

An agent editing docs mid-conversation leaks that story into the prose:

> The timeout should be 30s instead of 10s, because based on a search of the gateway config, the upstream drops connections at 35s.

A reader who opens the file for the first time never saw `10s` and did not watch the search. Once the client's config is known to say 30s, the definitive form is:

> Timeout is 30s (client config). The upstream gateway drops connections at 35s (gateway config).

The reason survives because it is about the system. The narration goes because it was about the edit.

**Remove the story, keep the information.** A doc that narrates is untidy. A doc that lost a warning, a date or a doubt is wrong, and nobody can see it.

## The three tests

Apply them to every sentence you write or change.

**Fresh-reader test.** Does it make sense to somebody who has never seen the previous version, the conversation or the commit? If it leans on something they cannot see, rewrite it so that it stands alone.

**Twelve-month test.** Can somebody who reads it in a year tell whether it still holds? "Currently uses Postgres 14" leaves them guessing. "Uses Postgres 14 (`compose.yml`)" or "(server checked 2026-03-02)" does not. Write dates with the year, and say what happened on that date: it took effect, it was decided, or it was checked. Never date a check that you did not make. Balances, prices, measurements and status are meant to age: keep them, with their date.

**Loss test.** Put the old sentence beside the new one. What did the old one tell that the new one does not, and what does the new one claim that the old one did not? Every difference needs a reason other than style. These are information, not narration:

- a warning, and its strength
- a reason, an exception, a condition, an obligation, an open question
- who decided, approved or stated something, when, and for what
- when and how something was measured or tested, and what was not checked
- an attempt that failed, an option that was rejected
- since when something is switched off, waived or temporary, and what ends it

## What to fix

**The right side never says more than you know.** Where a rewrite holds a detail that the original lacks, such as a name, number, version, reason or link, look it up first. If you cannot, remove only the narration.

### Change narration

Prose that describes the difference from a state that no longer matters to anyone.

| Instead of | Write |
|---|---|
| The default should be 5, not 3 (and the config says 5) | Default: 5 (and still "must be 5" if that is required) |
| The default should be 5, not 3 (and the config still says 3) | Default: 3. It should be 5 (not changed in the config yet) |
| Now uses the v2 endpoint instead of v1 | Uses the v2 endpoint |
| This was updated to accept a list | Accepts a list |
| No longer requires an API key | Requires no API key |

Keep the old state where a reader can still meet it or fall back into it: an old code, label, price, version, link or habit, a failed attempt. State it as a fact: "Code 4411, valid until 2026-05-03, does not open the gate." "Do not centre the pill on one page: that was tried and made it jump between tabs."

### Research narration

Drop the story of the search and keep the evidence, in short form.

| Instead of | Write |
|---|---|
| After checking the docs, the flag appears to be `--strict` (and the docs for this version say so) | The flag is `--strict` |
| Based on a grep of the handlers, retries are capped at 3 | The handlers cap retries at 3 (other paths not searched) |
| Per Dana's clarification of 2026-03-02, batches are processed in order | Batches are processed in order, according to Dana (2026-03-02). "Must be" only if Dana required it |
| I called the insurer's hotline on 2026-05-03 and they told me burst pipes are covered | The insurer's hotline said by phone on 2026-05-03 that burst pipes are covered |

A fact that anybody can re-read in the file or system the doc names needs no more than that name. Give source, date and method when it was measured or tested, rests on somebody's word, was checked only in part, can change without a change in this project (a price, somebody else's service, what runs on a server), or matters for money, health, law, safety or access.

### Hedging

A hedge hands your uncertainty to every later reader. **The fix is never to delete the hedge word.** "I believe this uses Redis" → "Uses Redis" turns an honest doubt into an unsupported claim. In this order:

1. **Verify, then state it.** Read the code, the config, the contract, the manual. Run something only if you know that it changes nothing real, whether it succeeds or fails: never run `restore.sh` to find out whether it overwrites the database. State what the check showed: one observation proves that case, and a config in the repository does not prove what runs in production. When two sources disagree, find out which one governs. If you cannot tell, write down what each says.
2. **Say what is not known.** When you cannot verify it and somebody could act on it, keep it as an open point with what it rests on: "Not verified: the script may overwrite the live database." Warnings, medical, legal and financial observations and open questions always stay.
3. **Delete it** only if nobody would act differently without it, and list it in your report.

Uncertainty that belongs to the subject is a statement and no hedge: "Ordering is guaranteed within a partition, not across partitions." "The deposit may be refunded late." In a rule, "usually" and "prefer" are the strength of the rule.

If the user can settle it, ask. Until somebody has, use step 2 and list it in your report.

### Temporal rot

`currently`, `recently`, `newly`, `for now`, `the new X`, `latest`, `soon`, `temporarily`.

| Instead of | Write |
|---|---|
| Currently supports three providers | Supports three providers. Better, looked up: their names |
| The new caching layer | The caching layer. If there are two: its name, looked up |
| Recently added `--dry-run` | `--dry-run` is available. Better, looked up: since which version |
| Off for now | Temporarily off, with the start and the end that are known, and which of them is not recorded. Looked up: "Off since 2026-12-08, until the plan renews" |

A temporary state keeps its status, its start and what ends it. If the end is not recorded, say that. Never invent one, and never let a temporary state read like the normal one. If a value moves and no date can be found, say so or keep the word: "88% full" is worse than "currently 88% full".

### Conversational residue

`As requested`, `as we discussed`, `let me know if`, `feel free to`, `hope this helps`. Delete them where they are politeness. Where they carry a permission, a duty, a contact or who requires something, state that with its conditions and whom it is for: "Priya may restart the worker once Dana has confirmed the backup." "Priya tells Dana if the transfer fails." "The insurer requires yearly service."

### Document self-reference

`This section was added to clarify...`, `The earlier version of this doc said...`, `Expanded per review feedback`. Version control tells that. A correction that readers of an older copy need stays: "The dose table printed before 2026-05-03 is wrong."

If such a sentence is the only place that holds a decision, a date, a name, a reason or a warning, state that as a fact beside what it concerns. The sentence about the edit goes.

### Deferred uncertainty

`TODO: verify this is still accurate` says that the doc may be wrong and leaves it to nobody. Verify it now, or write what is unverified and what would settle it. Use the repository's own marker format, such as `TODO(<slug>):`, and name an owner or a ticket only if there is one and that format has room for it.

## What to leave alone

Doing too much is how this skill does harm. When in doubt, leave the sentence. In a mixed file, each passage goes by its own purpose.

- **Durable reasons.** "Batch size is 500 because the API rejects payloads above 1 MB" is no change narration. The question is whether the reason is about the system or about the edit. If the reason has expired, report it.
- **Requirements, plans and proposals.** "The parser should reject empty input" is a specification. Never turn it into "rejects".
- **Real deprecation notices,** stated as facts: "`parse()` is deprecated", with version and successor if you know them.
- **Dated facts.** "Security patches until April 2027", "88% full on 2026-09-23".
- **History that is kept on purpose,** in files and in single sections: changelogs, release notes, migration guides, decision records, post-mortems, RFCs and design docs, handoffs, plan files, status notes, logs, minutes, tables of test results, rejected options, commit messages, pull request descriptions. Correct an error there if asked, and keep the sequence, the evidence and the names.
- **Wording that is not yours to change:** quotes, transcripts, contracts, licences, signed or approved text, vendored and generated files, somebody else's uncommitted work.
- **Wording that a machine reads:** frontmatter values, headings used as anchors, prompt templates, the examples in prompts and skills, templates, fixtures, error messages, IDs, generated blocks, markers.
- **Prose that only looks like a violation.** "New connections are pooled" uses `new` as a term, and "install the latest patch release" is a rule. Do not restyle sentences that are already fine.

## Cleanup beside another edit

- **Asked only to review or check: report, and edit nothing.**
- In a file under about 200 lines, clean the whole file. In a longer one, clean the sections you touch and glaring cases nearby. Touch other files only if asked.
- Do so only where the text is yours or the user's to edit. In a pull request to other people, and where somebody else has uncommitted changes, keep to the sentences your task changes and report the rest.
- **A wording pass changes no content,** except that a fact you checked may be corrected, with its source in the report. A rule, a procedure or a responsibility that seems wrong goes into the report, unless the task was to correct it. "Recreate the folder and restart" must not become "have somebody recreate the folder" along the way.
- If the cleanup outweighs the requested change, keep it apart: its own commit if you were asked to commit, otherwise a word in the report.
- **Then read the diff once more, only for the loss test.** `git diff --word-diff` shows it best. Where git cannot show exactly your change (no repository, a new or staged file, somebody's earlier uncommitted changes), copy the file to a temporary folder before the first edit and compare with the copy. A file that did not exist before this task has no old version: reread it against your sources.

**Report** what you fixed, every fact, name, date, reason or warning that is no longer in the doc and why, claims you corrected with their source, and what you found and left. If nothing was lost, one line will do.

## CLAUDE.md and agent instruction files

An agent obeys these literally, so a small change of wording changes what it does.

- **Direct wording, same strength.** "We decided to use pnpm" → "Use pnpm (decided)", with who and when if you can find it. "The user prefers tabs" → "Prefer tabs (the user's preference)." Never make a must out of a preference, and never add a prohibition that nobody stated.
- **Approvals keep who gave them, their date and their limits.** "Restarting `db-1` was approved on 2026-12-12, for that night" must never become "Restart `db-1`." If an approval is used up or has expired, say so beside it, where the next agent reads it, and in the report.
- **No session memory, but keep what it taught.** "Remember that last time the forced sync wiped the volume" → "A forced sync wiped the volume once." It becomes "Never force the sync, it wiped the volume" only if that was agreed.
- **One valid rule.** When it is clear that a rule was superseded, replace it instead of leaving both. When it is not, report the conflict. Keep "not X, because..." where somebody could go back to X, and keep both where each applies to a different version or group. Follow the file's own convention for reversed decisions.
- A line that holds no instruction, permission, duty, fact, reason, warning or open question, and that gives the lines around it no scope or structure, can go.

## Scanning an existing tree

`scripts/scan_docs.py` in this skill's folder lists candidates for many of the wordings above, not all. Call it by its full path from the project (Python 3.8 or later). If it is missing, say so and go on by hand.

```bash
python3 <this skill's folder>/scripts/scan_docs.py docs/ CLAUDE.md README.md
python3 <this skill's folder>/scripts/scan_docs.py . --category hedging,change_narration
python3 <this skill's folder>/scripts/scan_docs.py . --include-source   # comments and Python docstrings too; some strings slip in
python3 <this skill's folder>/scripts/scan_docs.py . --format json
```

- It reads `.md`, `.mdx`, `.markdown`, `.rst`, `.txt`, `.adoc` and `README` without an extension. It leaves out fenced code (badly closed code blocks can hide a passage), and below the folder you name, linked folders, build and dependency folders, hidden folders except `.claude` and `.github`, and what its name shows to be a changelog, handoff, decision record or post-mortem. It names the history files and the linked, build and history folders that it left out. It does read plans, logs and minutes: leave their hits alone.
- It does not look for a plain "may", "might", "could" or "should work", because most of them are right. Watch for those as you read.
- Exit code 0: no candidates. 1: candidates. 2: incomplete, and each `NOT SCANNED` line on stderr says why, also with `--format json`.
- **It finds candidates and decides nothing.** Most hits are legitimate prose, and it does not see a wording that is split over two lines. Apply the three tests to each hit by hand. Never replace in bulk, and do not let it block a commit: nobody should reword a true sentence to get a 0.
