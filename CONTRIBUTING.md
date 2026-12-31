# Contributing to TGK Mechanical Tools

We welcome reproducible bug reports, documentation fixes, Spanish translations,
new test fixtures and improvements to the inspection algorithms. English and
Mexican Spanish are both welcome in discussions.

Read the [code of conduct](CODE_OF_CONDUCT.md) before participating. For a
potential vulnerability, follow the [security policy](SECURITY.md) before
posting any details.

## Report a problem

1. Search existing issues for the same behavior.
2. Start from a factory scene or a procedural example. Reduce the case to the
   fewest objects, modifiers and keyframes that still reproduce the problem.
3. Record your Blender and extension versions, relevant settings, scene unit
   scale and the first affected frame. Explain the expected and observed
   results. For geometry issues, state the reference distance and tolerance.
4. Use the bug report template. Replace identifying object names and omit
   private scenes, file paths and account details.

For a proposed feature, describe a real inspection workflow, the current gap
and one example of how a reviewer could confirm the improvement. Discuss
changes to report formats or the meaning of a finding before implementing them.

## Prepare a change

- Fork the repository and create a branch from `main` for one focused change.
- Follow the [development guide](docs/development.md) for the source layout and
  the [testing guide](docs/testing.md) for local verification.
- Keep the inspection logic independent of panel drawing. Preserve scene state
  on completion, cancellation and errors. Keep runtime behavior local.
- Add a small synthetic regression test for a fix. For threshold changes, cover
  values on both sides of the cutoff. Include the exact checks you ran and
  explain anything untested.
- Update the user guide and translations when a control or result changes.
  Describe numerical limitations and provide measurements for performance
  claims.
- Review the diff for unrelated files, generated packages, personal paths and
  credentials. Only include material you have permission to contribute under
  the project's [GPL-3.0-or-later license](LICENSE).

## Open a pull request

Target `main`, link the relevant issue if there is one, and fill out the
pull request template. Include a short before-and-after example, such as the
finding returned for two cubes at a known separation. For interface changes,
use a cropped screenshot of a synthetic scene when possible. Keep follow-up
changes on the same branch during review.
