# Support

Start with `INSTALLATION.md` for your runtime, then the skill index in the README. Load one skill whose triggers match your task rather than bulk loading the library.

## Opening an issue

Include:

- Your runtime, such as Claude Code, Codex, Cursor, Copilot or Gemini, and its version.
- How you installed the skills: plugin, `npx skills`, a clone or a manual copy.
- The skill name involved, or the prompt that routed to the wrong skill. Remove anything private from the prompt first.
- What you expected to happen and what happened instead.

For Claude Code plugin discovery problems, include the output of `claude plugin details devops-core@cloud-platform-skills`.

## Skill content problems

If a skill gives unsafe or out of date advice, name the skill and the section, and link the vendor documentation that shows the current behaviour.

## Security reports

These skills are instructions an agent may run with your credentials. Report security issues as `SECURITY.md` describes, not in a public issue.
