---
title: "What is ADR, and why should you care?"
description: "Agentic AI Detection and Response, or: who's keeping an eye on the AI agent you gave your shell to? What it is, why it matters and where to start."
topics: [ai-agents]
---

Search for "ADR" and you'll get architecture decision records, American depositary receipts and adverse drug reactions. Even in security it's already taken, by application detection and response. We are bad at naming things.

This one is **Agentic AI Detection and Response**. EDR (endpoint detection and response) is the security software on your work laptop that watches what programs do and shouts when something looks off. ADR does that for AI agents like Claude Code and Cursor, and it also looks at what they were *asked* to do.

{% include fig/adr-sees.html %}

## The fast intern with your badge

A coding agent runs as you. It can read the files you can read, run what you can run and push where you can push. That's why it's useful. It's also a bit like hiring a very fast intern, handing over your badge and going to get coffee.

Now say your security tool wakes you up with this:

```
2:14:07  node   reads   ~/.aws/credentials
2:14:09  curl   sends   something, somewhere
```

Who did it?

{% include fig/adr-who.html %}

EDR can usually tell you which program started which, so you might work out that it was the agent. It can't tell you who put the agent up to it.

## OK, but does this really happen?

It does. Three from 2025:

{% include fig/adr-real.html %}

A typo saved the Amazon Q users. I wouldn't count on the next attacker making one.

## What an ADR tool does

{% include fig/adr-jobs.html %}

Plain rules catch a lot of the bad stuff: a download piped straight into a shell, cloud keys read right before something leaves the machine, an agent editing its own safety settings. You don't need another AI for that, though some tools add one for the weird cases.

"Act" is the least finished part, at least in the open-source tools. Some can block, usually only if you turn it on. The R in ADR is doing some optimistic work right now.

## Boring and early beats clever and late

If a secret leaves your machine at 2:14, an alert at 3:14 is a history lesson.

{% include fig/adr-timing.html %}

A simple check will miss the sneaky attacks. I'd still build that one first.

## Where to start

You don't need to buy anything for most of this.

1. **Make a list.** Agents, plugins and MCP servers (the connectors that let an agent use things like Jira or your database), on every machine. Write down your guess before you look.
2. **Find out who turned approvals off.** Most agents can stop and ask first. Most can be told to quit asking. It might be you.
3. **Review agent config like code.** Files like `.claude/settings.json` can run commands. If a pull request changes one, read it.
4. **Get the logs off the laptop.** Anybody who gets in can delete a log that only lives there. I would, if I were them.
5. **Tell people.** People type *everything* into prompts. Say what you collect, and collect less than you want to.

## The part where I plug my thing

I've been working on an open-source one called [hawkbell](https://github.com/thomastysong/hawkbell). It watches coding agents, checks what they do against a set of rules right there on the machine, and sends what it finds wherever your logs already go.

It's early. There's no release yet, Linux is the only place it's been run end to end, and it's better at telling you things than stopping them. And yes, AI agents wrote most of the tool that watches AI agents. I hear it too.

If you think I've got something wrong, [open an issue](https://github.com/thomastysong/hawkbell/issues) and tell me.
