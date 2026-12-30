# Contributing

Thank you for your help. For a large change, open an issue first, so that we agree on it before you build it.

1. Start the game as in the [README](README.md#1-start-the-game), and set up [hot reload](README.md#3-develop-with-hot-reload-optional).
2. Read [AGENTS.md](AGENTS.md) and `.claude/skills/project-standards/SKILL.md`. They hold the rules of the code, for people and for AI agents.
3. Make the change on a branch of your fork, with end-to-end tests. There are no unit tests and no mocks.
4. Run `make check` and the tests of what you changed. `tools/select-tests` lists them. `make test` runs everything.
5. Open a pull request that says what changes for players and how you proved it.

**Language.** Code, comments and docs are in English. Everything a player reads is in neutral Latin American Spanish with "tú", in `frontend/src/i18n/es/`.

**Rules of the game.** They are in [contracts/rules.md](contracts/rules.md), and each has an ID that the tests cite. A change that departs from the rules needs an issue first.

**Art, sounds and text.** Send only your own work or CC0 material, with a line in [assets/LICENSES.md](assets/LICENSES.md). Never use the logo, artwork, card designs or rulebook text of CATAN.

**License.** Your contribution is under the [AGPL-3.0](LICENSE), like the rest of the project.
