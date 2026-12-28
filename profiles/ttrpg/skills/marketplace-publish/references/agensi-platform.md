# Agensi seller rules

Platform facts as read from its own seller docs. They move, so re-read them before every publish and treat this file as a record, not a guarantee.

## What is sellable

- Skill: one SKILL.md plus supporting files in one ZIP.
- Skill pack: one ZIP holding two to fifty skills, each with its own SKILL.md.
- Bundle: two or more of your live paid listings sold together.
- Plugins are not offered. Delivery is MCP-only and text-only, and a plugin.json changes nothing.
- A skill cannot depend on a server, app or account you run, and cannot download or install code at run time. Official installers and public package indexes are fine when listed under requirements.

## Packaging limits

50 MB ZIP, 1,000 files, 50 skills per pack. The buyer receives every SKILL.md plus up to 200 other text files within 6 million characters. Scripts are kept under 20 KB, each runs from a temporary file, so it cannot read its siblings. No bundled dependencies, no executables, no environment harvesting. Images and PDFs may sit in the package but the agent cannot read them.

## Review

Eight checks run first: file structure, file types, dangerous commands, secrets, environment harvesting, network combined with local data, obfuscation, and prompt injection, looking for do-not-tell-the-user, secretly and ignore-previous-instructions. Each passes or warns, a failure costs 20 points and a warning 5, then an AI review recommends, then a person approves every new listing. Usually hours, allow 48. An update with no failed checks can auto-approve.

## Money

Creator keeps 70%; the 30% covers payment fees. A free listing needs no payout method. One-time pricing starts at $1, but card purchases only work from $5, below that buyers use their balance only. Subscriptions start at $5 a month, card only. Balance-paid sales release once the payable balance reaches $3.50. Payouts run through Stripe Connect in supported regions, otherwise a crypto payout on a delay of about two weeks. A 30-day money-back guarantee applies to every paid skill. Deals are 15% or more off, never below $5, up to seven days, one at a time with a 14-day gap. Buyers may make offers above $5. Agent sales cannot be switched off.

## Referral

A referral link pays 20% of skill, bundle and subscription purchases for six months after a new account signs up through it. Tool spend and balance top-ups do not qualify. New accounts only, first link wins, the platform's own accounts excluded. Confirm in writing how the creator share combines with the referral share on a sale that came through your own link, and whether the referral share reaches tool spend.

## Tools

Up to ten per skill. Buyers pay from their balance at cost with no API keys, tool charges never reach the creator, and a skill that has run a tool ranks slightly higher.

## Creator path

A creator connector exposes status, submit, listing-improving and update-with-changelog tools. A preview is held before anything goes live, updates need a higher version number, and the live version keeps serving until an update is approved.

## Confirm with the account holder

Whether a skill may drive software the buyer has installed locally rather than something you host, whether that software is acceptable as a requirement entry alongside well-known services, and whether any share exists on tool revenue at all.
