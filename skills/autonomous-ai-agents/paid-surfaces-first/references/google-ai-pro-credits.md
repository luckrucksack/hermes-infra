# Google AI Pro developer credits

## When to use

Load this when wiring a paid Gemini API key into a fleet provider or CLI, or when someone asks what Google AI Pro's credits do and when they expire. It is not for questions about the Gemini app plan's own limits.

Google AI Pro includes Google Developer Program premium: 10 USD a month in Google Cloud and GenAI credits. Claiming and spending:

1. Same account. Claim with the @gmail account that holds AI Pro. Google AI Studio has a "Claim monthly credits" action, and the Google Developer Program My Benefits page is the alternative.
2. Billing is required. Pick or create a Cloud project and a Gemini API key, then set up a Cloud Billing account. On a Prepay account the paid balance must be above zero, usually a minimum deposit, before promotional credits apply. Tick "Always use this billing account" so later credits apply automatically. Google draws promotional credits before your paid balance.
3. What it pays for. Eligible Cloud and Maps products including Gemini API, AI Studio, Vertex AI, Cloud Run, Firebase and Maps. It does not extend AI Studio subscription quota, and Antigravity or Deep Research agent features need a paid API key, which the credit can fund.
4. Expiry. Monthly credits expire 12 months after grant; unused credit does not roll past that.
5. Verify. Balance in AI Studio or Cloud Billing > Credits. There is no gcloud command for promotional balances; a BigQuery billing export is the programmatic route.

Pitfalls:

- Claiming on an account that does not hold AI Pro yields nothing; the credits belong to the Google Developer Program benefits on the account.
- A Prepay account at zero balance does not draw promotional credits until it is funded.
- A credit draw is not a subscription feature unlock: AI Pro app quota and the claimed Cloud credits are separate limits.
