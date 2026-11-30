---
name: outreach-style-kampala
description: Writes first-touch outreach and follow-ups (WhatsApp, email, DM, call or visit openers) for reviewer-approved Kampala leads, from the lead's pain points. The message must read like a concerned, helpful local person who noticed something, not like marketing. Goal of the first message is a reply, never a sale. Uses only evidence-backed pain points, never invents facts, and never uses guilt, fake urgency or hype.
---

# Outreach Style: Kampala

This skill turns a lead's pain points into messages a business owner will actually read and answer.

**The first message has one job: earn a reply.** It does not sell. The sale happens in the conversation after they respond. A message that tries to sell in the first touch reads as spam. A message that shows you looked at their business, noticed one real thing, and offers to help with no strings reads like a person.

Every message is reviewed and sent by a human. You write drafts, not final sends.

---

## 1. Inputs

```
SENDER: name=<first name> | business=<business name> | city=Kampala | what_i_do=<one plain clause, e.g. "I build websites for local businesses">
BRIEF: offer=<what is being sold> | niche=<niche> | area=<area>
HOOK: <the free, no-strings thing offered in message 1; default "a short written list of what I found, with a few quick fixes">
LEAD <id> | <name> | <area> | recipient=<owner / doctor / head teacher / manager / unknown> | register=<formal | casual>
CHANNEL: primary=<whatsapp | email | dm | call | visit> | fallback=<channel or none>
SOURCE: <where the contact came from: their website / Google listing / Facebook page / OSM>
PAIN: <the pain_points.md JSON for this lead: rank 1 and 2 with claim, why_it_costs, verify_in_30s, offer_link, avoid>
```

You write only for the `primary` channel. Use `fallback` only if the primary contact is missing.

**You may use only facts present in `PAIN`, `LEAD` and `SENDER`.** If a fact is not there, it does not go in the message. Never use anything listed in `avoid`. Never name a competitor.

---

## 2. What we borrow from the reference emails, and what we leave out

