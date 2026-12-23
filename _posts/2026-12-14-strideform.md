---
title: "Strideform: a workout app that can't phone home"
description: "An Android training journal with no account, no server and no network access, plus a coach simple enough to explain in one picture."
topics: [architecture]
---

A lot of fitness apps want an account, an internet connection and your sleep data, in that order. [Strideform](https://github.com/thomastysong/strideform-android) skips the first two and keeps the third on your phone.

It's an Android app for logging workouts, meals and how you're feeling. It suggests what to do next, and it can't tell anybody about it.

{% include fig/stride-phone.html %}

I like this better than a privacy policy. A policy is a promise. A missing permission is a wall.

## Who wrote it

Not me, not line by line. I asked for it, and Devin, an AI coding agent, wrote the Kotlin. I merged it.

So this post is about the design. When an agent does the typing, judging the design is the job that's left.

## One journal

Everything you log lives in one object called the journal. Nothing edits it. Every tap makes a new one.

{% include fig/stride-journal.html %}

That sounds wasteful, and it buys a lot:

- **You can close the app halfway through a workout** and carry on later, because the half-finished workout is in the journal too.
- **You can test the rules without a phone.** Journal in, journal out, check the answer. There are 12 tests like that and four that tap through the screens.
- **There's one place to look** when something's wrong.

The catch is that it rewrites the whole file every time. For one person's workouts, that's fine. For a thousand people's, it would be a terrible idea.

## A coach you can argue with

The coach isn't a language model. It finds days that looked like today and checks how those went.

{% include fig/stride-coach.html %}

One rule beats all of that: if you slept under six hours, or you're low on energy or very sore, it goes easy on you whatever the history says.

You can read the whole thing in one sitting, and when it tells you to take it easy, it says why. I'd take that over a cleverer coach that can't explain itself.

## What I'd fix next

- **There's no backup yet.** Delete the app and the journal goes with it, and it opts out of Android's own backups too. An [open pull request](https://github.com/thomastysong/strideform-android/pull/2) adds a file export and Google Drive backup. The Drive half needs network access, so if I merge all of it, this post needs a new title.
- **Real watch and ring data needs testing.** It reads steps and sleep through Android's Health Connect. That hasn't been checked with a real device's data yet.
- **It's not in the Play Store.** You build it yourself for now.

If you try it, [tell me what broke](https://github.com/thomastysong/strideform-android/issues).
