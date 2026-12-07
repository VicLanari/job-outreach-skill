# job-outreach: a Claude skill for job-search outreach

A [Claude skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) that runs a direct-to-employer job search: you say what work you want and where, and Claude finds matching companies, researches each one on its own website, summarizes the research, drafts a personal email per company, and sends the emails on a schedule from your own Gmail, with one follow-up and reply tracking.

Works for full-time jobs, internships, working-student roles and freelance pitches, in any language you can write in.

## What it does

1. **Preferences.** A short interview: target roles, locations and radius, start date, company types, languages, daily volume, send days and time, approval mode, signature. Your CV becomes `profile.md`, the only source of facts about you in any email.
2. **Discovery.** Builds a list of employers from job boards, business directories, regional employer lists and your own ideas. Skips staffing agencies and aggregators.
3. **Research.** Reads each company's own site: what they do, where you fit, one concrete fact to open the email with, open roles, and a contact address the company itself publishes.
4. **Summary.** A markdown table of every researched company, plus the ones left out and why.
5. **Drafts.** One short, specific email per company. Optional A/B testing of your core pitch.
6. **Approval.** By default you approve every email. An opt-in `auto` mode approves fixed-template emails with a researched opening line.
7. **Scheduled sending.** A Claude scheduled task sends approved emails on your send days through the Gmail connector, spaced 30-90 seconds apart, with one follow-up in the same thread, then checks replies and bounces and reports.

## Built-in limits

The send rules are enforced by `scripts/tracker.py`, not only by the prompt:

- daily cap (default 10) and chosen send days only
- one email per company, at most one follow-up, cancelled when they reply
- permanent do-not-contact and exclusions
- sending stops when more than 10% of the last 7 days' emails bounced
- a pause switch that stops everything at once

The skill never guesses email addresses, never looks people up on LinkedIn or people-search sites, never replies to companies on your behalf, and never asks for your email password.

## Requirements

- Claude with skills support (Claude Code, the Claude desktop app, or claude.ai)
- The **Gmail connector** connected to Claude (for sending, threads and reply checks)
- **Scheduled tasks** for automatic sending (Claude desktop app); without them you can send manually from chat
- Python 3 for `scripts/tracker.py` (standard library only)

## Install

Claude Code / desktop app:

```bash
git clone https://github.com/VicLanari/job-outreach-skill.git
cp -R job-outreach-skill/job-outreach ~/.claude/skills/
```

claude.ai: zip the `job-outreach` folder and upload it under Settings → Capabilities → Skills.

Then ask Claude something like *"Help me reach out to data analytics companies in Rotterdam about a junior analyst role"*.

## Layout

```
job-outreach/
  SKILL.md                 # the workflow
  references/setup.md      # preference interview, preferences.md and profile.md templates
  references/research.md   # discovery sources, research brief format, contact rules
  references/emails.md     # email shape, style rules, variants, the follow-up
  references/scheduling.md # scheduled-task prompt template and deliverability limits
  scripts/tracker.py       # SQLite ledger that enforces the send rules
```

Your data (preferences, profile, research, `tracker.db`) lives in a separate workspace folder, `~/job-outreach/` by default, never in this repo.

## A note on responsible use

Cold email works when it is rare, specific and true. Keep volumes low, write to companies that genuinely fit, and respect anyone who asks not to be contacted. You are responsible for following the email and data-protection rules that apply where you and your recipients are (for example GDPR in the EU).

## License

MIT, see [LICENSE](LICENSE).
