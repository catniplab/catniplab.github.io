# AGENTS.md - catniplab.github.io

Instructions for AI agents working on the lab website.
`CLAUDE.md` is a local, gitignored symlink to this file
(`ln -s AGENTS.md CLAUDE.md`), so every harness reads the same instructions.

This repository is the public lab website:
whatever reaches `master` is published by GitHub Pages.
Publication list and `catniplab.bib` conventions are in `README.md`.

## AI attribution on announcements and blog posts

Applies to posts in `news/_posts/` (announcements and blog posts).
Does not apply to regular pages (`index.md`, `research.md`, `people.md`,
`publications.html`, and the like).

A post where more than half of the text was produced by AI agents carries an
attribution note.
A post that is mostly written by a person does not.
An agent that contributes to a post that already has the note adds itself to it,
even if its own contribution is small.

The accountable person is the one who directed the work and is named in the note.
Agents are never authors.

### Form on this site

The last paragraph of the post, with the `.ai-attribution` class
(small gray text under a thin rule, defined in `style.scss`):

```markdown
Written primarily by AI agents under <Name>'s direction.
Agents: <Model Name> (<model-id>) via <Harness> <version> - drafted. <YYYY-MM-DD>
{: .ai-attribution}
```

Example:

```markdown
Written primarily by AI agents under Memming's direction.
Agents: Claude Opus 5.5 (claude-opus-5-5) via Claude Code 2.1.318 - drafted. 2026-11-06
{: .ai-attribution}
```

Use plain hyphens, not em dashes.

### Append protocol

The agent list is append-only.
Every agent that contributes adds exactly one line for itself, directly above
the `{: .ai-attribution}` line, using exactly this grammar:

```
<Model Name> (<model-id>) via <Harness> <version>[ (version scraped from terminal | version from cached config)] - <role>. <YYYY-MM-DD>
```

- Roles (pick one, lowercase): `drafted` | `revised` | `reviewed only` | `figures` | `data analysis`.
  Multiple roles: comma-separate (`drafted, revised`).
- Never edit or delete existing lines.
  If you are already listed, append your new role and update the date on your own line only.
- Keep the note concise.

### Resolving model, harness, version

Try in order; first hit wins.
Never trust a model's report of its own identity, and never guess.

1. **Environment or API**: the model string from the runtime environment or the API `model` field.
2. **Shell**: `<harness> --version` (e.g. `claude --version`), else the package manager.
3. **Terminal**: the harness's own status line, matched by a harness-specific pattern only.
   A failed or ambiguous match means `unknown`.
   Annotate scraped values `(version scraped from terminal)`.
4. **Ask the user** once and reuse the answer; annotate `(version from cached config)`.
5. **`unknown`**, or a truthful partial (e.g. `Gemini 3.x Flash, exact version unresolved`).
   Never fabricate.

Date: the system clock (`date +%F`) only.

### Never

- An AI as the author of a post.
- Softened wording ("AI-assisted") on a post that is mostly AI-written.
- A note hidden or styled to be unreadable; it stays the visible last paragraph.
- A fabricated or self-reported model version.

## Profile photos on the People page

Each member on `people.md` is one `<div class="person" markdown="1">` block;
the block to copy is a comment in `people.md`, right after the current members.
`.profile-photo` (`_sass/_profile.scss`) draws the photo beside the text
in a fixed 180x180 box clipped to a hexagon, with `object-fit: cover`.
A photo that is not square loses its edges to a centre crop,
and hair near the top edge is cut off by the hexagon.
So a profile photo must be:

- square, at most 1000x1000 (shown at 180 px; 1000 covers high-DPI screens);
- framed roughly like `images/Abel_Sagodi_sq.jpg`: face centred horizontally,
  face about a third of the width,
  and the head not visibly cut off by the top of the hexagon;
- free of EXIF/GPS metadata (the site is public).

The framing is a target, not a pass/fail test.
Hair that touches the hexagon edge, or loses a few pixels to it, is fine;
so is a face somewhat larger or smaller than a third.

`tools/profile_photo.py` produces all three from the photo a person sends,
and holds the measured framing numbers:

```sh
uv run tools/profile_photo.py images/First-Last.jpg images/First-Last.jpg
```

It finds the face (OpenCV) and the top of the head above it, then crops the square.
When the photo has too little room above the head, as studio headshots often do,
it extends the plain backdrop upward with no visible seam.
It refuses when the backdrop is not plain or the hair touches the top edge;
then ask the person for a photo with more room above the head.
When the face is larger than the target, the crop takes the full width,
so zoom and horizontal centring are limited to what the photo allows.
Override what it detects with `--cx` (face centre x), `--side` (crop side; larger zooms out)
and `--head-top` (first row of hair), all in source pixels.

It prints what it measured and decided.
Always look at the output and at the rendered page
(`./docker.sh`, `localhost:4000/people/`) before committing.
Several older photos predate this rule.
Fix one with the tool when you touch its entry
only if it is not square or the hexagon cuts visibly into the head;
do not reframe a photo for a near miss.

### Reviewing a pull request that adds a member

1. `gh pr checkout <n>`; check the photo with `sips -g pixelWidth -g pixelHeight <file>`,
   its size with `ls -l` (every photo on the page is under 170 KB),
   and that the entry follows the template block in `people.md`.
2. If the photo breaks a rule above, run the tool on it, keeping the contributor's file name.
3. When the PR allows maintainer edits, commit the fixed photo and push it to the PR branch:
   `git push git@github.com:<owner>/catniplab.github.io.git HEAD:<branch>`,
   with owner and branch from `gh pr view <n> --json headRepositoryOwner,headRefName`.
   Pushing there and merging are both public: wait for Memming's OK.
