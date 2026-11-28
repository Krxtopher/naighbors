# Apartments

Each apartment lives in `apartment-assets/<name>/`: ten video clips, the
keyframe stills they are built from, and a `manifest.json` describing them.
`apartment-assets/building.json` lists the apartments the building uses. The
repo ships with finished apartments, so you don't need to generate anything to
run it.

Clips are named for the state they belong to, then `_in`, `_loop` or `_out`, so
related clips sort together. A loop repeats while the apartment is in that
state. An `_in` clip plays on the way into the state and an `_out` clip on the
way out of it:

| State | Clips |
|-------|-------|
| `away` | `away_loop` (the empty room) |
| `idle` | `idle_in`, `idle_loop`, `idle_out` |
| `needs-you` | `needs-you_in`, `needs-you_loop`, `needs-you_out` |
| `working` | `working_in` (the resident walks in), `working_loop`, `working_out` (the resident leaves) |

What each state means and when it fires is in [How it works](how-it-works.md).
To watch an apartment's clips without running agents, open
`http://127.0.0.1:4747/clip-preview?room=<name>`.

## Making a new apartment

The repo includes an Agent Skill, `build-apartment`
(`skills/build-apartment/`), that builds a complete apartment from a
single starting image: it proposes a creative plan for your approval, then
generates the keyframes, the clips and the manifest, and checks them in
`/clip-preview`. Open Claude Code or Kiro in the repo folder, give it an image
(or an idea) and ask for a new apartment; both find the skill on their own.
With another agent, point it at `skills/build-apartment/SKILL.md`.

Clips and starting images come from paid generation services. The repo
doesn't include a generator; it calls one through a small adapter per service
in `tools/providers/`:

- **fal.ai** (default). Sign up at [fal.ai](https://fal.ai), buy pay-as-you-go
  credits, create a key, and add `export FAL_KEY=...` to your shell profile.
  It runs MiniMax H3 for clips (480p, about $0.05 a second, so an apartment's
  clips are about $2 plus retries) and GPT-Image-2.6 Flare for starting images.
  Clips can't be shorter than 5 s there.
- **Image Studio**, a local app that runs H3 on Runpod (API in
  [video-api-for-agents.md](video-api-for-agents.md)). Choose it with
  `export NAIGHBORS_PROVIDER=imagestudio`. If it runs on another computer on
  your network and accepts LAN connections, also set `IMAGESTUDIO_URL` (such
  as `http://studio-pc:8787`) and `IMAGESTUDIO_KEY`.
- **OpenAI** (starting images only). Set `OPENAI_API_KEY`, then run
  `tools/make_image.py` with `--provider openai`. Clips still need one of the
  two providers above.
- **Something else?** Ask Claude Code to add it. The `add-media-provider`
  skill researches the service, writes the adapter against the project's
  requirements, tests it for free, and then asks before one paid smoke test.
  See `tools/providers/README.md`.

`tools/make_clip.py` and `tools/make_image.py` cap how many takes a clip and
how many jobs an apartment may use (`tools/clip_limits.json`), log every job to
the apartment's `jobs.jsonl`, and estimate the spend
(`python3 tools/make_clip.py --status apartment-assets/<name>`). The clip
prompt patterns are in [clip-prompts.md](clip-prompts.md).

## Prompting the starting image

Every apartment starts from one image: a cutaway of a single room, with the
character at a workstation and a door to walk in through. The shipped
apartments were made with short prompts that all follow one pattern (each is
saved as `apartment-assets/<name>/starting-image-prompt.txt`):

> Cozy 3D. A cross section of an apartment interior, single room. Straight
> camera framing. **{theme and lighting}.** A small, cute robot is working at
> **{workstation}**, sitting in a chair with **{his/her}** feet on the floor.
> The apartment door is on the **{left/back}** wall.

- **The first three sentences never change.** They set the soft 3D style, the
  cutaway view, and a flat, head-on camera so the room fills the frame and
  holds still.
- **The theme sentence does the creative work.** Keep it short and let the
  model fill in the details: "A home office in a unique decorating style" gave
  the cozy loft, "decor for plant lovers" gave the plant flat, and "DJ-themed,
  dark and lit with LED lighting" gave the neon DJ.
- **Name the workstation and where it sits** ("a computer near the window", "at
  the turntables"). The character should be seated or standing at it with its
  hands on the controls, because every clip starts and ends from that pose.
- **Say where the door is.** The character walks in and out through it, so it
  must be visible, with some open floor in front of it.
- **Pronouns are yours to pick.** Use "his" or "her" in the character sentence,
  and the skill will use the same one.
- **Keep it original.** Avoid logos, named franchises and real people's
  likenesses, so the apartment is yours to share.

**Start from the empty room when you can.** Sending
[`assets/blank_room.png`](../assets/blank_room.png) as an input image keeps the
perspective and the frame far more consistent. Add
`Input: assets/blank_room.png` above `Prompt:` in the prompt file and write the
prompt as above; `make_image.py` puts "Replace this empty room with:" in front.
This needs a provider that accepts an input image (today `--provider openai`).
With any other, the tool says so and generates from the prompt alone, which
works but varies more.

The shipped images were generated with OpenAI's GPT-Image-2.6 Flare model
(`gpt-image-2.6-flare`) at 1520x656, quality `xhigh` and complexity `medium`.
Keep that size so a new apartment matches the others. Check the result before
you spend anything on video: the whole room must be in view, the character at
the workstation, and the door visible. If one is missing, adjust the prompt and
generate again, because the skill doesn't touch up a finished image. If you
don't have an image yet, ask the skill to draft the prompt for you; it can also
generate it through your provider (`tools/make_image.py`, which reads the
settings from `starting-image-prompt.txt` and saves takes to the apartment's
`seeds/`).
