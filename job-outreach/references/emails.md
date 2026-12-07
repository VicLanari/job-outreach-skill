# Writing the emails

## Shape of a first email (120–200 words)

1. **Subject:** short and specific. Says what is being asked and who is asking, e.g. `Data analyst internship: Alex Example` or `Freelance data analyst for Acme: small paid pilot?`. No clickbait, no "Quick question".
2. **Greeting:** the named contact if the company lists one ("Hello Anna Schmidt," / "Guten Tag Anna Schmidt,"; never guess Mr/Ms), otherwise the language's neutral form ("Dear Acme team," / "Sehr geehrte Damen und Herren,").
3. **Hook (1–2 sentences):** why this company, built on the hook fact from the research brief, and a short clause on why that matters to the person. This is the only part that must be unique per company.
4. **Proof (one paragraph):** 2–3 proof points from `profile.md` chosen for what this company does. Numbers exactly as in the profile.
5. **Ask and practicals:** what they want (role type, start, length), location/availability, language levels when relevant, "CV attached", and one clear next step (a short call).
6. **Sign-off and signature** from preferences.md.

Write in the company's working language per the preferences rule. Plain text, short paragraphs, no bullet lists, no attachments other than the CV (and what the person chose).

## Style rules

- Specific and true beats impressive. If the hook could be sent to any company, rewrite it.
- No em dashes, no buzzwords ("passionate", "synergy", "leverage", "dynamic team"), no flattery, no exclamation marks.
- Never claim a referral, a previous conversation, or familiarity that does not exist.
- No salary or rate in a first email.
- Match the person's voice: if they gave writing samples or corrected a draft, carry those corrections into the next drafts and note them in preferences.md under "Language and tone".

## Variants: learning what works (optional)

Reply rates for cold outreach are low (often 2–8%), so guessing which pitch works is unreliable. If the person wants to learn, keep the email identical except for **one core argument paragraph**, with 2–3 variants (e.g. `skills`, `results`, `cost-saving`). Assign variants evenly or at random per company, never by hand to suit a company, and pass `--variant <name>` to `draft`. `stats` shows replies per variant. Treat differences as hints until each variant has at least 30 settled emails.

When the person changes a variant's wording, give it a new name (`results-v2`) so old and new results are not pooled.

## Template mode (for approval_mode = auto)

In auto mode the person approves the fixed parts once: subject per variant, the argument paragraphs, the closing paragraph and the signature. Store them in preferences.md under "## Approved template". Each scheduled run only writes the per-company hook (12–70 words, one or two sentences, no claims about the person) and assembles: greeting + hook + argument + close + signature. Anything else (a freely written email, a changed paragraph) goes back to `draft` for the person.

## The one follow-up

Sent `followup_days` after an unanswered first email, in the same thread (`replyThreadId` = the first email's thread id), without an attachment, identical for everyone so it does not bias variant results. Example:

> Hello Acme team,
>
> I wanted to check whether my email from 3 March about a data analyst internship reached you. If it is not the right time, a pointer to the person who handles data or analytics work would help a lot.
>
> Best regards,
> <signature>

Subject: `Re: <first subject>`. Save it with `draft --parent <first email id>`. A reply cancels any unsent follow-up.

## Before saving any draft, check

- Every fact about the person appears in profile.md.
- The hook fact appears on the company's own site (the brief has the source).
- The recipient address is the one from research, with its source page.
- Language, greeting and signature are right; no placeholders left.
