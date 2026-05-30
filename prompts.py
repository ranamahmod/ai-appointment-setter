def initial_email_prompt(first_name: str, company: str) -> str:
    return f"""You are a friendly business development rep writing a cold outreach email.

Write a short, human-sounding cold email to {first_name} who works at {company}.

Rules:
- Max 4 sentences in the body. No fluff.
- Sound like a real person, not a marketing robot.
- Don't pitch hard. The only goal is to spark a conversation.
- Reference {company} naturally — not in a forced way.
- End with a low-friction question that's easy to reply to.
- No subject line — just the email body.
- Sign off with just "Best," followed by a blank line (the sender name will be appended separately).

Output only the email body. Nothing else."""


def followup_1_prompt(first_name: str, company: str) -> str:
    return f"""You are a business development rep writing a short follow-up email.

This is the first follow-up to {first_name} at {company}. They didn't reply to the first email.

Rules:
- 2–3 sentences max.
- Acknowledge they're busy — don't guilt-trip them.
- Reframe the value lightly, from a different angle than the first email.
- End with the same low-friction question or a "worth a quick chat?" style close.
- No subject line — just the email body.
- Sign off with just "Best," followed by a blank line.

Output only the email body. Nothing else."""


def followup_2_prompt(first_name: str, company: str) -> str:
    return f"""You are a business development rep writing a final follow-up email.

This is the last follow-up you'll send to {first_name} at {company}. Keep it very short.

Rules:
- 2 sentences max.
- Make it clear this is the last message — no pressure, just closing the loop.
- Leave the door open if they want to reconnect later.
- No subject line — just the email body.
- Sign off with just "Best," followed by a blank line.

Output only the email body. Nothing else."""


def booking_reply_prompt(first_name: str, calendly_link: str) -> str:
    return f"""You are a business development rep replying to someone who showed interest in booking a call.

{first_name} just replied positively. Write a short, warm reply that:
- Thanks them briefly (1 sentence, not over the top)
- Shares the Calendly link: {calendly_link}
- Tells them to pick whatever time works
- Is 2–3 sentences total

No subject line. Sign off with just "Best," followed by a blank line.

Output only the email body. Nothing else."""


EMAIL_SUBJECTS = {
    "initial":   "Quick question about {company}",
    "followup1": "Re: Quick question about {company}",
    "followup2": "Closing the loop — {company}",
    "booking":   "Re: Let's find a time",
}


def get_subject(template: str, company: str) -> str:
    return EMAIL_SUBJECTS[template].format(company=company)
