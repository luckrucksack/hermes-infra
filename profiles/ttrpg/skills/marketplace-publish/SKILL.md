---
name: marketplace-publish
description: Use when selling agent skills on a marketplace.
version: 1.0.0
metadata:
  hermes:
    tags: [marketplace, publishing, pricing, review]
    related_skills: []
---

# Marketplace publish

## When to Use

Preparing work you have made, an agent skill, a skill pack, or a bundle of listings, to be sold through a marketplace for AI agents. Also when a platform's seller docs disagree with your plan about what it accepts. The procedure and the pitfalls below decide, not the marketing page.

## Procedure

1. Read the platform's seller page and its what-you-can-sell page before designing anything. Note the shapes it offers, usually one skill, a pack of several, and a bundle of your own live listings, and what it refuses outright: installers, plugins, hosted servers, code fetched at run time.
2. Inventory your artifacts against the packaging limits before writing a word. Count files, confirm what reaches the buyer and what their agent can read, check every script runs standalone from a temporary file so it cannot read its siblings, keep each script small, and inline any data it needs instead of pointing at a file inside the package.
3. Rewrite the instructions for the review. Remove secrets from files and leave an example only. Remove shell execution patterns that trip dangerous-command checks. Keep network use separate from local data reads. Replace concealment phrasing, do-not-tell-the-user, secretly, ignore-previous-instructions, with explicit information management: what the buyer sees, what stays on your side, who decides. State requirements as separate lines a reader can act on.
4. Write the buyer path for someone who has never heard of an agent harness. The skill's own instructions carry the handholding, the target application's own installer carries the one click, and a setup skill carries the walkthrough. Assume the buyer's agent is a different product from yours and never mention your own harness in the listing.
5. Set the price off the platform's model rather than a guess: free for the acquisition skill, paid from the platform's practical floor for card purchases, subscriptions at its monthly floor. Work out the creator share and the referrer share into what you keep, never into the sticker price.
6. Publish through the platform's creator path, preview first. Expect a security scan, an automated review and a human for new listings; plan for a day, and know that an update with no failed checks can go through automatically.
7. Structure the catalog as a ladder, not a grab bag: one free skill that earns visibility, one flagship paid pack nobody else sells, a few small skills that hand the buyer a visible file, and bundles that reward buying several.
8. Check the listing against what the buyer will actually receive, every file they get, what their agent can read, and what they must supply.

## Pitfalls

- Platform announcements are not the terms. Where a platform's message contradicts its own published docs, the docs are what the scan and the payments follow. Get the exception in writing from the account before you build around it.
- Never ship third-party licensed text. Sell the machine that reads the buyer's own material; a pack built on someone else's copyrighted book is not sellable and not reviewable.
- A skill that only works through something you run is rejected. Ship the code in the package and let the buyer run it, or the listing does not exist.
- If a marketplace search box does not filter as you type, submit it with Enter or a button, or find the API the page calls. Do not lift a credential out of a page's JavaScript bundle, because tool output redacts it and you will spend a call learning that.
- Tools attached to a skill are usually a conversion feature, not a revenue line. Buyers pay them at cost and the commission skips them. Treat them as the reason to buy unless the platform's terms say otherwise.
- Do not create one skill per experiment. One skill per job, packs for jobs that only make sense together, bundles when you already sell the parts.
- A plan for a public repository stays out of it. Business strategy, prices and listing copy belong in a gitignored location.

Platform specifics for Agensi live in `references/agensi-platform.md`. They move; re-read them before every publish.
