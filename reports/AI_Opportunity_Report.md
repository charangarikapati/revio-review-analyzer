---
title: "AI Opportunity Report: Cynbit Technologies"
subtitle: "AI/ML Engineer Intern assessment submission"
---

**Garikapati Charandeep** | +91 80748 22651 | charandeepgarikapati@gmail.com

## 1. Summary
Cynbit is a Jaipur company that sells AI automation and software services and runs three own products: Cynbit Studio, TenantEase and Revio. Each product already promises AI, but the public pages describe features, not depth. I looked at where AI would add the most value for the least risk and picked **Revio**, the AI reputation hub: turning raw customer reviews into aspect-level sentiment, a crisis flag and a safe draft reply. I built a working proof of concept for it. On a small hand-labelled set it gets about 80% overall sentiment accuracy on unseen reviews and flags legal, health and viral-risk reviews reliably on obvious cases.

## 2. Company and market snapshot
Source: cynbit.in, /services, /products, /bitelevate (read directly).

- **Services:** AI automation (agents, LLM document handling, voice agents), custom full-stack and cloud work, digital marketing and CRM automation.
- **Products:** Cynbit Studio (coding and career platform with AI missions and mock interviews), TenantEase (property and tenant management), Revio (review sync, AI replies, sentiment, crisis detection, multi-location dashboard, admin/manager/advisor roles).
- **Customers named on the site:** small brands in retail, food, health and marketing. These businesses depend on online reviews.
- **BitElevate:** a 60-day remote internship with daily senior PR reviews.
- Marketing claims (subscriber counts, efficiency figures, certifications) are unverified and I did not rely on them.

## 3. Opportunity long list
1. Revio: aspect-level review triage and safe auto-reply.
2. Studio and BitElevate: AI first-pass pull request review against a rubric, so seniors only handle exceptions.
3. TenantEase: late-payment risk scoring and personalised reminders.
4. Lead qualification agent for the services business (score inbound enquiries, draft first reply).
5. SEO content assistant for the marketing arm (briefs and drafts with human edit).
6. Voice agent for first-line client enquiries.
7. Studio: skill-gap radar from code submissions and interview transcripts.

## 4. Scoring (1 to 5, higher is better; my judgement, not measured)
| Opportunity | Impact | Feasibility in a week | Data availability | Low risk | Time to value | Total |
|---|---|---|---|---|---|---|
| 1 Revio triage and reply | 5 | 5 | 4 | 3 | 5 | **22** |
| 2 PR first-pass review | 4 | 4 | 4 | 4 | 3 | 19 |
| 3 TenantEase payment risk | 3 | 3 | 2 | 3 | 3 | 14 |
| 4 Lead qualification | 4 | 4 | 3 | 4 | 4 | 19 |
| 5 SEO content | 3 | 4 | 4 | 3 | 4 | 18 |
| 6 Voice enquiry agent | 3 | 2 | 2 | 2 | 2 | 11 |
| 7 Skill-gap radar | 3 | 3 | 3 | 4 | 3 | 16 |

Revio wins because it is a live product with a clear promise, needs no private data to prototype, and every client with a public listing has the problem. Opportunity 2 is the strongest second pick because BitElevate's human review does not scale with cohort size.

## 5. Chosen opportunity in depth: Revio
- **User:** a location manager or brand owner who gets dozens of reviews a week across Google and social, and an admin who needs to know about trouble early.
- **Pain:** replies are slow and inconsistent, a serious complaint (food safety, legal threat) can sit unread, and one bad reply can make it worse.
- **Proposed feature:** (a) aspect sentiment (service, staff, price, cleanliness, quality, wait time), (b) a crisis flag for legal, health and safety, viral and harassment signals, routed to a human, (c) a draft reply in brand voice that cannot promise refunds, admit liability or blame the customer.
- **Success metrics:** share of reviews triaged correctly (measured against labelled data), time from crisis review to human eyes, reply drafts accepted without edits, manager hours saved per location per week.
- **What I built:** a Streamlit demo (CSV upload, review inbox with "needs human" badge, crisis queue, branch view, evaluation tab) and an evaluation script. Results are in the Technical Approach Report. In short: dev set 96% overall sentiment accuracy (tuned on, so optimistic), holdout of 20 unseen reviews 80%, crisis flags 4 of 4 on the holdout, and 20 of 20 deliberately unsafe replies blocked.

## 6. Risks and ethics
- **Harmful replies:** a draft that promises money or admits fault creates legal exposure. Mitigation: rule filter after any generated reply, and crisis reviews always go to a human.
- **Wrong flags:** false negatives on a crisis are the costly error, so recall matters more than precision for that flag. My crisis test sets are small, so this must be re-measured on real data.
- **Bias and language:** rules and English-only lexicons will miss Hinglish and regional languages. Needs multilingual evaluation before pilot.
- **Privacy:** reviews can contain names and health details. Store minimum data, per-client isolation, no training on client data without consent.
- **Vendor lock-in and cost:** keep the model behind one interface, cache repeated calls, keep the rule baseline as a fallback.
- **Platform terms:** auto-posting replies must respect each review platform's rules. Drafts first, humans approve.

## 7. Roadmap
- **Week 1:** this PoC, plus 200 to 300 real reviews labelled with a pilot client's consent.
- **Month 1:** pilot with 2 clients, LLM backend compared against the rules on the same labelled set, human approval flow in the dashboard.
- **Month 3:** integrate into Revio's role hierarchy (advisor drafts, manager approves, admin sees crisis queue), alerting, monthly accuracy report.

## 8. Assumptions and what I could not verify
- I only used public pages. I do not know Revio's actual current model, data volumes or client reviews.
- The scoring table is my judgement.
- The PoC data is synthetic or hand-written by me. Numbers show the approach works on clear cases, not production accuracy.
- The LLM backend is wired in but I did not run it (no API key used), so no LLM metrics are claimed.
