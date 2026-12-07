# Setup interview and preferences file

Run this once, before any discovery. Ask in two or three short rounds, not one long form: people answer better when the questions arrive in groups. Offer sensible defaults so they can just say "yes". Use the person's own words where possible.

## Round 1: the work and the place

- **Target work:** job titles or the kind of work (e.g. "data analyst, BI, junior data science"). Full-time job, internship, working student, freelance/contract, or several?
- **Locations:** cities or regions, and a radius (e.g. "Hamburg + 30 km", "anywhere in the Netherlands"). Remote? Remote companies in which countries? Open to relocation?
- **Start date:** now, or a specific window (e.g. "from August 2027")?
- **Company types:** industries they like, size (startup / mid-size / large), and anything to avoid (e.g. "no staffing agencies", "no gambling", "no companies I already applied to").
- **Languages:** which languages they can work and write emails in, and at what level. This decides the email language per company.

## Round 2: their story

- **CV:** ask for the CV file (PDF to attach; any format to read). Build `profile.md` from it (template below) and show it back for confirmation. Every claim in every email comes from this file, so it has to be right.
- **Best proof points:** the two or three achievements they would lead with, with numbers only if the CV or they themselves state them.
- **What they are asking for:** a conversation, an internship of N months, a small paid pilot project…
- **Signature:** name, phone (optional), LinkedIn, portfolio/GitHub.

## Round 3: sending

- **Volume:** emails per send day. Default 10; suggest no more than about 25 a day from a personal Gmail account, since higher volume from one address hurts deliverability. More volume needs a second sending address, not a higher cap.
- **Send days and time:** default Monday to Friday, 09:00 local time (business hours in the recipients' time zone read better; for US recipients from Europe, early afternoon CET).
- **Approval mode:**
  - `review` (default): Claude drafts, the person approves every email, the schedule only sends approved ones.
  - `auto`: the scheduled run may approve emails built from a fixed template the person approved once, plus a researched one-sentence hook per company. Only offer this after they have seen and approved several drafts, and record the date they chose it.
- **Follow-up:** one follow-up after N days (default 10), or none.
- **Gmail connected?** If not, tell them where to connect it; continue meanwhile.

## preferences.md template

```markdown
# Outreach preferences
Updated: YYYY-MM-DD

## Target work
- Roles: …
- Type: full-time | internship | working student | freelance
- Start: …

## Where
- Locations: … (radius … km)
- Remote: … (countries: …)
- Relocation: yes/no

## Companies
- Industries to favour: …
- Size: …
- Never contact: staffing agencies, job aggregators, …

## Language and tone
- Email language rule: e.g. German for German companies unless they work in English; English otherwise
- Tone: formal | warm-professional
- Ask: e.g. "a 20-minute conversation about an internship of 3-6 months"

## Sending
- Daily cap: 10
- Send days/time: Mon-Fri 09:00 Europe/Berlin
- Approval mode: review (auto chosen on: —)
- Follow-up: one, after 10 days
- Attachments: cv.pdf

## Signature
Name / phone / LinkedIn / portfolio
```

## profile.md template

```markdown
# Profile (source of truth for every email claim)
Confirmed by the person on: YYYY-MM-DD

## Headline
One line: who they are and what they want.

## Proof points (with exact numbers as stated in the CV)
- …

## Skills and tools
- …

## Education
- …

## Languages
- …

## Practical facts
- Lives in …, available from …, work authorisation …
```

Write facts exactly as the CV states them. If something useful is unclear (a number, a date), ask; if they cannot confirm it, leave it out.
