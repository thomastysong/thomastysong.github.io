# thomastysong.github.io

My site: bio, blog, projects and GitHub activity. It's at <https://thomastysong.github.io>.

GitHub Pages builds it with Jekyll from `main`. Push and it's live in a minute or two.

## Write a post

Add `_posts/YYYY-MM-DD-some-title.md`:

```yaml
---
title: "The title"
description: "One or two sentences. Shown on the home page and in link previews."
topics: [ai-agents]
---
```

Then write Markdown. Don't repeat the title. `##` headings become the "In this post" list once there are three or more. The post ends up at `/blog/some-title/`.

If a code sample contains `{{` or `{%`, put `{% raw %}` on the line before the block and `{% endraw %}` on the line after it. Otherwise Jekyll tries to run it.

## Add a diagram

Diagrams are small HTML files in `_includes/fig/`. Copy one, change the words, and put it in a post on its own line:

```liquid
{% include fig/adr-jobs.html %}
```

- `{% include i.html n="server" %}` draws an icon. They're all in `_includes/icons.svg`: pc, agent, you, term, file, key, server, bell, id, vault, phone, book, look, hand, clock, globe, moon, weight, loop, no, yes.
- `{% include a.html t="label" %}` draws an arrow. Add `c="maybe"` for a dashed one.

They turn vertical on phones by themselves.

## Add a project or a topic

- Projects are in `_data/projects.yml`. The first one gets the big bell.
- Topics are in `_data/topics.yml`. A topic lists every post with its id in `topics` and every project with its id in `topic`.

## GitHub activity

`.github/workflows/activity.yml` runs `scripts/github_activity.py` once a day. It collects public commits and events, writes `_data/activity.json` when something has changed, and asks Pages to rebuild. If GitHub doesn't answer, the old numbers stay. It commits to `main`, so run `git pull --rebase` before you push. To run it now, use Actions, "GitHub activity", "Run workflow".

It only counts commits in public repositories on the two accounts named in the workflow. Anyone can put your email on a commit, so other people's repositories are left out.

## Preview it on your machine

With Ruby installed:

```sh
gem install bundler
printf 'source "https://rubygems.org"\ngem "github-pages"\ngem "webrick"\n' > Gemfile
bundle install
bundle exec jekyll serve
```

`Gemfile` and `Gemfile.lock` are in `.gitignore`, because Pages doesn't need them.

Tests for the script: `python3 -m unittest discover scripts`

## Fonts

Sansita and Alegreya Sans, both under the SIL Open Font License. The licenses are in `assets/fonts/`.
