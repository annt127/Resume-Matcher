# How Ann runs this

A short, plain guide for using Resume Matcher to check a CV against
advocacy and peer-work job ads. The full upstream guide is in
[SETUP.md](SETUP.md); you do not need it for the steps below.

## The two ways to use it

|                  | **Score my CV**                                                                                 | **Full app**                                                               |
| ---------------- | ----------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| What it does     | Gives each job ad a score out of 100 and lists the job ad's words that are missing from your CV | Web app that rewrites (tailors) your CV for a job and writes cover letters |
| Needs an AI key? | **No**                                                                                          | Yes                                                                        |
| Command          | `npm run score`                                                                                 | `npm run dev`                                                              |
| Your files go    | `my-files/` folder                                                                              | Uploaded in the browser                                                    |

Start with **Score my CV**. It is free, offline and private.

## One-time setup (about 10 minutes)

1. Install these three things (once):
   - **Node.js 22 or newer**: <https://nodejs.org> (pick "LTS")
   - **uv** (runs the Python part): <https://docs.astral.sh/uv/getting-started/installation/>
   - **Git**: <https://git-scm.com>
2. Open Terminal (Mac) or PowerShell (Windows) and run:

   ```bash
   git clone https://github.com/annt127/Resume-Matcher.git
   cd Resume-Matcher
   npm run setup
   ```

   When it prints **Setup done** you are finished.

## Score my CV

1. Put your CV in **`my-files/cv/`** (PDF, Word .docx, .md or .txt).
2. Put each job ad in **`my-files/job-ads/`**, one file per ad. The easiest
   way: copy the ad text from the website into a new .txt file.
3. In the `Resume-Matcher` folder, run:

   ```bash
   npm run score
   ```

You get a ranked list in the terminal, and a full report per job ad in
**`my-files/results/`**. Example with a made-up CV and a made-up ad:

```text
CV: sam-example-cv.md

   36/100  Low match     peer-support-worker.txt
           missing: consumer, carer, recovery oriented, certificate iv in mental
           health peer work, co design, crm, cultural safety, family and carers,
           human rights, ndis appeals

Full reports saved in my-files/results
```

## How to read the score

The score is the share of the job ad's key words and phrases that already
appear in your CV. Sector phrases such as _lived experience_,
_trauma informed_, _peer support_ or _systemic advocacy_ count double.

| Score     | Label        | What it usually means                                |
| --------- | ------------ | ---------------------------------------------------- |
| 70 to 100 | Strong match | Your CV already speaks the ad's language             |
| 50 to 69  | Fair match   | Worth a light edit before applying                   |
| 0 to 49   | Low match    | Many of the ad's words are missing. Check the report |

Things to know:

- **Only add a missing word if it is true for you.** The list shows the ad's
  words, not things you must claim.
- Use the ad's exact wording where it honestly fits (for example, if you
  wrote "person-centered", that already counts for "person centred").
- It is a guide. It does not know how a particular employer's system ranks
  CVs, and it cannot judge quality, only wording.
- Each report has a "Missing from your CV" table and an "Already in your CV"
  list.

## Privacy

- Everything in `my-files/` is ignored by Git. Your CV, job ads and
  reports cannot be committed or pushed, even by accident.
- `npm run score` does not use the internet.

## The full app (optional, needs an AI key)

The full app tailors a CV with AI. It needs an API key from an AI provider.
The key goes in one place only: the file `apps/backend/.env`, which Git
ignores. Never paste it into any other file.

1. Open `apps/backend/.env` in a text editor and set three lines, for example:

   ```env
   LLM_PROVIDER=anthropic
   LLM_MODEL=claude-haiku-4-5-20251001
   LLM_API_KEY=your-key-here
   ```

   (Other providers and a free local option, Ollama, are listed in that
   file and in [SETUP.md](SETUP.md#configuring-your-ai-provider).)

2. Run `npm run dev`, wait until it says **Ready**, then open
   <http://localhost:3000>.
3. Stop it with **Ctrl + C** in the terminal.

## If something goes wrong

| You see                                             | Try                                                                            |
| --------------------------------------------------- | ------------------------------------------------------------------------------ |
| `uv: command not found` or `npm: command not found` | Install it (setup step 1), then close and reopen the terminal                  |
| "Put your CV in my-files/cv ..."                    | The `cv/` or `job-ads/` folder is empty, or the file is not PDF/.docx/.md/.txt |
| A PDF CV scores oddly low                           | Some PDFs are images of text. Save your CV as Word or .txt and try again       |
| Full app says the AI provider is unhealthy          | Check the key in `apps/backend/.env`, then restart `npm run dev`               |