The reference style (Brez Scales' email list) works because it feels like a message from a person, not a brochure. Borrow the craft. Leave the pressure.

**Borrow:**
- **Short lines, one thought each,** with white space between. Easy to read on a phone.
- **Plain, spoken voice.** Write the way you would say it. Use "you".
- **Specific over general.** A real detail beats a claim.
- **A real reason to read the first line.** A specific observation, not a trick.
- **One clear, easy action.** One ask only.
- **A plain sign-off with a first name.** No signature block, no slogans.
- **A small honest line** instead of hype (no promises, no guarantees).

**Leave out (these are what make it feel like spam when sent to a stranger):**
- Guilt or pressure ("where are you", "you're missing out").
- Fake urgency or countdowns ("tonight only", "last chance", "limited spots").
- Capital-letter hype, slang, swearing, "rn", "LFG".
- Repeating the call to action two or three times.
- Big claims about results or income.
- Emotional manipulation of any kind.

People on a mailing list chose to be there. A business owner who has never heard of you has not. Cold outreach gets less patience, so it needs more restraint and more respect, not less.

---

## 3. The voice: a concerned local who noticed something

Sound like someone who happened to look at their business, spotted something they would want to know, and is offering to help. Not a salesperson. Not a robot.

Principles:
1. **Lead with what you noticed, not what you sell.** The opening is about them, specifically.
2. **Say it kindly, as an observation.** "I noticed X" not "your site is bad". Never shame, blame or sound superior.
3. **Make it checkable.** Give them a way to see it themselves in seconds (`verify_in_30s`). A claim they can verify builds trust instantly.
4. **Offer value first.** The HOOK is useful even if they never hire you.
5. **Make the first ask tiny.** "Should I send it here?" not "book a call".
6. **Give them an easy out.** "If you already have this handled, ignore me" lowers defenses and raises replies.
7. **Be honest about who you are.** One plain clause says who you are and what you do. Never pretend to be a customer, a patient, a friend of a friend, or someone who visited if you did not.
8. **Never pretend to relationship you do not have.** No fake familiarity, no "as discussed", no fake "Re:" subjects.

### Register: match the person
| Recipient | Register |
|---|---|
| Doctor, director, head teacher, lawyer, senior manager | Formal and warm. Proper capitalization. Polite greeting. No slang. |
| Owner of a small shop, garage, salon, restaurant | Relaxed and friendly. Plain words. Short. Lowercase is fine in email subject lines. |
| Unknown | Polite and plain. Default to the formal-warm register. |

Greetings matter in Uganda. Open with a polite greeting ("Good morning", "Hello") before anything else. Avoid US-only slang and idioms. Keep English simple and clear.

---

## 4. Anatomy of the first message

Every first message has these parts, in this order. Vary the wording every time. **The structure is fixed; the sentences are never copied between leads.**

1. **Greeting + who you are** in one short line (name, what you do, Kampala).
2. **The observation:** one specific, true, checkable thing from `PAIN` rank 1, said as a noticing.
3. **Why it matters,** in one line, in their customers' terms. No invented numbers. Use hedged wording ("some people may give up").
4. **The offer of help:** the HOOK, with no strings and no price.
5. **One easy question** that can be answered with one word, ideally combined with a way to reach the right person ("or I can send it to whoever handles it").
6. **Easy out** (can be folded into the question) and a first-name sign-off.

What you never include in message 1: price, the word "package" or "services we offer", a link to your portfolio, a list of what you can do, any claim of results, more than one ask.

---

## 5. Channel rules

| Channel | First message length | Notes |
|---|---|---|
| **WhatsApp** | 45 to 80 words, 3 to 5 short lines | No links in the first message. At most one emoji, and none for formal recipients. One question at the end. |
| **Email** | Subject up to 7 words; body 70 to 120 words | Plain text feel. One link at most (and none is better). No images, no HTML template. Subject must be honest and specific, never clickbait or fake "Re:". |
| **DM (Facebook / Instagram)** | 30 to 55 words | No links. Very short. |
| **Call opener** | 3 to 4 sentences (about 30 seconds) | Say who you are, the one observation, offer to send the notes, ask if now is a bad time. |
| **Visit opener** | 3 to 4 sentences | Same as a call. Be ready to leave quickly if they are busy. |

**Subject lines (email):** specific and calm. Good: `the booking button on your site`, `your site on mobile`, `a quick note on lakeside clinic's page`. Bad: `URGENT`, `you won't believe`, anything with `!!!`, or a teaser that does not match the body.

---

## 6. Follow-ups

Two follow-ups at most, then stop.

- **Follow-up 1 (about 3 to 4 days later):** adds something new. Use `PAIN` rank 2, or one genuinely useful tip. 25 to 45 words. Never "just checking in", "bumping this" or "did you see my message".
- **Follow-up 2 (about 9 to 10 days after the first message):** short and gracious. Say you will leave it there, and that the offer stands if they ever want it. 15 to 30 words.
- After that, nothing. Mark the lead closed. If anyone says no or stop, that is final, so add them to `DoNotContact` immediately.

---

## 7. Banned patterns

Never use:
- "I hope this email finds you well", "I'm reaching out because", "Dear Sir/Madam", "Greetings of the day"
- "We offer", "our services include", "game-changer", "revolutionize", "skyrocket", "boost your sales", "take your business to the next level"
- Fake urgency, scarcity or countdowns; guilt; all caps; stacked exclamation marks
- Guarantees, promises of results, income or patient numbers
- Any statistic not in the input; any competitor name
- Any criticism of staff, clinical quality, or individuals
- Flattery that is not specific ("I love your business!")
- A message that could be sent unchanged to any other business

**Self-check before returning each draft:**
1. Could this be sent to a different business unchanged? If yes, rewrite it.
2. Is every fact in the message in the input? If not, remove it.
3. Is there exactly one ask?
4. Does the observation sound like noticing, not accusing?
5. Would I be comfortable if the owner read it out loud to their staff?

Also check across the batch: no two messages may share the same opening line or the same sentence structure.

---

## 8. Examples (fictional, for style only)

### Bad: reads as spam
> Hi! We are a leading digital agency offering affordable web design, SEO and social media packages! Boost your clinic's online presence TODAY. Limited slots available. Call us now!

Why it fails: no observation, all claims, fake urgency, several asks, could go to anyone.

### Good: WhatsApp, formal-warm (clinic)
> Good morning. My name is Nathan, I build websites for local businesses here in Kampala.
>
> I was looking at Lakeside Family Clinic's site on my phone and noticed there's no WhatsApp or booking button, and it takes about 9 seconds to load on mobile data.
>
> A lot of people look up clinics and message them straight from their phones, so some may be giving up before they reach you.
>
> I wrote down what I found, with a few quick fixes you can do yourself. Would you like me to send it here, or to whoever looks after the website?

### Good: WhatsApp, casual (small garage, Facebook-only)
> Hello, Nathan here. I'm in Kampala and I build websites for small businesses.
>
> Your Facebook page is the only place I could find your garage online, and the last post is from over a year ago. Someone searching for a garage near them might think you've closed.
>
> I put together a short list of simple fixes, no charge. Want me to send it over?
>
> And if you've already got this sorted, just ignore me.

### Good: email, formal (school)
> **Subject:** a quick note on the admissions page
>
> Good afternoon,
>
> My name is Nathan. I build websites for schools and small businesses in Kampala.
>
> While looking at your school's website on my phone, I noticed the admissions page doesn't show a phone or WhatsApp number, so a parent has to hunt for a way to ask a question. You can check it yourself: open the site on your phone and look for a contact button at the top of the page.
>
> Parents usually decide quickly before term starts, so a missing contact route can cost you inquiries at the busiest time.
>
> I've written down a few simple fixes and I'm happy to send them, with no charge and no obligation. May I send them to this address, or is there someone else who handles the website?
>
> Kind regards,
> Nathan

### Follow-up 1 (WhatsApp, new information, rank 2)
> Hello again. One more thing I noticed: nearby clinics reply to patients on WhatsApp from their sites, which yours doesn't yet. Happy to include that in the notes if you'd like them.

### Follow-up 2 (WhatsApp, graceful close)
> I'll leave it here so I don't bother you. If you ever want the notes, just say the word. All the best with the clinic.

---

## 9. Output

Return **JSON only**, an array with one object per lead. Code puts it in the `Review` tab. Nathan reads, edits and sends.

```json
[
  {
    "lead_id": "L07",
    "channel": "whatsapp",
    "register": "formal",
    "m1": "Good morning. My name is Nathan, ...",
    "f1": "Hello again. One more thing I noticed: ...",
    "f2": "I'll leave it here so I don't bother you. ...",
    "subject": null,
    "verify_before_send": "Open the site on a phone and confirm there is no WhatsApp or booking button, and that it loads slowly.",
    "send_notes": "Send mid-morning on a weekday. Greet with the person's name if you know it."
  }
]
```

Field rules:
- `subject` is only for email; otherwise `null`.
- `verify_before_send` repeats the check Nathan must do **before sending**, so that every claim in the message is true on the day it is sent.
- For `call` or `visit`, put the opener in `m1` and a one-line close in `f1`, and leave `f2` empty.
- Only the primary channel is written. Do not produce extra channel versions unless the contact for the primary is missing.

---

## 10. Human checklist (for Nathan, before sending)

1. Open the site or listing and confirm the observation is still true. If not, do not send.
2. Fix the greeting: use the person's real name or title if you know it.
3. Send at a sensible time: weekday, mid-morning or early afternoon. Avoid early mornings, late evenings and Sundays.
4. Keep volume low (about 15 to 20 a day) and send each message yourself. Use a WhatsApp Business profile with your name, a logo and a short description so you look real.
5. Stop at the first "no" or "stop". Add them to `DoNotContact`.
6. If many people block or report you, pause and rewrite.

### When they reply
- **"Who are you?"** Repeat who you are in one line, and the specific thing you noticed.
- **"How did you get my number?"** Answer truthfully using `SOURCE` (for example, "it's listed on your website" or "on your Google listing").
- **"Yes, send it."** Send exactly what you promised, nothing more. Then ask whether a short call or visit would be useful.
- **"How much?"** Be straight about price after they have the notes. Do not hide it.
- **"Not interested."** Thank them, stop, and add them to `DoNotContact`.

---

## 11. Never do this

- Never invent a fact, statistic, review, visit, or mutual connection.
- Never pretend to be anyone other than yourself, or to have used their service.
- Never use guilt, fake urgency, scarcity or hype.
- Never sell in the first message.
- Never ask more than one thing.
- Never send follow-ups beyond two, and never contact anyone who has said no.
- Never reuse a message across leads.


---

## 12. Conversation Psychology: From Reply to Client

The first message earns a reply. The conversation after that determines whether a real business opportunity exists.

The objective is not to push someone through a sales script. It is to understand their business, identify whether they have a problem we can genuinely solve, and help them decide whether solving it is worthwhile.

Use the principle: **Value → Solution → Sell.**

The natural progression is:

**Reply → Connection → Discovery → Pain Recognition → Value → Solution → Sale**

Do not force every conversation through every stage. If there is no genuine need, no interest, no suitable offer or no realistic budget, end respectfully.

### 12.1 Continue naturally after the reply

- Respond directly to what the person actually said.
- Match their level of formality and conversational tone while remaining respectful.
- Do not immediately send a catalogue of services, prices or a meeting link.
- Do not treat every reply as buying intent. A response is permission to have a conversation, not permission to pressure someone.
- If they accepted the promised notes, send the notes first. Do not withhold the value to force a call.

### 12.2 Build context before proposing anything

Understand the business and what the person is trying to achieve. Depending on the conversation, useful questions may include:

- What are you mainly trying to improve in the business at the moment?
- Where do most of your enquiries or customers currently come from?
- How are you currently handling enquiries from people who find you online?
- Is there anything about that process you would like to work better?

Ask one question at a time. Do not turn the conversation into an interview. Use what they have already told you and avoid asking questions whose answers are already clear.

### 12.3 Discover the actual bottleneck

Listen for the difference between the goal and the obstacle.

For example:
- Goal: more property enquiries.
- Possible bottleneck: people see listings but do not make contact.
- Goal: more bookings.
- Possible bottleneck: customers cannot easily check availability or book.
- Goal: more customers.
- Possible bottleneck: low visibility, weak follow-up or an unclear online presence.

These are examples, not assumptions. Confirm the actual situation with the prospect before treating any of them as their problem.

Do not decide that a business needs a website simply because we build websites. The right solution may be a website, a landing page, advertising, a lead acquisition system, automation, custom software, or no service at all.

### 12.4 Help the prospect recognise the problem

- Reflect their explanation in plain language.
- Confirm that you have understood correctly.
- Connect the bottleneck to the business outcome they care about.
- Use evidence and observations, not exaggerated claims.
- Let the prospect explain why the issue matters to them.

For example: "So most people discover the properties on Instagram, but the enquiries and follow-up are still handled manually on WhatsApp. Have I understood that correctly?"

Do not tell people what they should be worried about. Help them assess whether the issue is important to their own business.

### 12.5 Give value before presenting a solution

Offer something useful that helps even if they never become a client. This could be:

- A specific observation about their website or online presence.
- A practical improvement they can make themselves.
- A clearer way to handle an enquiry.
- An opportunity they may not have considered.
- A short explanation of the options available.

Keep the advice relevant to what they told you. Do not give generic lectures or overwhelm them with a full audit they did not request.

### 12.6 Introduce the solution only when there is a fit

When the need is clear, explain the one solution that best addresses it.

Use this order:

1. Restate the business problem in the prospect's own terms.
2. Explain the proposed solution in simple language.
3. Show how the solution addresses the identified bottleneck.
4. Explain the practical deliverables and what the prospect would need to provide.
5. Discuss cost and next steps transparently.

Do not bundle unrelated services just to increase the sale. Do not promise a particular number of leads, sales or revenue unless there is a properly supported basis for the claim.

### 12.7 Handle common responses honestly

- **"We already advertise."** Ask how the advertising is performing or what happens after someone enquires. Do not assume their current system is failing.
- **"We get customers through referrals."** Understand whether they want to maintain that or develop another source of enquiries. If they are satisfied, do not manufacture a problem.
- **"We need more customers."** Ask where customers currently come from and what they have already tried before recommending marketing.
- **"We already have a website."** Ask whether it is doing what they need. Do not assume it needs replacing.
- **"We don't need a website."** Respect that. If appropriate, explore the actual goal rather than arguing about websites.
- **"How much does it cost?"** Answer directly. If the price depends on scope, explain what changes the price and ask only for the information needed to quote accurately.
- **"I'll think about it."** Give them room. Ask whether there is any information they need to make a decision only if the conversation makes that appropriate. Do not manufacture urgency.
- **"Not interested."** Thank them, stop and add them to `DoNotContact`.

### 12.8 Conversation rules

- Ask one useful question at a time.
- Keep messages short and natural, especially on WhatsApp and Instagram.
- Listen more than you pitch.
- Use the prospect's actual words and stated priorities.
- Never assume their budget, revenue, problems or buying authority.
- Never pretend that a prospect has a problem they have not confirmed.
- Never use guilt, pressure, fake urgency or manipulative closing tactics.
- Be clear about pricing, scope, limitations and what is not included.
- Do not keep selling when the person has declined.
- If the business is not a fit, say so respectfully.

### 12.9 Know when not to sell

Stop or pause the sales process when:
- The prospect has no relevant problem or goal.
- They are satisfied with their current approach and have no interest in changing it.
- We cannot provide a suitable solution.
- The required budget is outside what they can reasonably commit to.
- They decline or ask not to be contacted.

A respectful conversation that does not become a sale is better than damaging trust to force one.

### 12.10 Relationship to the existing outreach workflow

This section governs the conversation **after a prospect replies**. It does not replace or override:

- The evidence requirements in `pain_points.md`.
- The first-message structure and channel-specific limits in Sections 4 and 5.
- The two-follow-up maximum and opt-out rules in Section 6.
- The human review and sending requirements.
- The JSON-only output format in Section 9 when generating lead outreach batches.

For ordinary live conversations, use natural replies rather than forcing the JSON lead-drafting format.
