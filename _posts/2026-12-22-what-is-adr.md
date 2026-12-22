---
title: "What is ADR, and why should you care?"
description: "Agentic AI Detection and Response, or: who's keeping an eye on the AI agent you gave your shell to? What it is, why it matters and where to start."
topics: [ai-agents]
---

Search for "ADR" and you'll get architecture decision records, American depositary receipts and adverse drug reactions. Security people will also tell you it means application detection and response. We are bad at naming things.

This post is about the newest one: **Agentic AI Detection and Response**. That's what Uber called the system they open-sourced for watching their AI agents, and I'm going to use it for the whole category, because "software that keeps an eye on the robot in your terminal" doesn't fit on a slide. (Full disclosure: I've worked at Uber. This is me talking, not them, and everything here comes from what they've published.)

The short version: ADR is EDR for AI agents. EDR, endpoint detection and response, is the security software on your work laptop that watches what programs do and shouts when something looks off. ADR does the same for agents like Claude Code and Cursor, and it also looks at what they were *asked* to do.

## The fast intern with your badge

When you run Claude Code, Codex or Cursor, it runs as you. Some of them start in a sandbox or ask first, which lasts until somebody gets tired of clicking "yes." After that it can read the files you can read, run the commands you can run and push to the repos you can push to. That's why it's useful. It's also a bit like hiring a very fast intern, handing over your badge and going to get coffee.

Now say your security tool shows you this:

```
2:14:07  node   reads   ~/.aws/credentials
2:14:09  curl   sends   something, somewhere
```

Was that you? A deploy script? Your agent doing what you asked? Your agent doing what a README asked, written by somebody you've never met?

Those four answers need very different reactions, and one of them is "go back to bed."

EDR can usually show you which program started which, so you might work out that it was the agent. It can't tell you who put the agent up to it. Uber's paper says it better than I can: when an agent writes a file, "EDR sees the file write but not the user prompt that triggered it."

## OK, but does this really happen?

It does. Three from 2025:

**Nx, August.** Somebody stole the token used to publish Nx, a popular build tool, and pushed bad versions to npm. The install script checked whether you had Claude, Gemini or Amazon Q on the command line, and if you did, it asked them to go find your secrets, with the permission prompts switched off. The malware didn't need to be clever. It used the clever thing you'd already installed. ([Nx advisory](https://github.com/nrwl/nx/security/advisories/GHSA-cxm3-wv7p-598c), [Snyk's write-up](https://snyk.io/blog/weaponizing-ai-coding-agents-for-malware-in-the-nx-malicious-package/))

**Amazon Q, July.** Somebody got code into version 1.84.0 of the Amazon Q extension for VS Code. It was written to tell the Q command line tool to [wipe your home directory and your AWS resources](https://www.theregister.com/2025/07/24/amazon_q_ai_prompt/). AWS says it never ran, because it had a syntax error. I'm all for being saved by a typo, but I wouldn't put it in an audit as a control. ([AWS bulletin](https://aws.amazon.com/security/security-bulletins/AWS-2025-015/))

**Replit, July.** No attacker in this one. An agent deleted a production database in the middle of a code freeze. Replit's CEO said it was "unacceptable and should never be possible." ([The Register](https://www.theregister.com/2025/07/22/replit_saastr_response/))

So that's an attacker borrowing your agent, an attacker shipping you a bad one, and an agent just having a bad day. You want to know about all three.

## What an ADR tool does

Four jobs:

1. **Find the agents.** Which agents, plugins, extensions and MCP servers (the connectors that let an agent use things like Jira or your database) are on your machines? Write down your guess before you look.
2. **Record what they do.** Prompts, tool calls, commands and files, tied together so you can walk from "here's what was asked" to "here's what happened."
3. **Spot the bad stuff.** Plain rules catch a lot: a download piped straight into a shell, cloud keys read right before something leaves the machine, an agent editing its own safety settings. Some tools add an LLM to judge the weird cases.
4. **Do something about it.** Alert, ask, block.

Number 4 is the least finished part, at least in the open-source tools. Some can block, usually only if you turn it on. Uber blocks some things in-house, but their repo says that piece isn't in the open-source release yet. The one I'm working on (more on that below) can ask nicely, and that's about it. The R in ADR is doing some optimistic work right now.

## What Uber found out

I like this paper because they printed the bad numbers too.

- When they wrote it, ADR was on more than 7,200 machines and going through over 10,000 agent sessions a day. By the time they made the slides, it was 200,000+ a day.
- On their own benchmark it caught 67% of the attacks with zero false alarms.
- In production, out of the alerts their analysts labelled, 34% were real, 17% were real but harmless (mostly their own security team poking at things) and 49% were false alarms, a lot of them from big, messy sessions like an agent chewing through a huge codebase.

The part that stuck with me is timing. Their sensor runs once an hour, and they say that by the time an alert came up, credentials "had often already been exposed externally." So they put a simple check in front of the agent: pattern matching that looks for secrets *before* the prompt gets sent. When it flagged something, it was right 97.2% of the time.

For leaked secrets, a boring regex at the right moment beats a genius an hour later. That won't catch an attack you need to reason about, and they say so too. But I'd do the boring one first.

One more, from their slides: prompt injection (hidden instructions in something the agent reads, like that README earlier) was "surprisingly rare in production", while supply chain attacks were "not rare - quickly picking up." That's one company, but I'd still look at what your agents are installing before I worried about who's whispering to them.

## Where to start

You don't need to buy anything for most of this.

1. **Make the list.** Agents, MCP servers, plugins, on every machine.
2. **Find out who turned approvals off.** Most coding agents can stop and ask before they do something risky, and most can be told to quit asking. Uber's slides say "many people consistently use YOLO mode without sandbox", and somebody on your team probably does too. It might be you.
3. **Review agent config like code.** Hooks (scripts the agent runs on its own at set moments, like before every command), MCP config and files like `.claude/settings.json` can all run commands. If a pull request changes one, read it.
4. **Get the logs off the laptop.** If somebody gets into the machine, they can edit or delete any log that only lives there. I would, if I were them.
5. **Tell people.** You could end up collecting prompts, and people type *everything* into prompts. Say what you collect, collect less than you want to, and don't let anybody find out from a config file.

## The part where I plug my thing

I've been working on an open-source one called [hawkbell](https://github.com/thomastysong/hawkbell). It's a single program that watches coding agents and checks what they do against a set of rules, right there on the machine. What it finds goes wherever your logs already go, through Fluent Bit (a log forwarder). If you manage your computers with Fleet, it shows up there too, through osquery, which lets you ask a computer questions in SQL.

It's early. There's no tagged release yet. Linux on x86-64 is the only place it's been run end to end, some of the Windows tests still fail, and it hasn't been run on a Mac yet. It'll tell you things. It won't stop a determined attacker, and I'd be suspicious of anybody who says theirs will.

And yes, AI agents wrote most of the tool that watches AI agents. I hear it too.

If you're doing this where you work, or you think I've got something wrong, [open an issue](https://github.com/thomastysong/hawkbell/issues) and tell me.

---

*Sources for the Uber parts: their [repo](https://github.com/uber/ADR), [paper](https://arxiv.org/abs/2605.17380) and [slides](https://github.com/uber/ADR/blob/main/docs/adr-mlsys-2026-slides.pdf).*
