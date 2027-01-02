# Changelog

## [0.88.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.87.0..v0.88.0) - 2027-01-02
### 🚜  Changes
- omit empty NEXT_WORKFLOW fence in aggregate reports [useReq] *(prompts)*

## [0.87.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.86.0..v0.87.0) - 2027-01-02
### 🐛  Bug Fixes
- isolate update-check tests from USEREQ_NO_UPDATE_CHECK [useReq] *(TEST)*
- clarify empty Next Workflow reports and fence layout [useReq] *(prompts)*

### 🚜  Changes
- enforce mandatory README.md structure and version-gated PRE-HEADER [useReq] *(README)*
- embed the complete workflow protocol at install time [useReq] *(skills)*
- revise LLM-native versioned templates and style guides [useReq] *(RESOURCES)*

### 📚  Documentation
- explain embedded skill protocols and upgrade checks [useReq] *(readme)*

## [0.86.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.85.0..v0.86.0) - 2027-01-01
### 🐛  Bug Fixes
- format VHDL activation fixtures for VSG [useReq] *(tests)*
- format VHDL support imports for Ruff [useReq] *(tests)*
- align catalog prompt versions to 0.85.0 [useReq] *(prompts)*

### 🚜  Changes
- add organic VHDL language support [useReq] *(languages)*
- remove CLIUSEREQVERSION token and align ver_rules [useReq] *(catalog)*
- add GAlias-compatible release CLI, config, and skill [useReq] *(release)*
- Integrate prompt catalog requirements and remove external updater [useReq] *(prompts)*
- Update bundled prompts from v0.43.0 to v0.44.0 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.43.0 to v0.44.0.
- BREAKING CHANGE: Remove legacy directory tokens and context/init dir keys [useReq] *(cli)*
- BREAKING CHANGE: hardcode docs/tests/src dirs and remove config keys [useReq] *(config)*

### 📚  Documentation
- document VHDL and HDL language support [useReq] *(readme)*
- align catalog tokens and 18-prompt counts [useReq] *(readme)*
- Document first-party prompt catalog and remove CLI-Prompts references [useReq] *(readme)*

## [0.85.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.84.0..v0.85.0) - 2026-12-22
### 🚜  Changes
- add Mistral Vibe CLI support [useReq] *(providers)*

### 📚  Documentation
- document Mistral Vibe CLI support [useReq] *(readme)*

## [0.84.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.83.0..v0.84.0) - 2026-12-22
### 🐛  Bug Fixes
- resolve Ruff RUF015 finding in HDL test [useReq] *(tests)*

### 🚜  Changes
- Update bundled prompts from v0.42.2 to v0.43.0 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.42.2 to v0.43.0.
- add Verilog and SystemVerilog support [useReq] *(languages)*

## [0.83.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.82.0..v0.83.0) - 2026-12-20
### 🐛  Bug Fixes
- Resolve Ruff lint errors and v0.42.2 test mismatches [useReq] *(pre-release)*
- add non-interactive GitHub API auth [useReq] *(prompts-update)*
  Resolve GitHub tokens non-interactively in scripts/prompts-update.sh via GITHUB_TOKEN, GH_TOKEN, gh auth token, or git credential fill for github.com, and deliver Bearer and GitHub API headers through curl -K - stdin without exposing secrets in argv or stderr. Keep strict releases/latest JSON and master-reachability checks with zero fallbacks, add isolated regression tests, and update WORKFLOW.md.
- fix SRS tooling, upgrade, release, and crate-filter bugs [useReq] *(core)*

### 🚜  Changes
- Update bundled prompts from v0.41.1 to v0.42.2 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.41.1 to v0.42.2.
- Clone upstream master and verify tag reachability [useReq] *(prompts)*
  Update SRS-376 and SRS-379, scripts/prompts-update.sh, isolated unit tests, WORKFLOW.md, and REFERENCES.md so bundled prompts are downloaded strictly from upstream master and tags unreachable from master are rejected without fallback.
- harden skill installer, prompts importer, and archive verification [useReq] *(release)*
- harden worktrees and enhance SRS table/migration tools [useReq] *(core)*
- enforce containment, strict Git scan, fail-closed refs [useReq] *(core)*
- repair SRS xrefs and make config loading read-only [useReq] *(config)*

### 📚  Documentation
- Document prompts-update.sh master branch and tag check [useReq] *(readme)*
- align README with read-only config and protocol v1 CLI [useReq] *(readme)*

## [0.82.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.81.0..v0.82.0) - 2026-12-14
### 🐛  Bug Fixes
- fix multi-segment SRS IDs, srs-lint shall check, and static-check --changed [useReq] *(srs-tools)*
  Support multi-segment requirement IDs (e.g. ANZ-CTX-001) across srs_tools.py and generate_markdown.py, ignore backticked/quoted literal 'shall' mentions in srs-lint, emit EMPTY_STATIC_CHECK_DIRECTIVE on zero-source repos before --changed filtering and forward fixture exclusions to crate-level checks in files-static-check, add the 7 deterministic SRS subcommands to CLI usage/metavar, clean up dangling/tombstoned @satisfies tags and add SRS-803..SRS-814 traceability, update WORKFLOW.md/REFERENCES.md, and add regression tests.

### 🚜  Changes
- Update bundled prompts from v0.41.0 to v0.41.1 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.41.0 to v0.41.1.

## [0.81.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.80.0..v0.81.0) - 2026-12-13
### 🐛  Bug Fixes
- Resolve ruff lint violations blocking pre-release-check [useReq] *(static-check)*
  Replace conditional prefix/suffix slicing with str.removeprefix/removesuffix in doxygen_parser.py (FURB188), merge nested conditionals in source_analyzer.py (SIM102), remove non-executable shebangs and fix import formatting and implicit string concatenation in srs_tools.py and test_srs_tools_and_upgrades.py (EXE001, I001, ISC004), complete Doxygen documentation on format_lint_text, and regenerate REFERENCES.md.
- align srs-renumber --preserve-prefixes and skill tests with CLI-Prompts v0.41.0 [useReq] *(cli)*

### 🚜  Changes
- Update bundled prompts from v0.39.1 to v0.41.0 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.39.1 to v0.41.0.
- add deterministic SRS tools and upgrade analyzer, installer, and static-check [useReq] *(core)*
  Add deterministic SRS subcommands (context, init, srs-lint, trace, srs-diff, impact, srs-renumber) and SRS-803..SRS-814 requirements. Fix skill frontmatter description/compatibility handling, nested backticks, double slashes, obsolete skill pruning, and uninstall --all. Harden static-check against filename shell injection, anchor per-file cwd to --prj-base, normalize fixture-only crate failures, and add --changed/--since/--lang filtering. Upgrade source_analyzer (Python AST spans, multiline signatures, 33 extensions, multi-language fixes), doxygen_parser, AST-safe Python compress, compact/trace-indexed markdown, git-wt-delete/create/name/check, and tests.

## [0.80.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.79.0..v0.80.0) - 2026-12-13
### ⛰️  Features
- Add .usereq.config file.

### 🐛  Bug Fixes
- Fix .usereq.conf file.
- Fix .gitignore file.
- Fix .gitignore file.
- refresh uv cached index data on --upgrade [useReq] *(upgrade)*
  run_upgrade: append --refresh to the PyPI upgrade command
  ('uv tool install cli-usereq --upgrade --refresh') so uv revalidates
  cached simple-index data and a single invocation installs the latest
  published release (regression of the v0.75.1 fix: the first --upgrade
  reinstalled the stale resolved version, e.g. 0.78.0 while the PyPI
  latest was 0.79.0, and only a second invocation upgraded)
  forced, develop git-source, and develop-to-PyPI switch commands keep
  their semantics; the switch path now carries --upgrade --refresh --force
  tests: add cached-index reproducer and align exact-command assertions;
  README upgrade wording aligned; WORKFLOW.md call-trace updated;
  REFERENCES.md regenerated

### 🚜  Changes
- BREAKING CHANGE: restore user-level skill installation and post-upgrade auto-install [useReq] *(skills)*
  Revert the project-level skill installation change from 400a2250 and restore user-level skill paths under HOME for all configured CLI providers together with the global auto-install setting and post-upgrade automatic skill synchronization.
  Preserve all subsequent repository changes, including full default persistence with read-time backfill, no-argument --reset-static-check, .usereq.conf project config naming, --upgrade --refresh, and read-only bundled prompts.
- rename project config file to .usereq.conf [useReq] *(config)*
  Rename the project-local configuration file from <prj-base>/.usereq.config to <prj-base>/.usereq.conf (SRS-768 anchor).
  REQUIREMENTS.md: update SRS-768 normative filename and all path references (42 occurrences); no new IDs, no semantic changes.; src: PROJECT_CONFIG_FILENAME constant in config_schema.py plus docstrings and CLI help strings in cli.py and config_cli.py.; tests: fixture path literals and docstrings updated in test_cli.py, test_config_cli.py, test_files_commands.py, test_static_check.py, test_static_check_activation.py (SRS-797/SRS-406/SRS-780 traceability).; docs: README.md, WORKFLOW.md updated; REFERENCES.md regenerated via req-references; CHANGELOG.md filename references updated per zero-residue constraint.; scripts/test-install.sh: comments only, no behavior change.

## [0.79.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.78.0..v0.79.0) - 2026-12-13
### 🚜  Changes
- Update bundled prompts from v0.39.0 to v0.39.1 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.39.0 to v0.39.1.
- mandate read-only external prompts/templates [useReq] *(requirements)*
  Add SRS-800: files under src/usereq/resources/prompts and src/usereq/resources/templates are externally maintained READ-ONLY inputs owned by upstream GitHub CLI-Prompts.
  Add SRS-801: no creation/modification of files in those directories except via manual execution of scripts/prompts-update.sh.
  Add SRS-802: prompts-update.sh is manual-only and MUST NOT be invoked from any build, CI/CD, release, test, or agentic workflow stage.
  Verified no conflicting requirements: SRS-263 and section 3.12 script requirements remain consistent.
  Compliance verified via repository evidence; static checks OK; unit tests 4 passed (tests/test_prompts_update.py).
- BREAKING CHANGE: persist missing config defaults and reset all static-checks [useReq] *(config)*
  Update SRS (SRS-768, SRS-770, SRS-771, SRS-741..SRS-745, SRS-413, SRS-415, SRS-422, SRS-448, SRS-248, SRS-406, SRS-687, SRS-780, SRS-788, SRS-797) and add SRS-798/SRS-799.; Remove default-transparency pruning and file deletion from config_cli.py and cli.py; persist all canonical scope defaults on write and backfill missing defaults on read without altering pre-existing values.; Change --reset-static-check to a no-argument flag resetting all 20 canonical languages in <prj-base>/.usereq.config to packaged SRS-424 defaults while preserving unrelated and unknown keys.; Update README.md, WORKFLOW.md, REFERENCES.md, and unit tests in test_config_cli.py, test_cli.py, and test_static_check.py.

## [0.78.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.77.0..v0.78.0) - 2026-12-12
### 🚜  Changes
- BREAKING CHANGE: move skill installation to project dirs under mandatory --prj-base [useReq] *(skills)*
  Relocate provider skills roots from HOME to project-level CLI dirs under --prj-base (.gemini/skills, .claude/skills, .codex/skills, .github/skills, .openclaw/skills, .opencode/skills, .pi/skills) with no legacy fallback.; Require --prj-base on install, implicit run(), uninstall, show, and check (exit 1 absent, exit 2 missing/non-directory); resolve %%DOC_PATH%%/%%SRC_PATHS%%/%%TEST_PATH%% from <prj-base>/.usereq.config.; Remove auto-install (--enable-auto-install, --disable-auto-install, config schema key, post-upgrade auto-install hook) and keep providers as sole global key.; Validate stored global config before early return in --write-config.; Update SRS (REQUIREMENTS.md), WORKFLOW.md, REFERENCES.md, README.md, scripts/test-install.sh, and unit tests.
- BREAKING CHANGE: Align .usereq.config and static-check scan logics with PI-useReq [useReq] *(core)*
  Update SRS (SRS-248..SRS-797), source modules, tests, WORKFLOW.md, and REFERENCES.md.
  Switch static-check persistence/loading to sparse per-language overlay with default pruning, empty checkers: [] support, directory normalization, unknown-key preservation, trailing newline, and empty .usereq.config deletion.; Align scan-by-dir ({cppcheck, eslint, gosec, ruff}, multi-root from --prj-base, relative fixture exclusions), scan-by-crate (fixture evidence filtering), scan-by-config (tsc contract defaults, availability-gated warnings, --ignoreConfig stripping), unavailable-checker stderr warnings, canonical block order, and shell-mode quoting.
- BREAKING CHANGE: Align static-check schema with PI-useReq canonical format [useReq] *(static-check)*
  static-check.<Language> is now a JSON object with required 'enabled' (enable/disable) and 'checkers' array; legacy array schema and config-file/config-args/file-args keys are rejected with an English schema error (SRS-781, SRS-782); disabled languages skip every checker silently (SRS-783); declarative scan-by-dir/scan-by-crate/scan-by-config flags default to false (SRS-784); scan-by-config dispatch sources config-scan-args, discovers the target file from the token after -p/--project, and falls back to one batched per-file invocation with config-fallback-args (SRS-649..SRS-654, SRS-786); scan-by-crate dispatches cargo/dotnet entries once per run from the project base with the scan-by-crate report token (SRS-632, SRS-785); packaged default configuration now matches the PI-useReq resource byte-for-byte, ordering clang-tidy before flawfinder for C/C++ (SRS-425, SRS-618, SRS-728..SRS-733, RF-05); requirements, workflow model, and references docs updated with the new SRS-781..SRS-786 requirements and unit tests realigned (SRS-656, SRS-676, SRS-696, SRS-731)
- BREAKING CHANGE: move dir/static-check config to <prj-base>/.usereq.config [useReq] *(config)*
  Requirements: add SRS-768..SRS-780 (project-local storage, default transparency,
  mandatory --prj-base, schema scope routing); retarget directory and static-check
  requirements to <prj-base>/.usereq.config; retire SRS-678..SRS-684 and SRS-686.
  Source: config_schema storage scopes; config_cli scope-aware loaders, transparent
  project writer, and --prj-base example suffixes; cli project config path, loaders,
  static-check commands, and optional --prj-base for show/audit/--print/--info/--get.
  Tests: migrate directory and static-check fixtures to .usereq.config; add SRS-780 tests.
  Docs: README, WORKFLOW.md, REFERENCES.md; scripts/test-install.sh passes --prj-base.

## [0.77.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.76.0..v0.77.0) - 2026-12-11
### ⛰️  Features
- distribute Google Rust Style Guide packaged resource [useReq] *(guidelines)*
  Add Google_Rust_Style_Guide.md to src/usereq/resources/guidelines so built distributions ship it through the existing resources/guidelines/* package-data glob and the dynamic skill substitution and installation report enumeration (SRS-746, SRS-272, SRS-274, SRS-403, SRS-513, SRS-516).
  Add SRS-747 unit tests in tests/test_cli.py verifying the packaged non-hidden regular guideline file and its %%GUIDELINES_FILES%% enumeration, and declare the new SRS-746/SRS-747 requirements in usereq/docs/REQUIREMENTS.md.
- add references subcommand writing REFERENCES.md [useReq] *(references)*
  Add the bare references analysis subcommand (SRS-705): it executes the
  summarize pipeline, captures its stdout payload, overwrites REFERENCES.md
  resolved from the configured docs-dir under --prj-base (SRS-706), and
  prints success with exit code 0 (SRS-707); zero-source selections write
  the canonical empty-references payload and still report success (SRS-708),
  while invalid docs-dir or write failures raise ReqError without printing
  success (SRS-709). Extend SRS-396/SRS-408/SRS-409 accordingly, add unit
  tests (SRS-711, SRS-712), and align README.md and the packaged references
  prompt resource with the new self-writing command behavior (SRS-710).

### 🐛  Bug Fixes
- Align activation crate-level argv test with lossy SRS-673 headers [useReq] *(static-check)*
  Commit 6facc52 added the SRS-631 cargo geiger 2>&1|awk pipeline whose awk params token contains spaces, while SRS-673 renders command-report headers space-joined so parse_command_report_headers cannot recover token boundaries. The SRS-696 test_crate_level_entries_omit_file_path assertion now projects expected argvs through display_header_tokens before comparison, matching every other executed-vs-expected check of the suite and restoring the pre-release-check unit-tests stage.
- suppress bandit false positives via nosec line annotations [useReq] *(static-check)*
  The SRS-424 default bandit entry reported 984 findings over 927 lines in 30 src and test files, failing static-check with exit code 1. Append bandit '# nosec <ID>' suppression tags (space-separated IDs verified against bandit 1.9.4 line-based suppression) to every flagged line: pytest asserts (B101), argv-list git/uv/sh subprocess calls (B404/B603/B607), hardcoded-HTTPS PyPI/GitHub urlopen (B310), SchemaNode token= kwargs (B106), token-name comparisons (B105), Update/Delete CLI example strings resembling SQL (B608), and /tmp test paths (B108). No executable statement changed; pyright, ruff, and the full pytest suite stay green. Regenerated REFERENCES.md.
- Resolve static-check violations and relocate parser corpus under fixtures [useReq] *(tests)*
  src/usereq/__init__.py: declare the deferred 'cli' attribute under TYPE_CHECKING
  so pyright accepts 'cli' in __all__ while the runtime lazy import via
  module __getattr__ stays unchanged (SRS-056).
  Relocate the parser fixture corpus tests/project_examples to
  tests/fixtures/project_examples (byte-identical git mv) so the
  requirements-defined <tests-dir>/fixtures static-check exclusion applies;
  update PROJECT_EXAMPLES_DIR in tests/test_files_commands.py.
  Clean ruff violations in tests/test_*.py: explicit subprocess check=False,
  merged nested with-contexts, NamedTemporaryFile context managers, sorted
  imports, modern typing annotations, executable-bit fixes, and misc
  behavior-preserving lints.
  Verification: req-static-check passes (pyright 0 errors/0 warnings, bandit
  clean, ruff clean); uv run pytest: 2142 passed, 156 subtests passed.
- resolve ruff default-rule lint findings across usereq modules [useReq] *(core)*
  Static-check with the distributed ruff 0.17.6 default rule set reported
  157 violations in src/usereq, failing `req --prj-base . static-check`
  while the uv.lock-pinned ruff 0.15.6 passed. Fixes: modernize typing and
  imports, explicit subprocess check=False, collapse redundant nested
  conditions, dict.get/removesuffix, justified noqa for intentional broad
  excepts and the documented ValueError contract, loop-variable binding,
  exec bits for shebang modules. Verified: static-check exits 0, pyright
  0 errors, pytest 2126 passed; requirements unchanged.

### 🚜  Changes
- add check command and cli-usereq version skill metadata [useReq] *(check)*
  Substitute %%CLIUSEREQVERSION%% in installed skills with the running cli-usereq version.; Copy the prompt version entry and compatibility block verbatim into every generated SKILL.md front matter.; Add the check subcommand reporting MISSING and VERSION MISMATCH skills in one Skills Check table.; Update requirements (SRS-095, SRS-751..SRS-767), README, WORKFLOW, REFERENCES, and unit tests.
- Update bundled prompts from v0.38.22 to v0.39.0 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.22 to v0.39.0.
- quote default clang-tidy checks param and strip argv quotes [useReq] *(static-check)*
  SRS-425/SRS-618: default C/C++ clang-tidy command now uses --checks='-*,-*...' with a single-quoted value in the packaged default config.; SRS-748/SRS-749: direct-argv Command execution strips the value-wrapping quote delimiter pair via _strip_quote_delimiters in _execute; shell-operator argv is forwarded verbatim to /bin/sh -c.; SRS-750: new unit tests for quote-delimiter stripping and verbatim shell-mode execution; audit-table and default-config test expectations updated to the quoted command.
- drop inter-row separators from audit table body [useReq] *(audit)*
  Update SRS-625 to require the audit table body to render without inter-row separator lines between content rows. _render_wrapped_table no longer emits row_separator lines between logical rows; rounded corner borders, the double-line header separator, the 120-character Static-Check wrapping, and the install summary table style remain unchanged. WORKFLOW.md call-trace and REFERENCES.md regenerated accordingly.
- Update bundled prompts from v0.38.21 to v0.38.22 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.21 to v0.38.22.
- Add --reset-static-check command restoring packaged default static-check config [useReq] *(cli)*
  Add the --reset-static-check LANG [LANG...] configuration command (SRS-741..SRS-744): each named language gets its packaged SRS-424 default static-check entries back, languages not named are preserved, and the static-check key is removed whenever the post-reset configuration holds only default-identical entries so the packaged defaults apply. Extend SRS-415/SRS-422 to the new command, add SRS-745 unit tests in tests/test_cli.py, and update REQUIREMENTS.md, WORKFLOW.md and REFERENCES.md.
- Gate geiger default on error lines via 2>&1 awk pipeline [useReq] *(static-check)*
  SRS-631: Rust default cargo geiger now runs the composed pipeline
  'cargo geiger ... --color never 2>&1 | awk ...' failing only when an
  output line carries a case-insensitive 'error' other than the
  'error: found <n> warnings' summary line.
  SRS-739: whole-token '2>&1' redirection operator argv now selects
  /bin/sh -c execution like SRS-713 pipe operators; helper renamed to
  _contains_shell_operator over _SHELL_OPERATOR_TOKENS.
  SRS-740: unit tests for redirect/pipe shell selection and pipeline
  exit-code semantics; README/audit default rows synchronized.
- Update bundled prompts from v0.38.20 to v0.38.21 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.20 to v0.38.21.
- suppress pre-flight static-check stdout via /dev/null [useReq] *(pre-release-check)*
  REQUIREMENTS.md: SRS-736 now mandates the exact pre-flight command line
  cli-usereq static-check --prj-base <PROJECT BASE> >/dev/null so the verbose
  child static-check stdout is discarded while stderr diagnostics stay visible.
  scripts/pre-release-check.sh: run_preflight_static_check appends >/dev/null and
  its Doxygen stage documentation describes the suppression semantics.
  usereq/docs/WORKFLOW.md and usereq/docs/REFERENCES.md runtime and reference
  models updated accordingly.
- BREAKING CHANGE: wrap audit Static-Check column at 120 chars; rename req.sh; drop usereq binary [useReq] *(cli)*
  Requirement Delta: SRS-734/SRS-735 audit-table Static-Check 120-character wrapping;
  SRS-736/SRS-737/SRS-738 pre-release pre-flight-static-check stage running the
  system PATH cli-usereq before the build stages; SRS-056/SRS-342/SRS-366 rename
  scripts/req.sh to scripts/cli-usereq.sh invoking the long program name through
  uv run; SRS-454 drops the usereq console script so only the req and cli-usereq
  binaries are distributed.
  BREAKING CHANGE: the usereq console-script entry point is no longer distributed
  and scripts/req.sh is renamed to scripts/cli-usereq.sh.
  Tests: tests/test_cli.py audit wrap coverage; tests/test_pre_release_check.py
  pre-flight stage gating; updated manifest, activation parser, and README.
- Update bundled prompts from v0.38.19 to v0.38.20 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.19 to v0.38.20.
- BREAKING CHANGE: define tsc config-file scan tokens in default JSON config [useReq] *(static-check)*
  Rewrite SRS-649/650/652/654 so config-file scan capability, invocation tokens, and per-file fallback parameters are entry-declared (config-file/config-args/file-args) instead of sourced from the code-level cmd table; add SRS-732/SRS-733 mandating the packaged default tsc declaration and update SRS-252/SRS-656/SRS-731. Remove _CONFIG_FILE_SCAN_COMMANDS; entry_config_file_scan_spec now resolves the spec from the entry fields. Extend the static-check entry schema in config_schema.py with the three optional fields and declare them on the packaged TypeScript tsc entry of static-check-default-config.json. Update SRS-656/SRS-731 unit tests accordingly; activation fixtures inherit the defaults. Existing user entries without the new fields are no longer config-file-scan capable.
- move default static-check config to packaged JSON resource [useReq] *(static-check)*
  Add src/usereq/resources/static-check-default-config.json holding the
  20-language default static-check entry map previously hardcoded in
  config_schema.py (SRS-728).
  Load the resource once at bootstrap through load_default_static_check_config
  with fail-fast English validation errors (SRS-729, SRS-730); DEFAULT_STATIC_CHECK
  stays the sole SRS-424 defaults source for all consumers.
  Ship the resource as package data (SRS-272, SRS-274).; Add tests/test_static_check_default_config.py covering distribution, bootstrap
  equality, canonical language coverage, and error paths (SRS-731).
  Update REQUIREMENTS.md, WORKFLOW.md, and regenerate REFERENCES.md.
- BREAKING CHANGE: update default static-check command-lines and add language defaults [useReq] *(static-check)*
  Update SRS-425/SRS-426/SRS-618/SRS-619/SRS-620 defaults: atomic single-quoted
  cppcheck diagnostic templates, clang-format --ferror-limit=0
  --fail-on-incomplete-format, flawfinder --singleline --columns --dataonly,
  ESLint stylish formatter, bandit recursive custom template with confidence.
  Add SRS-714..SRS-727 default Command entries for C#, Java, Go, Ruby, PHP,
  Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, and Elixir.
  Extend the crate-level Command table to dotnet (SRS-632).; Align unit tests and documentation (README defaults table, WORKFLOW.md
  call-trace nodes, regenerated REFERENCES.md); no backward-compat logic.
- Optimize default checker syntax for LLM flows [useReq] *(static-check)*
  Update SRS-425/SRS-426/SRS-618/SRS-619/SRS-620/SRS-631/SRS-667/SRS-675 default
  static-check command syntax: double-quoted cppcheck templates, clang-format
  --fno-color-diagnostics, flawfinder --quiet --omittime, clang-tidy --checks=...,
  eslint --format compact, ruff --output-format concise --no-fix, bandit -q -f
  custom --msg-template, clippy --message-format=short, geiger GitHubMarkdown.
  Synchronize DEFAULT_STATIC_CHECK, README defaults documentation, and the
  default/audit test expectations; regenerate REFERENCES.md.
- BREAKING CHANGE: LLM-optimized default checker command lines [useReq] *(static-check)*
  Update SRS-425/SRS-426/SRS-618/SRS-619/SRS-620/SRS-631 defaults: cppcheck quiet
  custom template, flawfinder --csv, clang-tidy quiet no-color, eslint stylish
  no-color, ruff json-lines no-fix, clippy quiet no-color, geiger JSON report
  without || true; sync SRS-667/SRS-675 README/audit literals
  Update DEFAULT_STATIC_CHECK and pinned dispatch/audit/default tests;
  display-faithful activation expected argv; neutral SRS-713 docstring example
  Verified: req-static-check all OK; pytest 2146 passed, 156 subtests passed
- shell pipe support and updated defaults [useReq] *(static-check)*
  SRS-713: Command argv carrying whole-token | or || executes through
  /bin/sh -c so POSIX pipe semantics apply to the composed command line.
  SRS-631: Rust default cargo geiger now runs --locked --quiet || true,
  forcing checker success regardless of the geiger outcome.
  SRS-620: Python default ruff now runs check --output-format concise.; SRS-667/SRS-675: README defaults and audit rows updated accordingly.; Tests: new Level-0 helper tests, shell-dispatch test, updated default,
  audit-row, and command-report expectations.
- Update bundled prompts from v0.38.18 to v0.38.19 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.18 to v0.38.19.
- BREAKING CHANGE: Rename references and files-references commands [useReq] *(cli)*
  Rename the analysis subcommands references -> summarize and
  files-references -> files-summarize with no backward compatibility
  or legacy aliases (user-requested structural change).
  src/usereq/cli.py: subparsers, argparse dests, dispatch branches,
  help/usage/metavar text, handlers run_summarize/run_files_summarize.
  REQUIREMENTS.md: SRS-408, SRS-409, SRS-177, SRS-180, SRS-181,
  SRS-234, SRS-235, SRS-396, SRS-581, SRS-583 updated to the new tokens.
  tests: command tokens, legacy-flag rejection lists, class/method
  names, context ids, and the project_examples fixture updated.
  README.md, WORKFLOW.md, REFERENCES.md updated to the new commands.
- Run crate-level config-driven checkers once per project scan [useReq] *(static-check)*
  Update SRS-633: scan-by-dir crate-level Command entries (target-less invocations such as cargo clippy, cargo geiger, tsc -p tsconfig.json) dispatch exactly one invocation per run with the subprocess working directory anchored at the first qualifying scan root, replacing one invocation per scanned root; add SRS-704 verifying the once-per-run dispatch counts via SRS-673 headers.
  Add entry_single_dispatch capability resolver in static_check.py, a crate-level branch in the cli.py static-check root pass, and update the activation tests to the new dispatch contract; per-file and files-static-check semantics stay unchanged (SRS-591, SRS-632).
- Batch multi-path scan-by-dir roots into one checker invocation [useReq] *(static-check)*
  Add SRS-702/SRS-703: Command static-check entries whose cmd accepts multiple paths (cppcheck, eslint, pyright, ruff) dispatch exactly one recursive invocation carrying every qualifying scan root in configured root order (e.g. ruff check src/ tests/); SRS-588 now scopes one-invocation-per-root dispatch to non-multi-path entries and SRS-694 verifies the new dispatch counts via SRS-673 headers.
  Add _MULTI_PATH_COMMANDS capability table, entry_multi_path_capable, dispatch_static_check_for_directories, and StaticCheckBase.run_directories in static_check.py; rework the static-check root pass in cli.py with deduplicated cross-root fixture exclusions; update tests/test_static_check.py and tests/test_static_check_activation.py to the new dispatch contract preserving SRS-588 per-root coverage.
- BREAKING CHANGE: emit default bandit output as JSON [useReq] *(static-check)*
  Update SRS-620 and DEFAULT_STATIC_CHECK so the default Python bandit checker runs 'bandit -f json --tests B602,B605,B606,B506', producing a JSON report instead of plain text while keeping the pyright/ruff/bandit order. Synchronize the static-check report and audit pinning tests and the README defaults table; regenerate REFERENCES.md.
- BREAKING CHANGE: wrap checker output in markdown code fences [useReq] *(static-check)*
  Command-report blocks of static-check/files-static-check now emit the
  captured checker stdout+stderr between ``` fences immediately after the
  SRS-673 header (SRS-689), omit fences for empty output (SRS-700), print
  the Result line after the fenced evidence (SRS-688), and close each
  block with exactly one blank line (SRS-701). Updates SRS, unit tests,
  WORKFLOW.md, and REFERENCES.md accordingly.
- BREAKING CHANGE: embed scan-type token in command-report headers [useReq] *(static-check)*
  SRS-673 headers now render as '# Static-Check(Command[<cmd>] (<scan-type>)): <argv>'.
  New SRS-699 maps the token: scan-by-config (config-file dispatch), scan-by-dir (directory dispatch), scan-by-file (per-file dispatch).
  static_check.py adds SCAN_TYPE_* constants and threads scan_type through _execute/_render_block per execution path.
  Unit tests and the activation SRS-673 header regex updated to the new format; behavior otherwise preserved.
  Docs updated: REQUIREMENTS.md (SRS-673 + SRS-699), WORKFLOW.md call-traces, REFERENCES.md regenerated.
- Emit command-report checker output after Result blank line [useReq] *(static-check)*
  SRS-688/SRS-689 reworded: command-report blocks print the SRS-673 header, then the Result: OK/Result: ERROR line, then exactly one blank line, and finally the checker stdout+stderr output when non-empty as the last lines of the block with no trailing blank line, on pass and on fail. StaticCheckBase._render_block emission order updated accordingly; SRS-676 unit-test exact-output assertions and static-check/cli docstrings updated; WORKFLOW.md call-trace nodes updated.
- fail activation tests on missing checkers instead of skipping [useReq] *(static-check)*
  Replace the SRS-693 skip gate with a hard failure gate (SRS-693, SRS-698):
  when the pre-flight audit resolves any configured checker as not installed,
  every gated activation test fails with an English diagnostic naming the
  missing tools and declaring their installation as the only recovery. Add
  missing_checker_labels/pre_flight_failure_message helpers, the stable
  PRE_FLIGHT_DIAGNOSTIC_PREFIX, TestPreFlightFailureDiagnostic mocked contract
  tests, and enforce the gate in setUp. Fix fixture cwd-escape robustness so
  subTest rounds never rmtree the process cwd. Update REQUIREMENTS.md 5.6.
- add 20-language external checker activation integration tests [useReq] *(static-check)*
  Add tests/test_static_check_activation.py (SRS-690..SRS-697) verifying unmocked
  static-check and files-static-check external command activation across all 20
  canonical languages: pre-flight audit gate (Installed=yes for every entry,
  SRS-693), SRS-655 priority coverage via SRS-673 headers (config-file once per
  run, scan-by-dir once per scan root, per-file once per selected file, SRS-694),
  complete multi-entry execution coverage (SRS-695), files-static-check per-file
  dispatch including scan-by-dir entries and crate-level cargo argv (SRS-696),
  and SRS-674 exit-code consistency (SRS-697). Add fixture project under
  tests/fixtures/static_check_activation with per-language sources under src/
  and tests/ roots plus Cargo.toml, tsconfig.json, eslint.config.cjs (SRS-691,
  SRS-692). Extend usereq/docs/REQUIREMENTS.md section 5.6 with SRS-690..697.
- Print command-report Result line after captured checker output [useReq] *(static-check)*
  static-check and files-static-check command-report blocks now print
  "Result: OK"/"Result: ERROR" after the captured checker output,
  followed by exactly one blank line: SRS-673 markdown comment header,
  checker stdout+stderr when non-empty, Result line, one blank line.
  Requirements: SRS-688 and SRS-689 reworded for the new emission order.
  Tests: SRS-676 exact-output assertions updated (2121 passed).
- Render command-report blocks as markdown comment header with Result line [useReq] *(static-check)*
  static-check and files-static-check now render every executed checker
  invocation as the markdown comment header
  "# Static-Check(Command[<cmd>]): <argv joined by single spaces>"
  followed by "Result: OK" or "Result: ERROR" resolved from the checker
  exit code, then the checker output when non-empty, then one blank line.
  Requirements: SRS-673 updated; new atomic requirements SRS-688 and
  SRS-689 added. Tests: SRS-676 command-report assertions updated.
- BREAKING CHANGE: use ~/.config/cli-usereq global config and migrate .req/config.json [useReq] *(config)*
  Rename the user-global configuration directory from ~/.config/usereq/ to ~/.config/cli-usereq/ (SRS-387 and every path reference).; Add one-time migration of a legacy <prj-base>/.req/config.json into the global file when a command validates --prj-base: canonical keys replace stored values, other keys are preserved, result validated and written atomically before the legacy file is removed; invalid legacy content exits 11 leaving both files unchanged (SRS-678..SRS-684).; Relax SRS-388 to permit only the migration read of per-project configuration; no legacy value conversion and no old-path fallback.; Update tests (tests/test_cli.py, tests/test_config_cli.py, tests/test_static_check.py), README.md, scripts/test-install.sh, WORKFLOW.md, REFERENCES.md.
- BREAKING CHANGE: remove embedded Dummy/Pylance/Ruff modules for PATH Command checkers [useReq] *(static-check)*
  Replace the bundled Pylance/Ruff modules with the Command defaults
  `pyright --outputjson` and `ruff check` resolved on the user PATH (SRS-620);
  make StaticCheckBase abstract (SRS-669), Command the only module, and
  test-static-check `command <cmd>`-only (SRS-668). static-check and
  files-static-check print every executed command, its output, and one
  blank line (SRS-673) and exit 0 when no checker or source is available
  (SRS-674). pyright receives no exclusion tokens (SRS-590). Move ruff and
  pyright to the dev dependency group (SRS-338, SRS-666). Retire
  SRS-241/242/243/339/341; add SRS-666..SRS-677; update tests, README,
  WORKFLOW.md, REFERENCES.md.

## [0.76.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.75.0..v0.76.0) - 2026-11-30
### ⛰️  Features
- copy node_modules into worktree like .venv [useReq] *(git-wt-create)*
  SRS-664: seed --prj-base/node_modules into the created worktree with
  SRS-335 semantics (relative path preserved, absent source skipped, no
  --git-base fallback) and roll back on post-create failure.
  SRS-460/README: document .venv and node_modules as --prj-base copy
  sources. Tests (SRS-665): add node_modules copy/skip/no-git-base-source
  cases in tests/test_cli.py; update SRS-461/SRS-330 test requirements and
  the git-wt-create call-trace in WORKFLOW.md. Suite: 2126 passed.
- Add static-check installation audit subcommand [useReq] *(install-audit)*
  Add SRS-621..SRS-628: bare install-audit subcommand executable without --prj-base, optional --prj-base audit context, static-check entry loading with SRS-424 default resolution, per-entry installation resolution reusing the SRS-427 availability probes, and one Language/Static-Check/Installed audit table grouped by canonical language with stable exit code 0.
  Add SRS-629 README command documentation and SRS-630 unit tests (tests/test_cli.py::TestInstallAuditCommand, 8 cases). Update WORKFLOW.md PROC:main call trace and regenerate REFERENCES.md.
- Update req-static-check commnad.
- Update prompts with skills.
- add --write-config command persisting missing schema defaults [useReq] *(config)*
  Add the --write-config configuration command (SRS-593..SRS-597) that
  persists the schema default of every canonical top-level parameter
  missing from ~/.config/usereq/config.json without ever altering stored
  values, bootstraps an absent file from defaults, validates the merged
  payload per SRS-530, and writes through the SRS-531 atomic writer only
  when keys are missing.
  Extend the SRS-519 exclusive command list, add config_cli
  handle_write_config and CLI dispatch/help, add SRS-598 unit tests in
  tests/test_config_cli.py, and update WORKFLOW.md/REFERENCES.md traces.
- Update prompts.
- Update prompts.
- Update prompts.
- Update prompts.
- Update gitalias config.
- add scripts/clean.sh removing build.sh artifacts [useReq] *(scripts)*
  REQUIREMENTS: add SRS-559..SRS-564 (section 3.5.3 Build Cleanup Script)
  defining scripts/clean.sh root resolution, git pre-flight, untracked
  dist/ entry removal with empty-dist cleanup, build/ and src/*.egg-info
  removal, git-tracked preservation warnings, summary and exit semantics;
  add SRS-565 mandating tests/test_clean_script.py coverage.
  scripts/clean.sh: stage orchestrator mirroring build.sh semantics with
  environment/dist-cleanup/intermediate-cleanup/summary stages.
  tests: test_clean_script.py covers untracked removal, git-tracked
  preservation for dist/build/egg-info targets, and no-op execution.
  docs: WORKFLOW.md gains the PROC:clean-sh execution unit.
- Update prompts.

### 🐛  Bug Fixes
- Verify rounded borders and double-line separator on every CLI table [useReq] *(tables)*
  Close the SRS-639 verification gap: show-generated tables (Active Configuration, Providers, Installation Status, Static Checks) had no rounded-corner/double-separator assertions, and the installation-table test did not verify the SRS-638 single-line inter-row separators nor the absence of square-corner glyphs (U+250C/U+2510/U+2514/U+2518). Runtime behavior already complies with SRS-636..SRS-638 since commit 31feea2 migrated cli._render_simple_table, cli._format_install_table and config_cli.format_table to src/usereq/table_style.py composers; the user-reported square-corner installation table matches the pre-31feea2 renderer. No src/ changes; tests/test_cli.py only. Verified: canonical static-check exit 0, full pytest suite 2103 passed.
- Update .gitignore file.
- align stale tests with SRS-614 empty payload [useReq] *(static-check)*
  Commit 8e4dd1b implemented SRS-614..SRS-617 (static-check prints the
  canonical empty-static-check payload and exits 0 on zero selected source
  files), leaving two stale tests asserting the removed ReqError behavior.
  test_static_check_no_source_files_emits_empty_directive asserts exit 0
  with [STATUS]: SUCCESS and [STATIC_CHECK_RESULT]: NO_SOURCE_CODE_DETECTED.
  test_static_check_fail_propagates_exit_code pins the git ls-files
  selection via subprocess.check_output so the subprocess.run checker mock
  (which shadows check_output's internal run call) cannot empty the
  selection; SRS-257 exit-1 propagation is now genuinely exercised.
  Regenerated usereq/docs/REFERENCES.md via req-references.; Full suite: 2089 passed, 11 subtests passed; req-static-check clean.
- Update .galias.conf file.
- remove obsolete option guidance [useReq] *(prompts)*
- align update commit subject with canonical format and versions [useReq] *(prompts-update)*
  Compose the bundled-prompts update commit subject as
  "change(prompts): Update bundled prompts from <previous_version> to
  <new_version> [useReq]" so the commit text carries the previous and new
  CLI-Prompts version numbers directly in the subject line, preserving
  SRS-601..SRS-604. Update tests/test_prompts_update.py contract
  assertions and the WORKFLOW.md prompts-update runtime model.
- compose update commit with canonical subject and version numbers [useReq] *(prompts-update)*
  Compose the bundled-prompts update commit with the canonical repository
  subject "change(prompts-update): auto-update bundled prompts and commit
  version bump [useReq]" and state in the commit message that the bundled
  prompts and document templates were updated from the previous CLI-Prompts
  version to the new version, including both version numbers (SRS-601,
  SRS-602 preserved). Add tests/test_prompts_update.py reproducer contract
  tests; WORKFLOW.md prompts-update runtime model updated.
- print git-check failure to stdout per SRS-312 [useReq] *(cli)*
  SRS-312: run_git_check now prints 'ERROR: Git status unclear!' to
  stdout before raising ReqError (stderr forwarding unchanged); test
  updated to assert stdout output (tests/test_cli.py).
  SRS-412: add parser-rejection tests for legacy --prefixed analysis
  command forms in tests/test_files_commands.py.
  SRS-247: add explicit no-.venv-probing tests for StaticCheckPylance
  and StaticCheckRuff in tests/test_static_check.py.
  Update WORKFLOW.md git-check node; regenerate REFERENCES.md.; Touched files re-emitted in ruff-format canonical form (AST-neutral).
- Update workflow prompt.
- switch non-PyPI install back to PyPI on --upgrade [useReq] *(upgrade)*
  run_upgrade probes the installed uv tool receipt through 'uv tool dir'
  and appends --force when the requirement source is git/URL/path
  plain --upgrade after --upgrade --develop now downgrades to the PyPI
  production release instead of re-resolving the git source
  registry-sourced installs keep the unchanged SRS-343 command; add installed-source probe and source-switch regression tests; refresh README upgrade wording, WORKFLOW.md call-trace, REFERENCES.md
- request latest PyPI version during --upgrade [useReq] *(upgrade)*
  append --upgrade to 'uv tool install cli-usereq' so an existing tool
  environment stops reusing the already-installed version
  keep the SRS-509/SRS-510 forced reinstall command and the develop
  git-source command unchanged, since both already re-resolve the target
  add reproducer test asserting the upgrade command requests a newer
  version; align related command assertions in test_cli.py
  document the --upgrade flag in README and refresh WORKFLOW/REFERENCES
- propagate stage failures and fix packaging metadata [useReq] *(build)*
  scripts/build.sh: run stages unconditionally under set -e; EXIT trap reports the failing stage (SRS-551).; scripts/build.sh: failed dist/ pruning now aborts before compile instead of being masked (SRS-548).; scripts/build.sh: add intermediate-cleanup stage removing untracked gitignored src/*.egg-info (SRS-548).; scripts/build.sh: artifact-verification fails with a diagnostic when dist/ is absent (SRS-550).; pyproject.toml: PEP 639 license "GPL-3.0-only" with license-files; setuptools>=77.0.0 floor.; pyproject.toml: pytest moved to [dependency-groups].dev; ruff and pyright stay runtime (SRS-264, SRS-338).; uv.lock regenerated; MANIFEST.in and setup.py exclude generated egg-info from the sdist.; .gitignore re-includes MANIFEST.in; tests/test_build_script.py adds reproducers; manifest tests extended.; Requirements SRS-546..SRS-551, SRS-272..SRS-274, SRS-435..SRS-437, SRS-454 unchanged and satisfied.
- refresh uv index cache so upgrade installs latest version [useReq] *(run-upgrade)*
  run_upgrade() executed 'uv tool install cli-usereq --force', which re-resolves
  from cached simple-index data and reinstalls the previously resolved version
  (reproduced: 0.74.0 reinstalled while PyPI latest was 0.75.0). Append
  '--refresh' so resolution always reads fresh PyPI index data (SRS-343/SRS-440).
  Add failing-then-passing reproducer and update strictly related exact-command
  assertions in test_update_check.py and test_cli.py; align README and
  WORKFLOW/REFERENCES docs.

### 🚜  Changes
- Update bundled prompts from v0.38.17 to v0.38.18 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.17 to v0.38.18.
- BREAKING CHANGE: rename set-dir, git, docs, test-static-check commands to bare forms [useReq] *(cli)*
  SRS-657..SRS-663: set-docs-dir, set-src-dir, set-tests-dir,
  test-static-check, git-check, docs-check, git-wt-name, git-wt-create,
  and git-wt-delete become bare subcommand tokens; legacy --prefixed
  forms are no longer parsed (SRS-658); base arguments are accepted
  before and after each token (SRS-659); inline help and static-check
  diagnostics reference only the bare names (SRS-660, SRS-661).
  Update REQUIREMENTS.md command-surface and test requirements, README.md,
  packaged prompt resources, the req.sh smoke script, and CLI unit tests;
  regenerate WORKFLOW.md dispatch order and REFERENCES.md.
- add config-file scan priority with tsc tsconfig dispatch [useReq] *(static-check)*
  Add SRS-649..SRS-656: config-file scan capability table, single
  project-scoped dispatch executed with the prj-base working directory,
  per-entry dispatch priority (config-file scan, directory scan,
  per-file scan), missing-config-file stderr warning with per-file
  fallback, and tsc fallback parameters.
  Default TypeScript entry becomes tsc --noEmit; the specialized
  -p tsconfig.json and fallback arguments live in static_check.py.
  Add the project-managed tsconfig.json and un-ignore it.; Update unit tests for the new default, dispatch, and fallback paths.
- dispatch scan-by-dir entries per qualifying root without per-file verification [useReq] *(static-check)*
  REQUIREMENTS: revise SRS-588 (root qualification: exists as directory and
  contains at least one selected source file, no per-language file gate);
  add SRS-646 (scan-by-dir-true entries dispatch exclusively through SRS-588
  root invocations, never per selected file), SRS-647 (the SRS-256 algorithmic
  file selection feeds only emptiness, target selection, per-file dispatch,
  and dir-entry collection), SRS-648 (crate-level Command dispatch skips
  roots whose directory chain has no Cargo.toml manifest).
  src: run_project_static_check_cmd now emits the SRS-614 directive before
  any dispatch on empty selection, collects scan-by-dir-true entries during
  the per-file pass, and dispatches them after it as recursive root
  invocations over qualifying roots; static_check adds
  entry_directory_scan_allows_root.
  docs: WORKFLOW call-traces and REFERENCES regenerated.
- skip unavailable checkers and reuse audit resolution [useReq] *(static-check)*
  SRS-428: configured-but-unavailable static checkers are now skipped
  silently (no output, no failure) and dispatch continues with the next
  configured entry for per-file and directory invocations.
  SRS-427/SRS-645: Command checker pre-flight resolves cmd through the
  SRS-643 audit resolution (shutil.which plus <prj-base>/node_modules/.bin
  fallback); fallback-resolved commands execute the resolved binary path
  while PATH-resolved commands keep the literal <cmd> form (SRS-244).
  Tests: pre-flight suite updated to skip semantics; new SRS-645 fallback
  coverage for per-file and directory dispatch.
  Docs: REQUIREMENTS/WORKFLOW/REFERENCES updated.
- add --ignoreConfig to TypeScript tsc static-check defaults [useReq] *(config_schema)*
  Update SRS-619 to encode --ignoreConfig in the default TypeScript tsc
  invocation and synchronize DEFAULT_STATIC_CHECK in config_schema.py so
  per-file dispatch runs tsc --noEmit --ignoreConfig <file>. Realign the
  default-resolution and audit expectations in tests/test_static_check.py
  and tests/test_cli.py (SRS-429/SRS-624). Verified: req-static-check
  clean; uv run pytest 303 passed.
- resolve project-local node_modules checkers in audit [useReq] *(audit)*
  SRS-643: when --prj-base is provided, Command entry installation resolution
  probes <prj-base>/node_modules/.bin/<cmd> as an executable regular file
  after the authoritative shutil.which(cmd) PATH lookup.
  SRS-624/SRS-640: audit resolution and Installed yes/no semantics now
  delegate to _resolve_command_installation; PATH behavior preserved.
  SRS-644: unit tests cover the local-bin fallback yes and the no case
  when neither PATH nor the local bin resolves.
  WORKFLOW.md call-trace and REFERENCES.md regenerated.
- Add SRS-641/642 table glyph vocabulary requirements and constants [useReq] *(tables)*
  Encode the canonical CLI table glyph vocabulary in the SRS: SRS-641 restricts every structural character of every CLI-generated table to the base set (U+256D/U+256E/U+2570/U+256F/U+2502/U+2500/U+252C/U+2534/U+251C/U+253C/U+2524) plus the separator set (U+2550/U+2564/U+2567/U+255E/U+256A/U+2561); SRS-642 bounds table style requirements to structural glyphs, imposing no color or font constraint on cell content (SRS-049 border coloring unaffected).
  Implement TABLE_BASE_GLYPHS, TABLE_SEPARATOR_GLYPHS and TABLE_STRUCTURAL_GLYPHS in src/usereq/table_style.py as the machine-readable anchor of SRS-641, with reserved junctions U+2564 and U+2567 documented as unused by current composers.
  Verified: end-to-end glyph scan over install, show, audit, --print and --info surfaces reports zero glyphs outside the vocabulary; full pytest suite 2103 passed; req-static-check clean.
- Add clang-tidy default for C/C++ and fail-on-warning clippy for Rust [useReq] *(static-check)*
  Update SRS-425 and SRS-618 default C/C++ checkers with Command clang-tidy -checks=-*,clang-analyzer-*,cert-*; Update SRS-631 default Rust clippy invocation to cargo clippy -- -D warnings; Extend DEFAULT_STATIC_CHECK C, C++, and Rust default entries accordingly; Align tests/test_static_check.py and tests/test_cli.py default and audit expectations; Regenerate usereq/docs/REFERENCES.md symbol index
- Print full checker command with params in audit Static-Check column [useReq] *(audit)*
  The req audit Static-Check cell now renders the complete Command entry
  invocation: the cmd token followed by every params element in stored
  order, space separated (SRS-627); the Installed yes/no cell rendering is
  split into the new SRS-640. run_audit documentation and the WORKFLOW.md
  audit call-trace nodes were aligned, and tests/test_cli.py gained HDT
  coverage for the complete-command rendering with the SRS-424 default
  entries asserted as full commands (SRS-630).
- Render all CLI tables with rounded borders and double-line header separator [useReq] *(tables)*
  Add SRS-636..SRS-638 requiring rounded corner borders and the double-line header-to-content separator for every CLI-generated table, plus test requirement SRS-639.
  Introduce src/usereq/table_style.py as the single canonical glyph set and border composer module (top_border, header_separator, row_separator, bottom_border, TABLE_BORDER_GLYPHS).
  Migrate cli._render_simple_table, cli._format_install_table, cli._colorize_table_border and config_cli.format_table to the shared style; extend bright-red border colorization to the new glyphs (SRS-049).
  Update table golden strings and add glyph assertions in tests/test_config_cli.py and tests/test_cli.py.
- add cargo crate-level dispatch and Rust clippy/geiger defaults [useReq] *(static-check)*
  SRS-631: Rust defaults to cargo clippy and cargo geiger Command entries.
  SRS-632/SRS-633/SRS-634: crate-level dispatch for Command cargo entries anchored through the subprocess working directory, without input/target paths or fixture-exclusion flags (cargo native manifest discovery).
  SRS-584/SRS-589: cargo joins the directory-scan capability set; directory targeting may use the subprocess cwd for cargo. SRS-424 enumerates the full default set.
  SRS-635: unit tests for capability defaults, command composition, cwd anchoring, and Rust default resolution; WORKFLOW.md and REFERENCES.md synchronized.
- Audit only Command static-checks with bare cmd labels [useReq] *(audit)*
  Restrict the audit subcommand to Command-type static-check entries: internally implemented modules (Dummy, Pylance, Ruff) are no longer audited and do not appear in the table, and the Static-Check cell renders the bare cmd token resolved through the SRS-427 shutil.which probe.
  Update SRS-624/SRS-625/SRS-627/SRS-630 scope, README audit documentation, WORKFLOW.md call trace (audit_static_check_installation/_audit_command_entry_installation), and align unit tests (295 passed).
- Rename install-audit subcommand to audit [useReq] *(audit)*
  Rename the install-audit bare subcommand to audit across the CLI parser, main dispatch, run_install_audit-to-run_audit symbol, README command documentation, and unit tests; no legacy alias is kept.
  Update the SRS-621..SRS-630 command token, the WORKFLOW.md PROC:main call trace (run_audit), and regenerate REFERENCES.md; tests updated to the audit invocation (295 passed, 11 subtests).
- Update bundled prompts from v0.38.16 to v0.38.17 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.16 to v0.38.17.
- Update bundled prompts from v0.38.15 to v0.38.16 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.15 to v0.38.16.
- extend default static-check tool coverage [useReq] *(static-check)*
  Update REQUIREMENTS (SRS-425/SRS-426, add SRS-618..SRS-620, extend SRS-264/SRS-338 with bandit runtime dependency) and synchronize DEFAULT_STATIC_CHECK in config_schema.py: add Command flawfinder (--minlevel=3 --error-level=3) to C/C++, Command eslint to JavaScript, Command bandit (--tests B602,B605,B606,B506 RCE-class gate) to Python, and Command tsc --noEmit to TypeScript defaults. Rust/Go defaults intentionally omitted: cargo clippy is incompatible with the dispatch contract and go vet per-file dispatch fails on module-less external imports (experimental evidence). Synchronize tests/test_static_check.py default-resolution assertions (SRS-429). Verified: static-check exit 0, uv run pytest 2089 passed.
- Update bundled prompts from v0.38.14 to v0.38.15 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.14 to v0.38.15.
- Update bundled prompts from v0.38.12 to v0.38.14 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.12 to v0.38.14.
- Update bundled prompts from v0.38.11 to v0.38.12 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.11 to v0.38.12.
- Update bundled prompts from v0.38.10 to v0.38.11 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.10 to v0.38.11.
- Update bundled prompts from v0.38.9 to v0.38.10 [useReq] *(prompts)*
  Updated bundled prompts and document templates from CLI-Prompts version v0.38.9 to v0.38.10.
- BREAKING CHANGE: always emit line numbers and extract find code as-is [useReq] *(compress-find)*
  SRS-605..SRS-608: files-compress/compress/files-find/find unconditionally emit <n>: source line-number prefixes; the --enable-line-numbers option and all with/without numbering branches are removed from CLI parsers and from compress_source, compress_file, compress_files, format_construct, find_constructs_in_files.; SRS-609: files-find/find now copy matched construct lines as-is (comments, docstrings, whitespace preserved) instead of stripping comments; compress keeps its comment-removal pipeline.; SRS-610/SRS-611: README.md and CLI inline help document default line-numbered output; bundled prompt templates no longer reference the removed flag.; SRS-612/SRS-613: new and updated unit tests verify original line-number prefixes and as-is extraction.
- require strictly greater upstream version for update [useReq] *(prompts-update)*
  Tighten the bundled-prompts update gate to proceed only when the
  resolved CLI-Prompts version compares strictly greater than the stored
  marker; equal versions now abort without modifications (SRS-599
  updated; SRS-600 tuple comparison and unknown-marker proceed preserved).
  Add behavioral gate tests to tests/test_prompts_update.py; update
  REQUIREMENTS.md and WORKFLOW.md runtime model.
- auto-update bundled prompts and commit version bump [useReq] *(prompts-update)*
  Replace the interactive Y confirmation with an automatic version gate proceeding when the resolved release version compares greater than or equal to the stored marker (numeric tuple comparison; abort with an English stderr diagnostic when lower).
  After a successful synchronization, stage exactly the prompts directory, templates directory, and version marker and create one path-limited commit on the current branch stating the previous and new version numbers (English notice with exit 0 when no differences exist; non-zero exit when commit creation fails with content). Requirements: SRS-377 modified, SRS-599..SRS-604 added; WORKFLOW.md prompts-update unit updated.
- BREAKING CHANGE: add scan-by-dir recursive directory-scan mode [useReq] *(static-check)*
  Add SRS-584..SRS-592: per-entry optional scan-by-dir flag with capability-based defaults (Pylance, Ruff, cppcheck, eslint, ruff, pyright).
  static-check project scan dispatches one recursive checker invocation per configured root (src-dir entries plus tests-dir) for scan-by-dir-true entries; per-file dispatch otherwise.
  Exclude tests fixtures from directory scans via module-native flags (--exclude, -i, --ignore-pattern).
  files-static-check ignores scan-by-dir and always dispatches per explicit file.
  Schema gains the scan-by-dir entry field with cross-field capability validation; requirements, workflow, references, and tests updated together (SRS-542).
- emit empty-references directive when no source files [useReq] *(references)*
  add SRS-581/SRS-582 for the empty-references system-directive payload; add SRS-583 regression coverage in tests/test_files_commands.py; print the canonical directive and exit 0 when no supported source file is selected; document the empty-selection branch in WORKFLOW.md and regenerate REFERENCES.md
- clean old-version dist artifacts before build [useReq] *(build-script)*
  update SRS-548 and SRS-568 to remove git-tracked old-version dist/ artifacts; add SRS-578/579/580 for pyproject.toml project name/version resolution,
  pre-compile dist/ removal ordering, and the no-version fallback
  resolve project name/version from pyproject.toml and classify dist/ entries
  in scripts/build.sh before the compile stage
  keep current-version tracked dist/ content and warn on each preserved target; refresh WORKFLOW.md build-sh role, lifecycle, and call-trace nodes
- build in temp dir and stop touching dist [useReq] *(pre-release-check)*
  SRS-476/SRS-574: build sdist+wheel in a mktemp directory via frozen-lock build; SRS-477: verify artifacts inside the temporary build directory only; SRS-556: never create, read, delete, modify, or verify any dist/ entry; SRS-481/482/483/484: confine intermediates to temp dir and clean them on exit; SRS-558: refactor pre-release tests to assert dist/ independence; docs: update REQUIREMENTS.md and WORKFLOW.md for the new contract
- remove pre-existing dist artifacts before build [useReq] *(pre-release-check)*
  REQUIREMENTS: add SRS-574/SRS-575 pre-build dist removal and verification, SRS-576 tests, SRS-577 build.sh bootstrap ordering; pre-release-check.sh: new dist-preparation and dist-verification stages replicating build.sh untracked cleanup with git-tracked preservation; build.sh: document bootstrap dist removal ordering; tests: cover pre-build removal ordering, tracked preservation, and verification failure
- make dist artifacts optional and commit builds [useReq] *(release-workflow)*
  Requirements: remove SRS-128 and SRS-571, make SRS-129/SRS-130/SRS-432/SRS-433 conditional on artifacts present in dist/, retarget SRS-573.
  Workflow: detect optional pre-built dist artifacts, conditionally attest provenance and upload assets, gate PyPI publication on master reachability and artifact presence, and never fail on absent artifacts.
  Artifacts: commit the cli-usereq 0.75.3 sdist and wheel generated by scripts/build.sh.
  Tests: cover optional artifact detection and conditional release gating.
- publish pre-built dist artifacts without build [useReq] *(release-workflow)*
  Requirements: replace SRS-128 build behavior, retarget SRS-432/SRS-433 to pre-built dist artifacts, trim SRS-456/SRS-457 action floors, add SRS-571/SRS-572/SRS-573.
  Workflow: checkout tagged commit dist/, verify sdist and wheel presence, attest provenance, create GitHub Release, and publish to PyPI via OIDC; remove build, toolchain setup, artifact upload/download, build.sh, and pre-release-check.sh stages.
  Tests: cover pre-built artifact verification and absence of build stages.
- integrate cleanup into build.sh and remove clean.sh [useReq] *(build)*
  Requirements: replace SRS-548 dist/ policy, add SRS-566..SRS-570, retire build cleanup script SRS-559..SRS-564, retarget SRS-565.
  Build script: remove every non-git-tracked dist/ entry of every version, prune build/ and src/*.egg-info before and after compile, preserve git-tracked targets with warnings, print artifact plus cleanup summary.
  Tests: retarget build-script coverage and delete clean-script suite and script.
- Version dist/ artifacts in git and keep tracked entries on cleanup [useReq] *(pre-release-check)*
  .gitignore: re-include dist/ and dist/**/* in the include section; remove the dist/* exclusion; Requirements: update SRS-481..SRS-483, SRS-553, SRS-554; add SRS-555, SRS-556, SRS-557, SRS-558; pre-release-check.sh: remove only untracked dist/ entries, preserve git-tracked ones, rmdir empty dist/; Tests: pin .gitignore dist/ rules, verify tracked dist/ preservation, re-ignore stale fixtures in build tests
- add scripts/build.sh and delegate pre-release build stage *(release)*
  Add scripts/build.sh: root resolution, uv gate, gitignored-only dist/
  pruning preserving tracked files, canonical frozen-lock sdist/wheel
  build into dist/, artifact verification, and artifact summary
  (SRS-546..SRS-551)
  pre-release-check.sh build stage now delegates to scripts/build.sh
  and independently verifies artifact presence (SRS-476, SRS-477)
  .gitignore: keep inverse exclusion strategy, make dist/ traversable
  via !dist/ and ignore dist contents through targeted dist/* rule
  (SRS-552..SRS-554)
  Update pre-release sandbox tests to copy executable build.sh; Update SRS, WORKFLOW runtime model, and REFERENCES
- add schema-driven configuration CLI with deterministic tree rendering [useReq] *(config)*
  Add canonical configuration schema module driving defaults, validation,
  path resolution, rendering, and help for the global config.json.
  Add --print, --info, --print-raw, --get, --set, --unset with typed
  parsing, atomic persistence, and JSON-only reads.
  Add one shared recursive tree renderer with attached detail lines and
  measured Unicode tables; keep --print-raw byte-preserving.
  Update REQUIREMENTS, WORKFLOW, REFERENCES, and add configuration CLI tests.
  SRS-519..SRS-545
- align --ver version output into three aligned columns [useReq] *(core)*
  Rewrite SRS-441: --ver/--version prints exactly three stdout lines
  (installed, PyPI latest, GitHub latest) in fixed order.
  Add SRS-518: each line label is left-justified in an 18-character
  field followed by ': <version>' so version numbers align.
  maybe_print_version now renders 'Current Installed', 'Latest @ PyPI',
  'Latest @ GitHub' labels via VERSION_REPORT_LABEL_WIDTH constant.
  Update tests/test_update_check.py expectations (SRS-444) and sync the
  README --ver flag description (SRS-352).
- print compact lexical resource report after install [useReq] *(cli)*
  Requirements: add SRS-513..SRS-517 and retarget SRS-049 to the new resource report.
  cli.py: print Guidelines and Templates directory paths each followed by one line of bare file names after installation; every reported path, including HOME, is lexical and never resolves symbolic links.
  tests: switch guideline enumeration to bare-name helpers and add resource-report and symlink-lexical coverage.
  docs: update WORKFLOW call traces and regenerate REFERENCES.
- add --force auxiliary flag to --upgrade for full reinstall [useReq] *(cli)*
  REQUIREMENTS: modify SRS-343/SRS-452/SRS-444 and add SRS-508..SRS-512
  defining --upgrade --force full download/reinstall (uv --force
  --reinstall --refresh) for PyPI and GitHub develop channels
  src/usereq/cli.py: run_upgrade(force=...) composes standard vs forced
  uv commands; --force parsed and dispatched by main; inline help updated
  tests: test_update_check.py and test_cli.py cover standard/forced
  commands, parser acceptance, help documentation, and main dispatch
  docs: README.md upgrade sections and flag list updated; WORKFLOW.md
  run_upgrade node updated; REFERENCES.md regenerated
- never follow symlinks in prompt token substitution [useReq] *(skill-install)*
  Add SRS-504..SRS-507: %%GUIDELINES_FILES%% enumeration excludes
  symbolic-link entries via scandir with follow_symlinks disabled;
  %%GUIDELINES_PATH%%/%%TEMPLATE_PATH%% render lexical packaged paths
  (RESOURCE_ROOT no longer resolves symlinks); %%DOC_PATH%%/%%SRC_PATHS%%/
  %%TEST_PATH%% render configured values without filesystem resolution.
  Add four symlink unit tests; update WORKFLOW/REFERENCES accordingly.

### ✨  Refactor
- Harden sdist contents and package list [useReq] *(packaging)*
  pyproject.toml: explicit [tool.setuptools] packages covering usereq.resources, .guidelines, .prompts, .templates removes the four setuptools absent-package warnings.; MANIFEST.in: prune tests from the sdist (non-runtime) and include uv.lock for reproducible rebuilds (SRS-055).; setup.py retained: its SdistWithoutEggInfo override is required; without it SOURCES.txt leaks egg-info into the sdist.; Wheel file set unchanged (45 entries); sdist 79 -> 54 entries; no requirement changes.

### 📚  Documentation
- align req extraction guidance *(prompts)*

### ◀️  Revert
- Roll back branch to 541472ba (541472babc4f5075d1a939f822fb9045c497f477).
- Roll back branch to 2ee25abe (2ee25abebbda099e93687b152f6542ff2f57732a).

## [0.75.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.74.0..v0.75.0) - 2026-11-09
### 🚜  Changes
- substitute directory tokens from configured values [useReq] *(skill-install)*
  Amend SRS-095/SRS-359 and add SRS-500..SRS-503: install-time skill
  substitution now renders %%DOC_PATH%%, %%SRC_PATHS%%, and %%TEST_PATH%%
  from docs-dir/src-dir/tests-dir values persisted by --set-*-dir commands,
  defaulting to usereq/docs, src, and tests when unset.
  Add three unit tests covering configured and default substitution.
  Update WORKFLOW.md, REFERENCES.md, and README.md accordingly.
- point skill token substitution at packaged resources [useReq] *(skill-install)*
  Amend SRS-095/SRS-360 and add SRS-498/SRS-499: GUIDELINES_DIR and
  %%TEMPLATE_PATH%% now derive from the running installation's packaged
  resources/guidelines and resources/templates directories.
  Substitute %%TEMPLATE_PATH%% at install time via new templates_dir().
  Update tests/test_cli.py token assertions for packaged resource paths.
  Update WORKFLOW.md, REFERENCES.md, and README.md accordingly.

## [0.74.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.73.0..v0.74.0) - 2026-11-09
### ⛰️  Features
- Update prompts.
- add cli-usereq console-script entry point [useReq] *(packaging)*
  pyproject.toml [project.scripts] now deploys a third console script, cli-usereq = usereq.cli:main, alongside req and usereq (SRS-454).; SRS-454 updated: the exact entry-point set is req, usereq, and cli-usereq, all bound to usereq.cli:main; Section 1.2 primary-interface line lists cli-usereq.; Wheel verification: dist-info entry_points.txt exposes exactly the three console scripts bound to usereq.cli:main.; WORKFLOW.md PROC:main lifecycle records the new cli-usereq process invocation name.; Full pytest suite green (1972 passed); static-check clean; no src code changes required.

## [0.73.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.72.0..v0.73.0) - 2026-11-09
### ⛰️  Features
- distribute full resources tree incl. guidelines [useReq] *(packaging)*
  Package-data now enumerates resources/guidelines/*, resources/prompts/*, resources/templates/*, and resources/prompts-version.txt so installation distributes the whole src/usereq/resources tree (SRS-272).; SRS-274 now mandates every file under src/usereq/resources/ in sdist and wheel, replacing the operation-required subset wording.; New SRS-497: guideline documents are bundled as package data under src/usereq/resources/guidelines with at least one non-hidden file.; Build verification: wheel packages 25/25 resources files (4 guidelines + 16 prompts + 4 templates + version marker); sdist includes the guidelines directory.; Section 1.4 evidence tree extended with the guidelines/ directory.
- Add guidelines dir.

## [0.72.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.71.0..v0.72.0) - 2026-11-09
### ⛰️  Features
- Update prompt files.

### 🚜  Changes
- sync upstream templates into bundled templates [useReq] *(prompts-update)*
  Root cause: prompts-update.sh synchronized only upstream src/prompts, so the new CLI-Prompts template Agentic_Text_Authoring_Guidance.md was never downloaded.; Add TEMPLATES_SOURCE_REL/TEMPLATES_TARGET_REL full-synchronization stage for src/templates into src/usereq/resources/templates (new SRS-496).; Extend SRS-380 write-scope to src/usereq/resources/templates.; Bundled templates realigned with CLI-Prompts v0.36.0: Agentic_Text_Authoring_Guidance.md added; Document_Source_Code_in_Doxygen_Style.md and Requirements_Template.md refreshed.; Functional proof: prompts re-sync idempotent (16 files, zero diff), templates synced (4 files), release marker stays v0.36.0; full pytest suite 1972 passed.
- rename bundled docs resources to templates [useReq] *(resources)*
  Rename src/usereq/resources/docs to src/usereq/resources/templates mirroring the upstream CLI-Prompts/pi-usereq layout.; Update SRS-272 package-data glob to resources/templates/*.md; add SRS-495 requiring packaged template resolution with English errors.; cli.py list_docs_templates/find_requirements_template now resolve resources/templates with updated diagnostics.; Add TestPackagedTemplatesDirectory regression tests for SRS-495; align package-data coverage test with SRS-272.; GUIDELINES_DIR stays on pi-usereq src/resources/guidelines, distinct from the renamed templates directory.

## [0.71.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.70.0..v0.71.0) - 2026-11-08
### 🐛  Bug Fixes
- render skills paths without resolving symlinks [useReq] *(providers)*
  format_home_relative_path now normalizes lexically via os.path.abspath
  instead of Path.resolve, so a symlinked ~/.config no longer rewrites
  the hardcoded provider skills roots.
  Restores SRS-385/SRS-463 rendering (~/.config/opencode/skills) and the
  SRS-402/SRS-403 home-relative guideline rendering semantics.
  Adds failing-then-passing reproducer test for the symlinked-config case.
- tolerate legacy persisted provider entries in show/install/uninstall [useReq] *(providers)*
  Drop persisted "providers" entries that are not valid provider names (e.g.
  legacy 'antigravity:skills' SPEC strings from the pre-1.20 grammar) with one
  English stderr warning each instead of crashing show/install/uninstall with
  'unknown provider'. Only providers that remain enabled are considered; the
  install flow still raises the SRS-035 config-invalid error when no valid
  provider remains (SRS-064). CLI --enable/--disable token validation is
  unchanged (SRS-278/SRS-422). Adds one reproducer unit test; no config
  migration or rewrite.

### 🚜  Changes
- BREAKING CHANGE: copilot provider, codex path, enabled-only status [useReq] *(providers)*
  SRS-364/SRS-493: add copilot provider installing skills to
  ~/.copilot/skills.
  SRS-383: codex skills root moves from ~/.agents/skills to
  ~/.codex/skills.
  SRS-417/SRS-489: Installation Status table now lists rows only for
  enabled providers.
  SRS-463/SRS-492/SRS-494: update root references, status-table and
  path-coverage unit tests in tests/test_cli.py; regenerate docs.
- BREAKING CHANGE: print all providers and unified Installation Status table [useReq] *(cli-show)*
  SRS-462/SRS-485/SRS-488: Providers table renders every configurable
  provider with CLI, Enabled, and Skills Path columns alphabetically.
  SRS-417/SRS-489/SRS-490/SRS-491: single Installation Status table with
  Type/Name/CLI/Enabled/Installed rows reporting OK or MISSING per
  packaged prompt and provider pair.
  Add _provider_skill_installed/_packaged_prompt_names; remove
  _provider_skills_installed per-provider status helper.
  SRS-487/SRS-492: update and extend tests/test_cli.py show suites;
  update SRS in usereq/docs/REQUIREMENTS.md, regenerate docs.
- BREAKING CHANGE: skills-only providers, --enable PROVIDER, openclaw support [useReq] *(providers)*
  Breaking change: remove prompts and agents support entirely; skills are the only artifact.
  Replace --enable SPEC grammar with --enable PROVIDER (name only, like --disable); Add openclaw provider installing skills to ~/.openclaw/workspace/skills; show: Providers table prints Provider + Skills Path columns in alphabetical order; install summary table reduced to Provider + Skills Installed columns (50-char wrap); Update requirements (SRS-035..291, 353, 365, 417..470, 485..487), tests, README, help

## [0.70.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.69.0..v0.70.0) - 2026-11-08
### ⛰️  Features
- Update prompts.
- add pre-release verification pipeline script [useReq] *(pre-release-check)*
  Add scripts/pre-release-check.sh executing ordered release gates:
  uv availability, worktree cleanliness (optional --allow-dirty),
  uv sync --frozen, sdist/wheel build with artifact verification,
  project static-check, and the full pytest suite (SRS-471..SRS-481)
  Stops at the first failing stage with an English diagnostic and
  exit code 1; prints a success summary only when all stages pass
  Never modifies or deletes git-tracked files; outputs confined to
  the gitignored dist/ directory
  Add SRS section 3.13 with requirements SRS-471..SRS-481 and update
  WORKFLOW.md runtime model with PROC:pre-release-check-sh

### 🐛  Bug Fixes
- repair stale venv pytest entry points before unit tests [useReq] *(pre-release-check)*
  Root cause: a .venv copied from a relocated repository keeps foreign console-script shebangs; uv sync --frozen reuses installed dist-infos without rewriting them, so uv run pytest executes under a foreign interpreter lacking tiktoken and the unit-tests stage fails with a misleading ModuleNotFoundError. Fix: the dependency-sync stage now verifies .venv/bin/pytest targets the project venv and repairs it via uv sync --frozen --reinstall-package pytest, else fails with actionable English guidance. Adds parametrized regression tests for repair and unrepairable gating; updates WORKFLOW.md runtime model. Full suite: 1981 passed.
- resolve usereq imports from repository src in test runs [useReq] *(pytest)*
  Execution: 20261108112930-unit-tests-import-shadow
  Root cause: a stale foreign usereq distribution exported through PYTHONPATH
  shadows the venv editable install, so conftest raises ModuleNotFoundError
  for usereq.source_analyzer in the pre-release unit-tests stage.
  Fix: pin pytest sys.path to repository src via pythonpath ini option.
  Add subprocess regression test proving the shadow no longer wins.
  Static-check clean; full pre-release pipeline passes 1979 tests.
- clean Ruff cache and test protected cleanup [useReq] *(pre-release)*
  Execution: 20261108111222-pre-release-cleanup
  Include Ruff cache in the existing tracked-file-guarded EXIT cleanup.
  Test success, sync failure, and tracked cache preservation in isolation.
  Update the runtime model; regenerate unchanged source references.
  Keep requirements and application interfaces unchanged.
- accept optional base args after files-* subcommands [useReq] *(cli)*
  Extend the shared base_options subparser parent with optional --git-base
  (SUPPRESS default) and attach it to files-tokens, files-references,
  files-compress, and files-find so --prj-base/--git-base parse uniformly
  before or after the subcommand token (SRS-392, SRS-393, SRS-410)
  --prj-base stays mandatory only for SRS-396 project-scan subcommands;
  --git-base stays never-required for SRS-408 subcommands
  Resolves test_update_check files-references release-check failure
  (SystemExit 2 from unrecognized arguments); suite now 1975 passed
  Update WORKFLOW.md runtime model and regenerate REFERENCES.md

### 🚜  Changes
- clean build/test artifacts on every exit [useReq] *(pre-release-check)*
  Add EXIT-trap cleanup_repository_artifacts removing dist/, build/,
  .pytest_cache/, src/*.egg-info, and src/tests __pycache__ directories
  after success, failure, and unexpected termination (SRS-482)
  Skip and warn (English) when a cleanup target contains git-tracked
  files, preserving the SRS-481 no-tracked-file guarantee (SRS-483)
  End-state guarantee: after termination the repository keeps only
  git-tracked files plus the uv-managed .venv environment (SRS-484)
  Revise SRS-481 to confine build intermediates to dist/, build/, and
  src/*.egg-info; update WORKFLOW.md runtime model accordingly
- BREAKING CHANGE: relocate prompt/agent/skill installation targets per provider table [useReq] *(provider-paths)*
  Move antigravity artifacts to ~/.gemini/config (workflows/agents/skills); prompts switch from TOML commands to req-<name>.md workflows (SRS-384, SRS-467, SRS-468); Add codex agents as ~/.codex/agents/req-<name>.toml; move codex skills to ~/.agents/skills; keep deprecated codex prompts (SRS-383, SRS-469, SRS-470); Move opencode roots to plural commands/req, agents, skills (SRS-385); Rename pi prompts to req-<name>.md (SRS-353); Update show Providers table patterns (SRS-464..SRS-466), tests, test-install.sh, README, WORKFLOW.md
- add install-path columns to show Providers table [useReq] *(cli)*
  The show Providers table now prints Prompts, Agents, Skills columns
  rendering the home-relative installation path of each artifact type,
  mirroring the hardcoded per-CLI roots (SRS-462..SRS-466 over
  SRS-382..SRS-386); unsupported pairs render '-'. Requirements updated
  with SRS-462..SRS-466; WORKFLOW.md run_show call-trace and
  REFERENCES.md symbol index regenerated.

## [0.69.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.68.0..v0.69.0) - 2026-11-07
### ⛰️  Features
- Update prompts.

### 🐛  Bug Fixes
- forward optional GITHUB_TOKEN bearer to GitHub API [useReq] *(update-check)*
  GitHub unauthenticated REST calls fail with HTTP 403 once the per-IP
  rate limit is exhausted, making --ver print 'GitHub latest: unknown'
  and --upgrade --develop fail even when a release is fetchable.
  fetch_github_latest_version now sends Authorization: Bearer $GITHUB_TOKEN
  when the variable is set and blank-stripped; no header when unset,
  mirroring the prompts-update.sh pattern (SRS-376 style auth).
  Add reproducer test asserting bearer presence with token and absence
  without token (SRS-442, SRS-451).
- correct and trim inline --help usage and descriptions [useReq] *(cli)*
  Removed phantom 'req -c' token from the usage synopsis; the option
  does not exist and 'req -c' is not a valid invocation.
  Added the parsed [--develop] [--dev] options to the usage synopsis.; Removed the duplicated per-language TAG catalog from the files-find
  and find help texts; the catalog is still printed at runtime on
  invalid TAG or non-matching filter errors.
  Removed the version marker from the usage line and internal SRS
  identifiers from user-facing help text; dropped the now-unused
  _get_available_tags_help helper.
  Added reproducer unit test test_help_usage_line_is_accurate_and_
  concise; tests/test_cli.py 120 passed; static-check clean.

### 🚜  Changes
- BREAKING CHANGE: decouple install from --prj-base; require it in --git-wt-create [useReq] *(cli)*
  SRS-447/448 rewritten: install subparser no longer defines or consumes
  --prj-base; install performs no project scaffolding, containment
  validation, or directory persistence (SRS-363/407/449 removed legacy).
  SRS-320/335 rewritten: --git-wt-create requires --prj-base and copies
  .venv only from --prj-base, never from --git-base; missing --prj-base
  exits code 1 (SRS-395); inline help documents the requirement (SRS-460).
  Tests updated: install independence and no-persistence checks, wt-create
  mandatory --prj-base, venv copy/skip/no-fallback rules (SRS-461).
- BREAKING CHANGE: migrate release workflow JavaScript actions to Node24 [useReq] *(release)*
  Bump JS actions to Node24-runtime majors: checkout@v5, setup-python@v6,
  setup-uv@v7, upload-artifact@v6, download-artifact@v7,
  attest-build-provenance@v3, action-gh-release@v3 (SRS-455..SRS-457)
  Forbid transitional ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION and
  FORCE_JAVASCRIPT_ACTIONS_TO_NODE24 overrides (SRS-458)
  Add tests/test_release_workflow.py Node24 runtime floor tests (SRS-459); Update REQUIREMENTS.md (v1.18) and WORKFLOW.md release unit
- remove use-req console-script deployment [useReq] *(packaging)*
  REQUIREMENTS: revise section 1.2 primary interface; add SRS-454 mandating
  exactly the req and usereq console scripts in pyproject.toml
  pyproject.toml: drop the use-req entry point from [project.scripts];
  req and usereq remain bound to usereq.cli:main
  README: remove use-req invocability claims from install sections; WORKFLOW: update PROC:main lifecycle trigger to req/usereq only
- install latest tagged GitHub release for --develop/--dev [useReq] *(upgrade)*
  REQUIREMENTS: revise SRS-440; add SRS-451..SRS-453 defining GitHub
  releases/latest tag resolution for --upgrade --develop/--dev
  cli: resolve raw tag_name through the GitHub releases API regardless
  of branch, pin uv --from git+...@<TAG>, fail with exit code 1 when
  tag resolution fails without spawning uv
  tests: align test_update_check.py/test_cli.py upgrade suites with the
  tag-pinned command, raw-tag fetch, and failure paths
  README: document the tag-resolved GitHub upgrade channel
- rename upstream Prompts repository to CLI-Prompts [useReq] *(prompts-update)*
  SRS-375: update upstream repository URL to https://github.com/Ogekuri/CLI-Prompts; scripts/prompts-update.sh: rename clone URLs (HTTPS/HTTPS-.git/SSH), releases API endpoint, Doxygen docs, log messages, and temp clone directory to CLI-Prompts; README.md: update Development Notes and Acknowledgments upstream references; WORKFLOW.md: update PROC:prompts-update-sh role and lifecycle naming
- make install subcommand global-only with optional --prj-base [useReq] *(cli)*
  SRS-396/SRS-418: remove the mandatory --prj-base requirement for install; SRS-447..449: install accepts optional --prj-base; without it the
  project scaffold, containment validation, and directory persistence
  are skipped; with it the combined flow is preserved
  SRS-421/SRS-450: auto-install after --upgrade runs regardless of
  --prj-base; warns only when no provider is enabled
  SRS-363/SRS-407: scaffold and dir-value persistence apply only when
  --prj-base is provided; help text and docs updated accordingly
- BREAKING CHANGE: remove legacy flags, compat logic, and config refs in help [useReq] *(cli)*
  Removed legacy --update and --remove flags (duplicates of the
  canonical install and uninstall subcommands); SRS-034 lists them as
  removed, SRS-064/SRS-396 updated, SRS-390 marked removed-legacy.
  Removed backward-compatibility parsing of --git-base on all analysis
  subcommands and of both bases on the files-* subcommands (SRS-410);
  SRS-412 test requirement updated accordingly.
  Removed compat logic: run_remove(), --update/--remove interplay
  validation, dead update_active branches in run(), and stale
  --provider/legacy docstring naming (SRS-275).
  Inline --help no longer references ~/.config/usereq/config.json or
  persistence operations (new SRS-446); README legacy-flag docs
  removed; 438 tests pass; static-check clean.
- BREAKING CHANGE: require --prj-base/--git-base only where actually used [useReq] *(cli)*
  SRS-396/SRS-397/SRS-410 updated: files-tokens, files-references,
  files-compress, and files-find no longer require --prj-base; no
  analysis subcommand requires --git-base anymore.
  main() no longer validates both bases before every subcommand;
  handlers that consume --prj-base enforce it via _require_prj_base.
  Help synopsis, option help, subcommand usage lines, and subparsers
  description document exactly the mandatory base arguments (SRS-411).
  README.md base-requirement section and command table updated.; tests/test_cli.py: git-base requirement test updated to the new
  no-base semantics; 438 tests passed; static-check clean.
- BREAKING CHANGE: rename --github upgrade option to --develop and add --dev alias [useReq] *(cli)*
  REQUIREMENTS.md: SRS-440 now mandates `--upgrade --develop` for the
  GitHub git source; new SRS-445 mandates `--dev` as equivalent alias;
  SRS-443 updated to the new flag names.
  cli.py: build_parser defines `--develop`/`--dev`; main() maps both
  argv tokens to the GitHub upgrade source; docstrings updated.
  README.md: documents only the new flags (SRS-352, SRS-443).; WORKFLOW.md/REFERENCES.md: runtime model and symbol index refreshed.; Tests: tests/test_update_check.py + tests/test_cli.py 146 passed.

### 📚  Documentation
- Update README.md file.

### ◀️  Revert
- Roll back branch to fe0502f9 (fe0502f9a015773dc1da42ae026790de485720bd).

## [0.68.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.67.0..v0.68.0) - 2026-11-06
### ⛰️  Features
- Update prompts.

### 🐛  Bug Fixes
- Fix version number.

### 🚜  Changes
- switch release-check and self-upgrade to PyPI with --github override [useReq] *(cli)*
  Startup release-check and --upgrade now use PyPI JSON API / uv tool install cli-usereq (SRS-343, SRS-430); Add --github flag forcing --upgrade to install from the GitHub repository (SRS-440); --ver/--version prints installed, PyPI latest, and GitHub latest lines with unknown fallback (SRS-441, SRS-442); README: PyPI primary channel with dedicated GitHub alternative section (SRS-443); Tests: PyPI endpoint, upgrade commands, and three-line version output (SRS-444)
- add PyPI OIDC trusted publishing and rename workflow to release-pypi.yml [useReq] *(release)*
  Rename release-uvx.yml to release-pypi.yml; build+GitHub Release now run for every version tag (SRS-431, SRS-432); Add master-gated publish-pypi job using pypa/gh-action-pypi-publish with OIDC (SRS-433, SRS-434); Rename distribution to cli-usereq in pyproject/uv.lock; fix author (Ogekuri) and repository URLs (SRS-435-SRS-437); Update --upgrade/--uninstall uv tool commands to cli-usereq (SRS-343, SRS-344); Update tests for workflow gating, OIDC publishing, and packaging metadata (SRS-438, SRS-439)
- point upgrade and release-check to Ogekuri/CLI-useReq [useReq] *(core)*
  Update hardcoded GitHub repository identity after repository rename.
  SRS: SRS-343 upgrade source URL updated; new SRS-430 pins release-check endpoint (v1.17).; src/usereq/cli.py: GITHUB_REPOSITORY_NAME constant and resolve_latest_release_api_url docs updated.; tests: expected upgrade/release-check URLs updated in test_update_check.py and project_examples fixture.; docs: WORKFLOW.md endpoint node updated; REFERENCES.md regenerated.
- BREAKING CHANGE: rename --enable-provider/--disable-provider to --enable/--disable [useReq] *(cli)*
  Rename the provider configuration flags to --enable SPEC and
  --disable PROVIDER with no back-compatibility: the legacy names are
  added to the SRS-034 removed-flags list and rejected by the parser
  Update REQUIREMENTS (SRS-034, 275-279, 291, 294, 284-287, 352, 366,
  413, 422, 423), parser usage/help, config-command docstrings,
  scripts/test-install.sh, unit tests, WORKFLOW, and README
  Restore the SRS-342 README literals (Requirements section anchor and
  'Astral uv tool is required' phrasing) uncovered as a pre-existing
  regression by the full test run
- add trace-derived default checkers and pre-flight probes [useReq] *(static-check)*
  Derive the default static-check configuration from the external
  ~/config.json trace: C/C++ cppcheck+clang-format, JavaScript node --check,
  TypeScript eslint, Python Pylance+Ruff (SRS-424..SRS-426); a present
  "static-check" entry, including {}, suppresses the defaults
  Add pre-flight availability probe before every checker execution: Dummy
  always, Pylance/Ruff via module in the active interpreter, Command via
  shutil.which; unavailable checkers emit Result: FAIL with English evidence
  without aborting and remaining checks continue (SRS-427, SRS-428)
  Update SRS-244 (constructor no longer raises), SRS-254 (missing config
  warns and continues with defaults), tests, WORKFLOW, REFERENCES, README
- BREAKING CHANGE: add provider lifecycle commands and auto-install [useReq] *(cli)*
  Rename --provider to config-only --enable-provider and add reciprocal
  --disable-provider; all providers disabled by default (SRS-275/276/278/279/413)
  Add --disable-static-check exact-entry/whole-language removal and make
  enable/disable static-check standalone config commands (SRS-414/415)
  Add bare install/uninstall/show subcommands; show prints configuration,
  provider enablement, and per-provider component installation tables
  (SRS-280/416/417/418/419)
  Add auto-install concept defaulting enabled with --enable-auto-install/
  --disable-auto-install persistence and post-upgrade provider reinstall
  (SRS-420/421/422)
  Update REQUIREMENTS/WORKFLOW/REFERENCES, README, test-install.sh, and unit
  tests (SRS-423)
- BREAKING CHANGE: rename analysis commands to bare subcommands and remove --git-path [useReq] *(cli)*
  Rename ten analysis commands to bare subcommands without -- prefix: files-tokens,
  files-references, files-compress, files-find, tokens, references, compress, find,
  files-static-check, static-check (SRS-408); legacy --prefixed forms are rejected
  (SRS-409)
  Require both --prj-base and --git-base for every analysis subcommand (SRS-410); Remove --git-path command and run_git_path without back-compatibility (SRS-333/334); Update REQUIREMENTS (SRS-177..181, 234..237, 253..257, 330, 396, 397, 408..412),
  WORKFLOW, REFERENCES, README help/usage, and unit tests (SRS-412)
  Align project example tiktoken import with src pyright pragma
- BREAKING CHANGE: mandatory --prj-base/--git-base, config dirs, fixed GUIDELINES_DIR [useReq] *(cli)*
  Remove --base, --here, --get-base-path, --docs-dir, --src-dir,
  --tests-dir, --guidelines-dir, --add-guidelines, --upgrade-guidelines.
  Add mandatory --prj-base for project file commands and --git-base for
  git commands; both are never persisted in the global configuration.
  Persist docs-dir/src-dir/tests-dir in ~/.config/usereq/config.json with
  defaults usereq/src/tests and add --set-docs-dir/--set-src-dir/
  --set-tests-dir.
  Resolve GUIDELINES_DIR as a fixed, non-configurable home-relative
  installed path and substitute home-relative guideline tokens; drop all
  guideline copy/upgrade logic.
  Update requirements SRS-034/064/253/256/288/301/311/313/314/318/320/
  326/329/330/333/334/335/347/359-363/391, add SRS-392..SRS-407.
  Update README, test-install.sh, WORKFLOW.md, REFERENCES.md and the
  unit-test suites to the new CLI surface.
- BREAKING CHANGE: user-level install, global config, drop models/vscode/github/kiro/gemini [useReq] *(cli)*
  Install prompts/agents/skills into user-level CLI dirs under HOME
  (claude ~/.claude, codex ~/.codex, antigravity ~/.antigravity,
  opencode ~/.config/opencode, pi ~/.pi/agent); nothing written to projects.
  Persist configuration only in ~/.config/usereq/config.json; remove .req.; Remove model management: delete models.json/models-legacy.json,
  --preserve-models, enable-models/enable-tools/legacy options.
  Remove VS Code settings.json support and github/kiro providers.; Replace Gemini CLI with Antigravity CLI.; Git commands resolve repo root at runtime (git rev-parse --show-toplevel).; --remove now deletes req-* artifacts from user-level provider dirs.; Update requirements (SRS-381..391), workflow, references, README,
  scripts/test-install.sh (isolated HOME), and the full test suite.

### 📚  Documentation
- Update README.md file.

## [0.67.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.66.0..v0.67.0) - 2026-11-02
### ⛰️  Features
- Update prompts.
- add prompts-update.sh syncing prompts from Ogekuri/Prompts [useReq] *(scripts)*
  Add scripts/prompts-update.sh modeled on pi-prompts-update.sh: clone the
  Ogekuri/Prompts develop branch, resolve the latest release (GitHub API with
  version-sorted tag and branch fallbacks), require exact Y confirmation, fully
  replace src/usereq/resources/prompts preserving upstream timestamps, and
  persist src/usereq/resources/prompts-version.txt (SRS-375..SRS-380).
  Add SRS section 3.12 and the PROC:prompts-update-sh WORKFLOW.md unit.

### 🐛  Bug Fixes
- clone Prompts without interactive credentials [useReq] *(scripts)*
  Disable every interactive git credential prompt during clone (GIT_TERMINAL_PROMPT=0,
  GIT_ASKPASS=/bin/true) and add the read-only SSH transport (ssh BatchMode,
  accept-new host keys) as final fallback after the two anonymous HTTPS URLs;
  restore the explicit --branch argument on the fallback clone (SRS-379).
  Forward the optional GITHUB_TOKEN env var as bearer header for the API request.
  No user profile or personal credential is embedded in the script.
- Fix .gitignore file.
- .gitignore file.

### 🚜  Changes
- BREAKING CHANGE: remove %%DOC_PATH%%, %%TEST_PATH%% and %%SRC_PATHS%% substitution [useReq] *(cli)*
  Remove substitution logic for %%DOC_PATH%%, %%TEST_PATH%% and %%SRC_PATHS%%
  from prompt, skill and Gemini TOML generation; keywords are preserved verbatim.
  Delete dead helpers compute_sub_path, format_substituted_path, make_relative_token.
  Narrow SRS-095 token set to %%GUIDELINES_FILES%%, %%GUIDELINES_PATH%%, %%ARGS%%.
  Update tests to assert keyword preservation; regenerate REFERENCES.md.

## [0.66.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.65.0..v0.66.0) - 2026-04-19
### 📚  Documentation
- Update README.md file.

## [0.65.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.64.0..v0.65.0) - 2026-04-14
### 🐛  Bug Fixes
- Fix flowchart prompt.

## [0.64.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.63.0..v0.64.0) - 2026-04-14
### 🐛  Bug Fixes
- Fix flowchart prompt.

## [0.63.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.62.0..v0.63.0) - 2026-04-14
### ⛰️  Features
- Add flowchart prompt.
- Update prompts.

## [0.62.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.61.0..v0.62.0) - 2026-04-13
### 📚  Documentation
- document artifact-scoped provider option syntax [useReq] *(cli)*
  README-20260413-160945
  update --provider grammar to ARTIFACT_ITEM and PROVIDER_OPTIONS; document artifact-local enable-models and enable-tools usage; clarify provider-scoped prompts-use-agents and legacy options

## [0.61.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.60.0..v0.61.0) - 2026-04-13
### 🐛  Bug Fixes
- Fix scripts/test-install.sh script.

### 🚜  Changes
- emit pi skill allowed-tools scalar [useReq] *(cli)*
  update SRS-095 and add SRS-368..SRS-370 for pi SKILL.md tool restrictions; generate pi skill front matter with allowed-tools scalar strings; add CLI test coverage for pi read-only and read-write skill tool serialization; refresh WORKFLOW.md and REFERENCES.md for the new helper and runtime behavior
- add pi smoke-install providers [useReq] *(test-install)*
  add SRS-366 and SRS-367 for Pi smoke-install coverage; install Pi prompts and skills with enable-models and enable-tools; delete .pi prompts and skills during clean-install reruns; refresh WORKFLOW and REFERENCES for scripts/test-install.sh
- BREAKING CHANGE: scope enable-models and enable-tools per artifact [useReq] *(cli)*
  Update SRS provider grammar for artifact-local tool/model options.
  Implement artifact-item parsing and provider-option validation.
  Apply artifact-local model/tool injection across provider outputs.
  Update summary rendering for per-artifact option lines.
  Refresh CLI tests, WORKFLOW.md, and REFERENCES.md.

## [0.60.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.59.0..v0.60.0) - 2026-04-13
### 📚  Documentation
- Update README.md file.
- document pi.dev CLI and bundled models [useReq] *(readme)*
  UID: 20260413090845
  add pi.dev CLI prompt and skill usage details; reorder provider coverage to list pi.dev first; align model and tool documentation with models.json
- Update README.md file.

## [0.59.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.58.0..v0.59.0) - 2026-04-12
### 📚  Documentation
- align CLI behavior with implementation [useReq] *(readme)*
  document fresh-install defaults and --here config behavior; add pi provider coverage and update provider spec guidance; correct project-scan file selection and worktree copy details

## [0.58.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.56.0..v0.58.0) - 2026-04-12
### ⛰️  Features
- add pi provider generation and config support [useReq] *(cli)*
  extend SRS with pi provider requirements and worktree mapping; implement pi provider parsing, prompt/skill generation, and cleanup paths; add pi entries to models.json and models-legacy.json; expand CLI tests for provider parsing, persistence, and pi artifacts; update WORKFLOW.md and regenerate REFERENCES.md for traceability
- align README with current CLI and requirements [useReq] *(readme)*
  add SRS-352 to require README flag accuracy; update Requirements and Legacy Mode sections to match current CLI

### 🚜  Changes
- apply install directory defaults and recursive creation [useReq] *(cli)*
  update SRS with install-only defaults for docs/guidelines/tests/src directories; implement fresh-install default path resolution and parent-directory creation; keep update behavior bound to .req/config.json without compatibility fallbacks; add CLI tests for default-path install and install/update separation; regenerate WORKFLOW and REFERENCES for updated symbols and traces
- BREAKING CHANGE: align pi models/tools with copilot config [useReq] *(models)*
  Update SRS with pi model/tool parity requirements (SRS-357, SRS-358).
  Set pi prompt model mappings in models.json and models-legacy.json to match copilot per prompt key.
  Replace pi usage_modes tools arrays with the required bash/edit/find/ls schemas.

### 📚  Documentation
- Update CHANGELOG.md file.
- Update README.md file.

## [0.56.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.55.0..v0.56.0) - 2026-04-03
### 🐛  Bug Fixes
- Fix prompts.

## [0.55.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.54.0..v0.55.0) - 2026-04-02
### 🐛  Bug Fixes
- Fix shell execution in prompts.

## [0.53.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.52.0..v0.53.0) - 2026-04-01
### 🐛  Bug Fixes
- Fix prompts.
- Fix git repository.

## [0.52.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.51.0..v0.52.0) - 2026-04-01
### 🐛  Bug Fixes
- Fix prompts commits.

## [0.51.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.50.0..v0.51.0) - 2026-04-01
### ⛰️  Features
- Update prompts with markdown report.

## [0.50.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.49.0..v0.50.0) - 2026-03-30
### 🚜  Changes
- always persist version-check idle state [useReq] *(cli)*
  Update SRS-350 and add SRS-351 for failure persistence.
  Rewrite idle-state JSON on every release-check failure.
  Use 86400 seconds for API call failures and 3600 seconds for other failures.
  Recompute idle-until from current time on failure writes.
  Refresh WORKFLOW and REFERENCES docs and extend tests.
- raise version-check idle delays [useReq] *(cli)*
  Update SRS-349 and SRS-350 idle-delay values.
  Set successful version-check idle-delay to 3600 seconds.
  Set rate-limit error idle-delay to 86400 seconds.
  Refresh WORKFLOW and REFERENCES docs.
  Update release-check tests for new timing constants.
- enforce 1h version-check backoff on rate limits [useReq] *(cli)*
  Update SRS-345 and add SRS-348..350.
  Persist 300s idle-delay after successful release-checks.
  Persist 3600s idle-delay for HTTP 429 and HTTP 403 API rate-limit failures.
  Refresh WORKFLOW and REFERENCES docs.
  Update release-check tests.

## [0.49.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.48.0..v0.49.0) - 2026-03-30
### 🐛  Bug Fixes
- Fix fix prompt.

## [0.48.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.47.0..v0.48.0) - 2026-03-29
### 🐛  Bug Fixes
- Update images.

## [0.47.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.46.0..v0.47.0) - 2026-03-29
### ⛰️  Features
- Update images.

## [0.46.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.45.0..v0.46.0) - 2026-03-27
### 🚜  Changes
- force online release-check for version flags [useReq] *(cli)*
  update SRS-345 for forced online check on --ver/--version; implement startup force override to bypass idle-state gating; add regression test for active-idle bypass on --version; update WORKFLOW and regenerate REFERENCES

## [0.45.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.44.0..v0.45.0) - 2026-03-18
### ⛰️  Features
- Update promts files.

### 🐛  Bug Fixes
- resolve relative path config before chdir [useReq] *(git-wt-create)*
  Add reproducer for relative git/base path config in --git-wt-create.
  Resolve configured git-path/base-path against project base before worktree destination derivation.
  Keep successful final cwd at <parent-path>/<WT_NAME> while restoring sibling destination behavior.
  Update WORKFLOW runtime note and regenerate REFERENCES.

### 🚜  Changes
- replace git-parent-path with get-base-path [useReq] *(cli)*
  Update SRS-333/SRS-334/SRS-347 and SRS-330 for path command scope.
  Remove --git-parent-path and add --get-base-path in parser, routing, and docs.
  Make --git-path read configured git-path and --get-base-path read base-path.
  Adjust CLI tests for config-driven behavior and missing-config errors.
  Regenerate WORKFLOW and REFERENCES documentation.
- replace git-wt-exit with git path commands [useReq] *(cli)*
  Update SRS-333/SRS-334 and add SRS-347 for --git-path and --git-parent-path.
  Remove --git-wt-exit parser/dispatch implementation from CLI.
  Add command handlers and tests for git-root and git-parent-path resolution.
  Refresh README, WORKFLOW, and REFERENCES documentation.
- BREAKING CHANGE: remove cwd mutation on create [useReq] *(git-wt-create)*
  Update SRS-331 to require no cwd change for --git-wt-create.
  Adjust SRS-335 wording to remove dependency on final directory change.
  Remove chdir side effect from run_git_wt_create while preserving existing checks.
  Update git-wt-create tests to assert unchanged cwd on success and failure.
  Keep rollback verification by forcing post-create copy failure in tests.
  Update WORKFLOW and regenerate REFERENCES for traceability.
- set success cwd to worktree root [useReq] *(git-wt-create)*
  Update SRS-331 to require final cwd at <parent-path>/<WT_NAME>.
  Adjust run_git_wt_create to chdir to worktree root on success.
  Add nested base-path unit test to verify new cwd behavior.
  Update WORKFLOW runtime model for git-wt-create success path.

### 📚  Documentation
- clarify git-path and get-base-path behavior [useReq] *(readme)*
  Update CLI command descriptions for --git-path and --get-base-path.
  Document config-driven output and missing-config error message.

## [0.44.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.43.0..v0.44.0) - 2026-03-18
### ⛰️  Features
- Update prompts.

## [0.43.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.42.0..v0.43.0) - 2026-03-18
### 🚜  Changes
- move release-check idle cache path [useReq] *(cli)*
  Update SRS-344 and add SRS-345/SRS-346 for cache path and uninstall cleanup.
  Persist idle-state at ~/.cache/usereq/check_version_idle-time.json.
  Create cache directories automatically before idle-state writes.
  On Linux --uninstall, remove idle-state file and empty cache directory.
  Add unit tests for new path, directory creation, and uninstall cleanup.
  Update WORKFLOW.md and regenerate REFERENCES.md.

## [0.42.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.41.0..v0.42.0) - 2026-03-17
### ⛰️  Features
- Update .g.conf file.

### 🚜  Changes
- gate upgrade/uninstall to Linux [useReq] *(cli)*
  Update SRS-034 and add SRS-343/SRS-344 for Linux-only execution.
  Implement non-Linux guidance path for --upgrade and --uninstall.
  Preserve Linux uv execution behavior and error propagation.
  Add CLI unit tests for Linux and non-Linux command paths.
  Refresh WORKFLOW.md and regenerate REFERENCES.md traceability docs.

## [0.41.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.40.0..v0.41.0) - 2026-03-17
### ⛰️  Features
- Update prompts files.
- Update prompts.

### 🚜  Changes
- remove legacy and over-specific SRS rules [useReq] *(requirements)*
  Removed requirement IDs classified as legacy/over-specific vs current implementation state.\n- Kept only requirements with direct repository evidence linkage.\n- Preserved SRS structure while reducing normative surface to implemented behavior.

### 📚  Documentation
- recreate SRS structure from repository evidence [useReq] *(requirements)*
  Reorganized and normalized requirement statements.\n- Preserved all existing SRS IDs without renumbering.\n- Aligned requirement-line syntax to RFC2119 keyword-first form.\n- Updated SRS metadata date/version for this rewrite.

## [0.40.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.39.0..v0.40.0) - 2026-03-17
### 🐛  Bug Fixes
- ensure build module for release build [useReq] *(release-workflow)*
  Fix CI release workflow failure: python -m build missing module.
  Use uv run --frozen --with build in release workflow.; Add regression test for build step command in workflow file.; Update WORKFLOW runtime model for release build trace.

## [0.39.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.38.0..v0.39.0) - 2026-03-17
### ⛰️  Features
- Update prompts files.

### 🐛  Bug Fixes
- skip tests fixtures during project scan [useReq] *(static-check)*
  Ignore tests/fixtures and <tests-dir>/fixtures in --static-check selection.
  Add failing reproducer test and verify wrapper static-check succeeds.
  Update WORKFLOW and regenerate REFERENCES for runtime/index alignment.
- preserve caller cwd with uv project execution [useReq] *(req.sh)*
  Fix wrapper context leak for here-mode commands launched outside useReq.
  Use uv run --project <repo-root> without changing current working directory.
  Add reproducer test for external-cwd --git-check behavior.
  Update WORKFLOW and regenerate REFERENCES docs.
- execute main on module run [useReq] *(cli)*
  add __main__ guard in usereq.cli for python -m usereq.cli; add regression test for --ver stdout in module execution; update workflow/references runtime documentation
- defer cli import to avoid runpy warning [useReq] *(usereq-init)*
  add reproducer test for python -m usereq.cli RuntimeWarning; lazy-load usereq.cli in package __init__ preserving public API; update WORKFLOW/REFERENCES documentation
- remove unsupported uv forms section [useReq] *(pyproject)*
  remove deprecated [tool.uv.forms.use-req-init] from pyproject.toml; add regression test blocking unsupported uv forms settings
- resolve all static-check failures [useReq] *(static-check)*
  Add _detect_venv_python() to detect project .venv Python for pyright
  --pythonpath, fixing reportMissingImports false positives when req is
  installed globally via uv tools
  Fix all Ruff errors: F401 unused imports, F841 unused variables,
  E741 ambiguous variable name, E731 lambda assignment, f-string
  backslash expressions incompatible with Python 3.11
  Fix Pylance errors: reportOptionalMemberAccess, reportArgumentType; Fix C/C++ fixtures: cppcheck-suppress directives, clang-format; Update fixture expected counts and line numbers in test helpers

### 🚜  Changes
- remove pyright extra-path forwarding [useReq] *(static-check)*
  Update SRS-247/SRS-253/SRS-256/SRS-261/SRS-341 for no --extra-path behavior.
  Remove src_dirs forwarding from static-check dispatch and CLI command paths.
  Drop StaticCheckPylance extra-path command building logic.
  Adapt static-check unit tests to assert absence of --extra-path.
  Refresh WORKFLOW and REFERENCES docs for updated runtime model.
- BREAKING CHANGE: migrate dependency policy to uv.lock [useReq] *(dependencies)*
  update SRS-055 and SRS-264 for uv.lock canonical lockfile policy; remove root requirements.txt and unignore uv.lock in .gitignore; switch release workflow build step to uv run --frozen python -m build; update dependency manifest tests and regenerate docs/REFERENCES.md
- BREAKING CHANGE: switch req.sh launcher to uv runtime [useReq] *(scripts)*
  Update SRS-056 from .venv bootstrap to uv run CLI dispatch.
  Add SRS-342 requiring README Requirements section for uv prerequisite.
  Refactor scripts/req.sh to use uv run python -m usereq.cli with argv passthrough.
  Update dependency-manifest tests for uv-based wrapper behavior and README requirement.
  Update WORKFLOW model and regenerate REFERENCES.md.

### 📚  Documentation
- document requirements export command [useReq] *(readme)*
  add Requirements note for generating requirements.txt via uv export; keep existing README structure and usage guidance unchanged

## [0.38.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.37.0..v0.38.0) - 2026-03-16
### 🐛  Bug Fixes
- remove pytest from requirements.txt [useReq] *(dependencies)*
  Removed 'pytest' from requirements.txt; it is a test/dev dependency,
  not a runtime/build package (violates SRS-055).
  Restores alignment between pyproject.toml and requirements.txt (SRS-264).; Both test_requirements_contains_only_runtime_build_packages and
  test_pyproject_dependencies_are_aligned_with_requirements now pass.
  Fallback no-test flow: defect is manifest-only, no source code change;
  existing tests already cover this requirement.
- Fix requirements.txt file.

### 🚜  Changes
- BREAKING CHANGE: use package-installed ruff/pyright via sys.executable [useReq] *(static-check)*
  SRS-242: StaticCheckPylance now invokes pyright via [sys.executable, "-m", "pyright"]; SRS-243: StaticCheckRuff now invokes ruff via [sys.executable, "-m", "ruff", "check"]; SRS-264: Updated to require ruff and pyright in pyproject.toml project.dependencies; SRS-338: pyproject.toml [project].dependencies includes ruff and pyright; SRS-339: Pylance/Ruff checkers use sys.executable -m invocation (no external PATH); SRS-340: New test validates ruff/pyright in pyproject.toml dependencies; Updated test_static_check.py to verify new command invocation format; Updated test_dependency_manifests.py with pyright/ruff dependency test; Regenerated REFERENCES.md
- BREAKING CHANGE: add pytest, pyright, ruff to requirements.txt [useReq] *(dependencies)*
  SRS-055: requirements.txt now covers all project deps; SRS-264: pyproject.toml deps now required to be subset of requirements.txt; Added pytest, pyright, ruff to requirements.txt; Renamed RUNTIME_BUILD_PACKAGES to ALL_PROJECT_PACKAGES in tests; Alignment test checks subset relationship instead of exact match
- BREAKING CHANGE: suppress stdout output for passing checks in --files-static-check and --static-check [useReq] *(static-check)*
  SRS-241/242/243/244: add fail_only mode to all checker classes;
  when active, passing files produce no output (no header, no Result: OK,
  no trailing blank line)
  SRS-253: --files-static-check now dispatches with fail_only=True; SRS-256: --static-check now dispatches with fail_only=True; SRS-261: dispatch_static_check_for_file gains fail_only kwarg (default False); SRS-247: add fail_only mode unit tests for all checker classes; --test-static-check retains verbose output (fail_only defaults to False); Updated WORKFLOW.md and REFERENCES.md to reflect changes

## [0.37.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.36.0..v0.37.0) - 2026-03-16
### 🚜  Changes
- BREAKING CHANGE: remove ruff.sh and pyright.sh accessory scripts [useReq] *(scripts)*
  Remove SRS-266 (scripts/ruff.sh requirement); Remove SRS-267 (scripts/pyright.sh requirement); Delete scripts/ruff.sh and scripts/pyright.sh; Remove PROC:ruff-sh and PROC:pyright-sh from WORKFLOW.md; Regenerate REFERENCES.md without deleted scripts; No source code or test changes needed (no references existed)
- BREAKING CHANGE: include tests-dir in --static-check file selection [useReq] *(static-check)*
  SRS-256: --static-check now selects files from both src-dir and tests-dir; SRS-336: tests-dir loaded from config.json; missing/invalid skipped silently; SRS-337: unit tests verify both src-dir and tests-dir file inclusion; run_project_static_check_cmd loads full config to extract tests-dir; Two new tests in TestStaticCheckProjectScan class; WORKFLOW.md updated with new call-trace for load_full_config; REFERENCES.md regenerated

## [0.36.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.35.0..v0.36.0) - 2026-03-16
### 🚜  Changes
- enforce Command params-before-file order [useReq] *(static-check)*
  Update SRS-244/SRS-253/SRS-256 for Command invocation order.
  Implement Command execution as <cmd> [params...] <filename>.
  Add regression tests for --files-static-check and --static-check command ordering.
  Refresh WORKFLOW and REFERENCES documents.

### 📚  Documentation
- Update README.md document.

## [0.35.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.34.0..v0.35.0) - 2026-03-16
### 🐛  Bug Fixes
- preserve existing static-check entries [useReq] *(cli)*
  Ensure --enable-static-check appends only non-duplicate entries and keeps existing ones.\nAdd regression test for non-update config with pre-existing JavaScript Command checker.\nUpdate runtime/reference docs.

### 🚜  Changes
- enforce identity-based update merge [useReq] *(static-check)*
  Update SRS-301 to define duplicate detection by exact tuple (language,module,cmd,params).
  Implement canonical static-check identity helper in cli merge flow.
  Preserve existing static-check entries and append only non-duplicate identities.
  Add tests covering tuple-based dedupe and metadata-insensitive duplicate detection.
  Refresh WORKFLOW.md and regenerate REFERENCES.md.

### 📚  Documentation
- document git/docs utility commands [useReq] *(readme)*
  Document CLI usage for --docs-check, --git-check, --git-wt-create, --git-wt-exit, and --git-wt-delete.\nKeep the existing README structure and limit edits to command coverage.
- align static-check merge behavior [useReq] *(readme)*
  Document --enable-static-check merge semantics for existing config.\nClarify that existing entries are preserved, duplicates ignored, and new entries appended.

## [0.34.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.33.0..v0.34.0) - 2026-03-16
### 🐛  Bug Fixes
- Minor fixex in promtps.
- Major fixes on prompts.

### 🚜  Changes
- decouple resource coverage from unused skills dir [useReq] *(packaging)*
  Update SRS-272 to require only operational resource patterns.
  Adjust dependency manifest test to validate fixed required subdirectories.
  Keep provider skills generation logic unchanged; resources/skills remains absent.
- BREAKING CHANGE: remove provider skills artifact support [useReq] *(cli)*
  Update SRS to drop skills artifact handling requirements.
  Remove skills artifact parsing and generation logic from src/usereq/cli.py.
  Adjust tests to align with prompts/agents-only provider artifacts.
  Regenerate docs/REFERENCES.md and update docs/WORKFLOW.md runtime notes.
- harden git-wt safety [useReq] *(cli)*
  Update SRS for exact-target and rollback guarantees in worktree commands.\nHarden --git-wt-create with rollback helper on post-create failures.\nHarden --git-wt-delete with exact path/ref matching and forced dirty-target removal.\nAdd regression tests for rollback, dirty delete, and partial-name safety.\nUpdate WORKFLOW and regenerate REFERENCES.

### ◀️  Revert
- Roll back branch to 26f54c01 (26f54c01a215e861b350ce3d6244cafb3d1f0b80).

## [0.33.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.32.0..v0.33.0) - 2026-03-16
### ⛰️  Features
- Update prompt files.

### 🚜  Changes
- copy .venv in git-wt-create [useReq] *(cli)*
  Update requirements for .venv copy in --git-wt-create (SRS-335).\nImplement .venv copy from base-path/git-path before final cwd switch.\nPreserve .venv relative placement from git-path and skip when destination exists.\nExtend unit tests for .venv copy behavior in worktree roundtrip.\nUpdate WORKFLOW and regenerate REFERENCES.
- update git worktree path transitions [useReq] *(cli)*
  Update SRS for git-check output and worktree path behavior.\nImplement --git-wt-exit command and parser wiring.\nMake --git-wt-create cd into new worktree only on full success.\nMake --git-wt-delete cd to base-path before deletion and use git-only deletion.\nAdjust CLI tests for new behaviors and add --git-wt-exit coverage.\nRegenerate workflow and references docs.

## [0.32.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.31.0..v0.32.0) - 2026-03-16
### 🐛  Bug Fixes
- Rimosso .req path.
- Rimosso .req path.

### 🚜  Changes
- add git integration, worktree management, and config path persistence [useReq] *(cli)*
  SRS-302/303: persist and update absolute base-path in .req/config.json; SRS-305/306/307: validate git repo on install, persist and update git-path; SRS-308/309: derive parent-path and base-dir dynamically at runtime; SRS-310: load_full_config loads all config.json params for command use; SRS-311/312: new --git-check command verifying clean git status; SRS-313-317: new --docs-check command verifying docs file existence; SRS-318/319: new --git-wt-name command printing standardized worktree name; SRS-320-325: new --git-wt-create command with .req and provider dir copy; SRS-326-328: new --git-wt-delete command for worktree/branch removal; Updated requirements, workflow, references, and 13 new tests (1912 total pass)

## [0.31.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.30.0..v0.31.0) - 2026-03-08
### 🚜  Changes
- deduplicate identical --enable-static-check entries on update [useReq] *(static-check)*
  SRS-251 updated: identical entries (same module, cmd, params) within one invocation are silently discarded; SRS-301 added: --update/--here merge preserves all pre-existing static-check tools; new entries identical to existing ones are discarded; new entries with same module but different params are appended; cli.py run(): dedup logic applied both when collecting new specs and when merging with existing config; test_static_check.py: 5 new tests covering dedup within invocation, different params, update preservation, and identical-entry discard

## [0.30.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.29.0..v0.30.0) - 2026-03-07
### ⛰️  Features
- Remove bell from prompts.

### 🚜  Changes
- enforce 300s update-check throttle [useReq] *(cli)*
  Update SRS for usereq startup release-check, idle-state path, and 429 Retry-After behavior.; Implement fixed 300-second idle-delay gating and HTTP 429 idle-state backoff handling.; Keep --upgrade/--uninstall uv commands bound to usereq and repository constants.; Extend update-check tests for idle-delay semantics and rate-limit handling.; Regenerate WORKFLOW.md and REFERENCES.md for runtime and symbol traceability.
- hardcode release checks and upgrade source [useReq] *(cli)*
  Update requirements SRS-043/SRS-050/SRS-271 and add SRS-299.
  Hardcode release API endpoint and uv upgrade source for Ogekuri/useReq.
  Set successful-check idle window default to 86400 seconds.
  Add lower-bound startup release-check cadence default to 300 seconds.
  Align update-check tests with hardcoded URL/source and timing semantics.
  Refresh WORKFLOW and REFERENCES docs from updated implementation.

## [0.29.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.28.0..v0.29.0) - 2026-03-07
### 🚜  Changes
- reduce release-check idle window to 300s [useReq] *(cli)*
  Update SRS-271 default idle_window_seconds from 86400 to 300.
  Set RELEASE_CHECK_IDLE_WINDOW_SECONDS to 300 in startup release-check logic.
  Add test to assert five-minute default idle window.
  Update WORKFLOW runtime note for release-check cadence.
  Regenerate REFERENCES to reflect symbol/value updates.

## [0.28.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.27.0..v0.28.0) - 2026-03-07
### ⛰️  Features
- Add bell to prompts.

### 🐛  Bug Fixes
- Fix prompts.
- update README and scripts to use new --provider parameter *(core)*
  Updated README.md, scripts/test-install.sh, and tests/test_static_check.py
  to replace deprecated global provider/artifact flags with the new
  --provider PROVIDER:ARTIFACTS[:OPTIONS] syntax.
  Satisfies SRS-034, SRS-275, SRS-086.

### 🚜  Changes
- adjust Modules Installed empty-options format [useReq] *(cli)*
  Update SRS-291/SRS-295 and SRS-294/SRS-297 to allow bare artifact lines when no options are active.
  Implement module-entry rendering in src/usereq/cli.py to output artifact without :options when absent.
  Update related unit-test expectations in tests/test_cli.py.
  Refresh docs/WORKFLOW.md and regenerate docs/REFERENCES.md.
- print artifact-option module lines [useReq] *(cli)*
  Update requirements for Modules Installed artifact:options format.
  Render one non-wrapped line per active artifact in Modules Installed.
  Preserve parsed provider option order and emit '-' when options are absent.
  Extend tests for multiline module rows and no-wrap width behavior.
  Update WORKFLOW call-trace nodes and regenerate REFERENCES.
- render provider summary table with wrapped prompts [useReq] *(cli)*
  Update SRS with Unicode table and provider-option summary requirements.
  Implement Unicode box-drawing installation table with bright-red borders.
  Rename header to Provider and wrap Prompts Installed at max 50 chars.
  Render Modules Installed from active per-provider --provider option flags.
  Add/adjust CLI unit tests for header, wrapping, and module option rendering.
  Regenerate WORKFLOW/REFERENCES for updated runtime and symbols.

### ✨  Refactor
- remove 13 legacy global flags; --provider SPEC is sole configuration mechanism *(cli)*
  Remove backward compatibility for --enable-models, --enable-tools,
  --enable-claude, --enable-codex, --enable-gemini, --enable-github,
  --enable-kiro, --enable-opencode, --install-prompts, --install-agents,
  --install-skills, --prompts-use-agents, and --legacy global CLI flags.
  The --provider PROVIDER:ARTIFACTS[:OPTIONS] repeatable argument is now
  the sole mechanism for provider/artifact/option configuration.
  --preserve-models is kept as a standalone global flag.
  config.json persistence reduced from 14 boolean keys to preserve-models
  boolean + providers array of SPEC strings.
  resolve_provider_configs() no longer accepts args parameter.
  build_persisted_update_flags() and load_persisted_update_flags() now
  handle only preserve-models. Legacy mode is derived per-provider from
  the :legacy option in --provider specs.
  All 108 tests pass. REQUIREMENTS.md bumped to v1.05 with 4 SRS entries
  removed (SRS-277, SRS-281, SRS-282, SRS-283) and SRS-288 added.

## [0.27.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.26.0..v0.27.0) - 2026-03-07
### 🐛  Bug Fixes
- Fix scripts/test-install.sh script.

## [0.26.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.25.0..v0.26.0) - 2026-03-07
### 🐛  Bug Fixes
- include resources/common/*.json in package-data and remove stale kiro reference [useReq] *(packaging)*

## [0.24.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.23.0..v0.24.0) - 2026-03-06
### 🐛  Bug Fixes
- retry upgrade remote inspection from repo root [useReq] *(cli)*
  retry git remote inspection in REPO_ROOT when cwd is outside repository; preserve upgrade source resolution contract and uv install command; add deterministic reproducer unit test for non-repo cwd failure; update WORKFLOW and regenerate REFERENCES docs

## [0.23.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.22.0..v0.23.0) - 2026-03-06
### 🚜  Changes
- support .mjs extension [useReq] *(parser)*
  Update SRS-131 to include JavaScript .mjs extension support.
  Extend parser-facing extension maps and project source scanning filters for .mjs.
  Align static-check extension mapping with JavaScript .js and .mjs aliases.
  Add regression tests for .mjs detection and source file collection paths.

## [0.21.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.20.0..v0.21.0) - 2026-03-06
### 🚜  Changes
- derive upgrade source from remotes [useReq] *(cli)*
  Update SRS for dynamic --upgrade source and program-name-based --uninstall.
  Align idle-state JSON keys to explicit human-readable timestamp field names.
  Implement remote owner/repository resolver shared by release check and upgrade path.
  Keep startup idle-gated check before argv parsing with 2s timeout and 24h idle window.
  Extend tests for upgrade command source URL, uninstall target, and idle JSON schema fields.
- add idle-gated release checks [useReq] *(cli)*
  Update release-check requirements to run at most once per idle window.
  Persist startup check state in /home/ogekuri/.github_api_idle-time.<program_name>.
  Keep dynamic GitHub endpoint resolution from active git remotes.
  Retain 2-second timeout and bright green/red output semantics.
  Add tests for idle skip and successful idle-state persistence.
- align version-warning color semantics [useReq] *(requirements)*
  Update SRS-029 from bright-red to bright-green to match new startup release-check behavior.
- derive release-check URL from git remotes [useReq] *(cli)*
  Update SRS-050/SRS-051/SRS-052 and add SRS-269 for startup release-check behavior.
  Resolve latest-release API URL from active git remotes instead of fixed owner/repo.
  Set hardcoded default timeout to 2 seconds and keep pre-parse execution order.
  Emit bright-green message for newer version with installed/latest values.
  Emit bright-red diagnostic messages for release-check failures (including HTTP 403 details).
  Adjust and extend tests for timeout, URL resolution, color output, and failure diagnostics.

## [0.19.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.18.0..v0.19.0) - 2026-03-06
### 🚜  Changes
- move update check before argument parsing and color warning [useReq] *(cli)*
  Update SRS-050/SRS-052 and align SRS-029 with startup check behavior.
  Run release-check at program startup before parse/validation.
  Emit newer-version warning in bright red on stderr with ANSI reset.
  Refresh update-check tests for startup-order and red warning output.
  Update WORKFLOW runtime call-trace and regenerate REFERENCES index.

## [0.17.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.16.0..v0.17.0) - 2026-03-06
### ⛰️  Features
- add manual dispatch trigger [useReq] *(release-workflow)*
  append SRS-268 for manual release workflow dispatch; enable workflow_dispatch in .github/workflows/release-uvx.yml; add test for release workflow trigger configuration; update WORKFLOW.md and regenerate REFERENCES.md

## [0.15.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.14.0..v0.15.0) - 2026-03-05
### 🐛  Bug Fixes
- Fix .gitignore file.
- Remove .place-holder files.

## [0.13.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.12.0..v0.13.0) - 2026-03-05
### 🐛  Bug Fixes
- ensure release-check for standalone/project commands [useReq] *(cli)*
  add reproducer tests for standalone update-check and version-only bypass; invoke online release-check for standalone and project-scan flows; refresh WORKFLOW.md and REFERENCES.md

## [0.12.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.11.0..v0.12.0) - 2026-03-05
### 🐛  Bug Fixes
- add English REQUIREMENS alias [useReq] *(docs)*
  add docs/REQUIREMENS.md in English\n- point to docs/REQUIREMENTS.md as canonical SRS

### 🚜  Changes
- translate REQUIREMENTS.md to English [useReq] *(requirements)*
  Translate previously Italian requirement statements to English.
  Preserve requirement IDs and existing requirement structure.
  Normalize RFC 2119 keyword casing in edited requirements.
- remove centralized model version metadata [useReq] *(models-config)*
  update SRS-084 to remove settings.version requirement; remove settings.version from models.json and models-legacy.json; remove .g.conf version checks for centralized model files

### 📚  Documentation
- Update README.md document.
- align SRS IDs with true-state wrappers [useReq] *(requirements)*
  reassign duplicate SRS-264 collision to SRS-265\n- align script-path requirements to scripts/ wrappers\n- document missing root doxygen.sh as current limitation\n- add wrapper requirements for scripts/ruff.sh and scripts/pyright.sh

## [0.11.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.10.0..v0.11.0) - 2026-03-05
### ⛰️  Features
- Add package.json file.
- Update .req/models.json file.

### 🐛  Bug Fixes
- complete Doxygen tags for source declarations [useReq] *(src-docs)*
  add missing @details/@param/@return tags across src/usereq modules; regenerate docs/REFERENCES.md with updated declaration metadata; stabilize references tests by matching log() block by signature
- Fix version numbers.

### 🚜  Changes
- remove mandatory .venv refresh on requirements changes [useReq] *(scripts)*
  replace SRS-056 with execution-only req.sh requirement; remove hash-based .venv recreation logic from req/ruff/pyright scripts; align dependency manifest test with updated SRS-056 behavior; update WORKFLOW.md runtime descriptions and regenerate REFERENCES.md
- align dependency manifests and venv refresh [useReq] *(deps)*
  update SRS-055/SRS-056 and add SRS-264 for dependency governance; align requirements.txt with pyproject runtime/build dependencies; refresh req.sh, ruff.sh, and pyright.sh on requirements hash changes; add tests for manifest alignment and runner sync behavior; update WORKFLOW.md and regenerate REFERENCES.md
- scope --tokens to canonical docs files [useReq] *(cli)*
  Update SRS-184 to constrain --tokens file selection.
  Run --tokens only on REQUIREMENTS.md/WORKFLOW.md/REFERENCES.md.
  Adjust CLI help and run_tokens Doxygen contract.
  Refresh CMD-016 token tests and regenerate docs references/workflow.

### 📚  Documentation
- Update src/usereq/resources/docs/Document_Source_Code_in_Doxygen_Style.md file.

## [0.10.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.9.0..v0.10.0) - 2026-03-04
### ⛰️  Features
- Update .req/models.json file.

### 📚  Documentation
- Update README.md documenet.

## [0.9.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.8.0..v0.9.0) - 2026-03-04
### ⛰️  Features
- Update prompts.

### 🐛  Bug Fixes
- Fix workflow line numbers bug.
- Include .req directory to support worktree.

### 🚜  Changes
- enforce doxygen coverage for nested helpers [useReq] *(source-analyzer)*
  update SRS-024 to require Doxygen coverage for declarations under src/\n- add missing Doxygen docstrings for nested helper functions\n- regenerate docs/REFERENCES.md for updated symbol metadata\n- verify with req --here --static-check and full tests.sh suite

### 📚  Documentation
- document .req tracking for git worktree [useReq] *(readme)*
  add an IMPORTANT note in Git usage section\n- require tracking .req/ so worktrees inherit config
- regenerate runtime workflow model [useReq] *(core)*
  rewrite docs/WORKFLOW.md with parser-stable schema\n- refresh execution unit metadata and lifecycle fields\n- update internal call-trace tree from src evidence\n- record external boundaries and communication-edge evidence

## [0.8.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.7.0..v0.8.0) - 2026-03-03
### ⛰️  Features
- Update readme prompt.

## [0.7.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.6.0..v0.7.0) - 2026-03-03
### ⛰️  Features
- Update prompts.

### 📚  Documentation
- Update README.md doc.
- Update README.md doc.

## [0.6.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.5.0..v0.6.0) - 2026-03-01
### ⛰️  Features
- Update prompts.
- Update prompts.

### 🚜  Changes
- switch markdown metadata prefixes to blockquote [useReq] *(find-compress)*
  Update SRS-163, SRS-211, and SRS-220 for '> Signature' and '> Lines' metadata format.
  Implement output changes in find_constructs and compress_files.
  Adjust affected unit tests and project_examples fixtures.
  Keep workflow runtime documentation aligned with metadata rendering behavior.
- preserve raw doxygen tags in output [useReq] *(doxygen_parser)*
  Update SRS-219/SRS-220 and SRS-234..SRS-237 for raw @tag emission.
  Refactor doxygen field markdown formatter to keep original @tag tokens.
  Adjust parser/find/references tests to assert no human-readable label conversion.
  Refresh WORKFLOW and regenerate REFERENCES documentation.

## [0.5.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.4.0..v0.5.0) - 2026-02-28
### 📚  Documentation
- Update README.md document.

## [0.4.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.3.0..v0.4.0) - 2026-02-28
### ⛰️  Features
- Update prompts with more checks.
- Update prompts.

### 🚜  Changes
- enforce here-only tokens mode [useReq] *(cli)*
  update SRS-184 for implicit --here and --base rejection on --tokens\n- route --tokens through here-only project-scan gating\n- always load docs-dir from .req/config.json in run_tokens\n- adapt CMD-016 tests to new --tokens behavior\n- update WORKFLOW and regenerate REFERENCES
- use git ls-files for here-only scans [useReq] *(cli)*
  update requirements for here-only project scans and git-based collection\n- enforce implicit --here and reject --base for references/compress/find/static-check\n- replace project-scan file discovery with git ls-files scoped by configured src-dir\n- adapt command tests to git-backed temp repos and base-rejection semantics\n- update WORKFLOW and regenerate REFERENCES

### 📚  Documentation
- align tokens command semantics [useReq] *(readme)*
  update --tokens usage to reflect here-only project-scan behavior; document implicit --here and explicit --base rejection; clarify that explicit --docs-dir is ignored for --tokens
- align project-scan CLI usage [useReq] *(readme)*
  update --references, --compress, --find, and --static-check usage notes\n- document here-only behavior with implicit --here\n- document --base rejection for project-scan commands\n- clarify project-scan scope as git-tracked files under configured src-dir

## [0.3.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.2.0..v0.3.0) - 2026-02-25
### ⛰️  Features
- Update prompts.

### 🐛  Bug Fixes
- Fix .g.conf file.

### 📚  Documentation
- sync configured model names [useReq] *(opencode)*
  Align OpenCode configured model entries with models.json (gemini-3.1-pro-preview).

## [0.2.0](https://github.com/Ogekuri/CLI-useReq/compare/v0.1.0..v0.2.0) - 2026-02-24
### ⛰️  Features
- update prompts. *(core)*
- update models. *(core)*
- add new prompts. *(core)*
- add guidelines. *(core)*
- update prompts and templates. *(core)*
- remove other examples. *(core)*
- update README.md. *(core)*

### 🐛  Bug Fixes
- Fix workflow file. *(core)*
- update .gitignore. *(core)*
- opencode models. *(core)*
- replace req. with req-. *(core)*
- test.sh. *(core)*
- stop cross-function Doxygen leakage [useReq] *(source_analyzer)*
  treat completed enclosing constructs as blockers when associating preceding comments; keep nested/contained comment association behavior intact; add regression for parse_args in find_constructs output; align fixture expectation helper and regenerate docs/REFERENCES.md
- fix docs/REQUIREMENTS.md. *(core)*
- fix typo on breaking changes. *(core)*

### 🚜  Changes
- align readme prompt mapping with write [useReq] *(models)*
  Update SRS-085 to require readme prompt model/mode parity with write when write.model exists.
  Add readme entries to models.json and models-legacy.json for codex, copilot, opencode, claude, and kiro.
  Add regression tests asserting readme/write parity across bundled model files.
  Update WORKFLOW.md runtime note for centralized model loading semantics.
- normalize prompt and agent filenames to hyphen style [useReq] *(cli)*
  Update SRS IDs SRS-090/091/093/099/100/105/106/108 for req-<name> artifact naming.
  Generate Codex/GitHub/Kiro/Claude/OpenCode prompt and agent files with hyphenated names.
  Align prompts-use-agents references to agent: req-<name> across providers.
  Refresh CLI tests for the new artifact names and resource references.
  Regenerate REFERENCES.md and adjust WORKFLOW.md targeted runtime note.
- stop creating requirements.md in docs-dir [useReq] *(cli)*
  update SRS-053 to forbid requirements.md generation in --docs-dir; keep Requirements_Template validation and copy only to .req/docs; adjust REQ-001 tests for empty docs directories; refresh WORKFLOW and REFERENCES docs
- enforce packaged resource read-only rules [useReq] *(requirements)*
  Remove SRS-088 editing-oriented requirement on resources/prompts; Add SRS-263 and SRS-264 read-only constraints for packaged resources; Add regression tests verifying CLI runs do not modify packaged prompts/docs

### 🎯  Cover Requirements
- enforce fixture doxygen coverage and temp dirs [useReq] *(tests)*
  replace tmp_path usage with repository temp fixture under temp/tests; add deterministic Doxygen helper blocks across all fixtures for SRS-231; recalibrate analyzer expected counts for updated fixture corpus

### 📚  Documentation
- align README prompt descriptions [useReq] *(prompts)*
  sync Prompts and Agents descriptions with packaged prompt metadata; keep README structure and non-interface sections unchanged
- fix typos and update model configurations [useReq] *(readme)*
  Fixed typos: cutomizable, implement, requirements.; Updated Gemini 3 Pro to Gemini 3.1 Pro for Copilot and OpenCode.; Updated OpenCode models to Claude Opus 4.6 as per models.json evidence.
- update README.md. *(core)*
- align prompt and model tables with implementation [useReq] *(readme)*
  add missing prompt coverage entries (readme, renumber)\n- add readme model rows across provider configured-model tables\n- correct OpenCode create/workflow model mapping

## [0.1.0](https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.1.0) - 2026-02-22
### ⛰️  Features
- verbose commit. *(core)*
- add worktree branch on all promts. *(core)*
- add DataTypes example. *(core)*
- update tests/project_examples. *(core)*
- add @satisfies. *(core)*
- update github workflow. *(core)*
- update github workflow. *(core)*
- add static code check. *(core)*
- add static-check on req-init.sh. *(core)*
- add --enable-static-check, --files-static-check, --static-check commands [2026-02-20 09:55:00] *(static_check)*
  SRS-248..SRS-262: configurable per-language static analysis (Dummy/Pylance/Ruff/Command); static_check.py: STATIC_CHECK_LANG_CANONICAL, STATIC_CHECK_EXT_TO_LANG, parse_enable_static_check(), dispatch_static_check_for_file(); cli.py: --enable-static-check (repeatable, case-insensitive), --files-static-check, --static-check, save_config static-check persistence, load_static_check_from_config(); tests/test_static_check.py: 60+ new tests covering parse, dispatch, CLI commands, config persistence; docs/REQUIREMENTS.md, WORKFLOW.md, REFERENCES.md updated
  Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
- max 35 words for requirement. *(core)*
- add --test-static-check with Dummy/Pylance/Ruff/Command classes [2026-02-20 00:00:00] *(static_check)*
  Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
- add pyright.sh, ruff.sh scripts. *(core)*
- add ruff e pyright. *(core)*
- extend skill generation to resources/skills [2026-02-19 17:30:26] *(cli)*
- add fallback. *(core)*
- remove legacy form scripts. *(core)*
- update models. *(core)*
- add renumber command. *(core)*
- recreate use git to commit new requirements file. *(core)*
- optimize requirements for LLM Agents. *(core)*
- add usage on prompts. *(core)*
- add Usage on prompts. *(core)*
- update for new WORKFLOW.md. *(core)*
- add Source Construct Extraction. *(core)*
- add project_examples_doxygen_occurrence_parity_two_phase_flow test. *(core)*
- move HDT and Doxygen templaste into docs dir. *(core)*
- add --tokens docs-dir token scan command [2026-02-16 07:46:03] *(cli)*
- add REFERENCES.md as source of true. *(core)*
- set English language for WORKFLOW.md. *(core)*
- add REFERENCES.md management and /req.references prompt. *(core)*
- add Google_C++_Style_Guide.md template. *(core)*
- add common scripts. *(core)*
- add SKILLs to codex. *(core)*
- add Google Python Guide *(core)*
- add req/ dir. *(core)*
- tocken optimization. *(core)*
- add /req.implement prompt. *(core)*
- add %%SRC_PATH%% on promtps. *(core)*
- add src-dir support and update specs/tests [2026-02-08 12:07:55] *(cli)*
- add --test-dir support and update specs/tests [2026-02-08 11:27:54] *(cli)*
- add WORKFLOW.md. *(core)*
- add %%DOC_PATH%% on prompts. *(core)*
- add doc-dir support [2026-02-08 10:18:36] *(cli)*
- change WORKFLOW.md logic. *(core)*
- add --write-tech and --overwrite-tech CLI parameters for tech template copy [2026-02-07 17:15:42] *(core)*
- add Professional Personas specifications. *(core)*
- add COMPONENT on commits. *(core)*
- add models.json config. *(core)*
- use text list for global activities and todo list for tasks. *(core)*
- add todo tool fallback if missing. *(core)*
- change models for github copilot. *(core)*
- add worklow command. *(core)*
- add refactor to optimize. *(core)*
- implement --yolo mode. *(core)*
- add --prompts-use-agents. *(core)*
- add WORKFLOW.md management. *(core)*
- Ann --enable-model and --enable-tools for Claude and Kiro. *(core)*
- add --enable-model and --enable-tools for GitHub Copilot. *(core)*
- rename write into create, implement write. *(core)*
- implement new version check. *(core)*
- add Claude Code CLI support. *(core)*
- add OpenCode CLI support. *(core)*
- add support for multiple requirement files and multiple tech dirs. *(core)*
- add preliminary Kiro CLI support. *(core)*
- Initial draft release. *(core)*
- Add analyze and optimize commands. *(core)*

### 🐛  Bug Fixes
- fix prompt to check file's precence before fork the branch. *(core)*
- minor fixes. *(core)*
- restore full multi-line comment Doxygen extraction and add param[in,out] support [COMMIT_DATE_PLACEHOLDER] *(doxygen_parser)*
  Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
- avoid duplicate default pytest run [2026-02-22 13:47:12] *(tests.sh)*
- preserve multi-line doxygen blocks for cmd_major tests [2026-02-22 12:23:52] *(source_analyzer)*
- restore full doxygen extraction with @satisfies [2026-02-22 12:09:25] *(doxygen_parser)*
- fix workflow. *(core)*
- persist install flags for update reload [2026-02-20 15:51:44] *(cli)*
- fix WORKFLOW.md update. *(core)*
- resolve static-check typing and lint defects [2026-02-20 14:08:07] *(core)*
- minor fixes. *(core)*
- minor fixes. *(core)*
- docs/REQUIREMENTS.md *(core)*
- fix scripts. *(core)*
- minor fix to recreate.md. *(core)*
- fix REFERENCES.md. *(core)*
- minor fixes. *(core)*
- minor fixes to workflow.md. *(core)*
- minor fixes. *(core)*
- include skills/agents in prompts summary [2026-02-19 09:52:36] *(cli)*
- test.sh script. *(core)*
- fix scripts. *(core)*
- fix recreate.md. *(core)*
- minor prompts fixes. *(core)*
- minor prompts fixes. *(core)*
- minor fix. *(core)*
- minor fixes. *(core)*
- minor fixes. *(core)*
- align DOX-018 baselines with command semantics [2026-02-17 14:01:58] *(test_files_commands)*
- scope collection to tests to avoid conftest mismatch [2026-02-17 12:28:53] *(pytest)*
- minor fix on prompts *(core)*
- bundle template files for overwrite copy [2026-02-16 16:07:16] *(guidelines)*
- align fixture count expectations [2026-02-16 14:33:59] *(source_analyzer)*
- scope pytest to tests directory [2026-02-16 10:56:35] *(tests.sh)*
- minor fixes. *(core)*
- fix WORKFLOW.md. *(core)*
- add fallback for legacy config keys doc-dir/test-dir [2026-02-15 17:21:55] *(load_config)*
- narrow run path type handling [2026-02-14 19:13:18] *(cli)*
- normalize base-prefixed relative paths [2026-02-14 18:29:13] *(cli)*
- codex model.json. *(core)*
- minor fixes. *(core)*
- fix tests in prompts. *(core)*
- fix WORKFLOW.md structure. *(core)*
- fix WORKFLOW.md structure. *(core)*
- major fix on prompts. *(core)*
- fix calls on WORKFLOW.md. *(core)*
- fix prompts step numbering. *(core)*
- minor fixes on prompts. *(core)*
- minor fix on create and recreate. *(core)*
- minor fix on prompts. *(core)*
- add %%TEST_PATH%% to prompts. *(core)*
- fix global roadmap. *(core)*
- fix commit language. *(core)*
- fix workflow prompt. *(core)*
- fix on workflow prompt. *(core)*
- fix Professional Personas specifications. *(core)*
- **Global Roadmap** on prompts *(core)*
- change prompts. *(core)*
- promtps changed. *(core)*
- major fix on prompts *(core)*
- minor fixes. *(core)*
- prevent unbound claude metadata [2026-01-27 10:32:37] *(useReq)*
- update **CRITICAL** about project's home writing. *(core)*
- rename Optimize in Refactor *(core)*
- Typo on GPT-5.1-Codex-Mini (Preview) (copilot) *(core)*
- report workflow in summary table [2026-01-25 20:51:19] *(useReq)*
- align install summary header [2026-01-25 20:32:17] *(useReq)*
- change SRS Update and Technical Implementation Records *(core)*
- align install summary table [2026-01-25 20:01:42] *(useReq)*
- fix --enable-workflow help string. *(core)*
- change terminate execution. *(core)*
- change todo list step. *(core)*
- align workflow default test with resource text [2026-01-25 15:48:30] *(useReq)*
- minor fix on workflow. *(core)*
- misc fixes. *(core)*
- major defects fixed. *(core)*
- change models. *(core)*
- change prioritize for change, optimize, new and cover. *(core)*
- major fix opencode. *(core)*
- flowchart. *(core)*
- add images folder. *(core)*
- wait for approval. *(core)*
- use python virtual environment. *(core)*
- change kiro cli json files. *(core)*
- block git write operations. *(core)*
- major fix on templates. *(core)*
- minor fix on templates. *(core)*
- minor change on templates. *(core)*
- minor change on templates. *(core)*
- minor fixes on templates. *(core)*
- update templates/requirements.md. *(core)*
- fix --update command. *(core)*
- version on venv.sh. *(core)*
- version on req.sh. *(core)*

### 🚜  Changes
- export full Doxygen fields in references/find and strengthen tests [2026-02-22 16:26:20] *(doxygen)*
- add regex project_examples files-references parity [2026-02-22 14:18:17] *(test_files_commands)*
- enforce fixture Doxygen file headers [2026-02-22 12:54:06] *(fixtures)*
- add @satisfies extraction support [2026-02-22 11:55:20] *(doxygen_parser)*
- validate Command executable for static-check [2026-02-20 16:27:09] *(cli)*
- fix --update persisted config precedence and validation [2026-02-20 16:11:33] *(cli)*
- add markdown blank separator lines [2026-02-20 13:44:45] *(static_check)*
- remove markdown trailing blank lines [2026-02-20 13:33:42] *(static_check)*
- support multi-module arrays in config [2026-02-20 13:17:36] *(static-check)*
- support quoted comma params in enable parser [2026-02-20 11:54:56] *(static-check)*
- update comma-separated spec parsing [2026-02-20 11:41:19] *(static-check)*
- use '#' as SPEC separator in --enable-static-check to avoid bash ';' conflict [2026-02-20 11:30:51] *(static_check)*
  SRS-248, SRS-250, SRS-260: replace ';' separator with '#' in LANG=MODULE[#CMD[#PARAM...]] format; src/usereq/static_check.py: split on '#' in parse_enable_static_check; update docstring and error messages; src/usereq/cli.py: update --enable-static-check help text and example to '#' separator; tests/test_static_check.py: update all SPEC strings and descriptions to '#' separator; docs/REFERENCES.md: regenerated
- use ';' as SPEC separator in --enable-static-check to allow comma-containing params [2026-02-20 11:13:47] *(static_check)*
  SRS-248/SRS-250/SRS-260: SPEC format changed from LANG=MODULE[,CMD[,PARAM...]] to LANG=MODULE[;CMD[;PARAM...]]; src/usereq/static_check.py: parse_enable_static_check splits on ';', error messages and docstring updated; tests/test_static_check.py: updated Command module tests to ';'; added test_command_module_param_with_comma; docs/REQUIREMENTS.md: SRS-248, SRS-250, SRS-260 updated to reflect semicolon separator; docs/REFERENCES.md: regenerated
- remove --recursive flag; use ** glob for recursive resolution [2026-02-20 09:47:53] *(static_check)*
  SRS-240/245: remove --recursive custom flag from Dummy/Pylance/Ruff/Command; _resolve_files: remove recursive param; glob always uses recursive=True (** support); StaticCheckBase/Command: remove recursive constructor param and _recursive attr; run_static_check: no --recursive extraction; all tokens passed as FILES; cli.py: remove [--recursive] from usage/help strings; tests: replace --recursive tests with ** glob test; update _resolve_files call sites
- remove resources/skills from skill generation [2026-02-19 17:40:54] *(cli)*
- use project-relative paths in references/compress output [2026-02-19 12:23:34] *(cli)*
- default-enable skills with --disable-skills [2026-02-19 09:23:09] *(cli)*
- generate skills as req-<prompt> dirs [2026-02-19 08:13:27] *(skills)*
- derive SKILL.md description from prompt usage [2026-02-18 16:50:50] *(skills)*
- add SKILL.md generation for all CLI providers with skill description from sections [2026-02-18 16:10:07] *(cli)*
- add --enable-prompts, --enable-agents, --enable-skills artifact-type flags [2026-02-18 15:51:06] *(cli)*
  SRS: add SRS-231, update SRS-030/034/035/089/090-111 to define three new
  artifact-type flags and enforce at least one is required (exit code 4)
  cli.py: register --enable-prompts/--enable-agents/--enable-skills in
  build_parser(); validate in run(); gate all artifact generation with
  compound provider+artifact-type conditions
  tests: add ARTIFACT_TYPE_FLAGS constant; update all inline cli.main()
  calls; add TestArtifactTypeFlags class with 5 new test cases
  docs: update WORKFLOW.md, regenerate REFERENCES.md
  Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
- add root doxygen generator and docs updates [2026-02-17 15:22:33] *(doxygen)*
- remove remaining legacy doc references [2026-02-17 15:05:28] *(core)*
- remove legacy doc generator and align docs [2026-02-17 15:04:49] *(core)*
- strip comments in --find and --files-find output [2026-02-17 14:37:01] *(find_constructs)*
- enforce semantic doxygen fields in references [2026-02-17 14:20:31] *(source_analyzer)*
- enforce fixture Doxygen parity in find tests [2026-02-17 12:14:10] *(find-commands)*
- align doxygen reference count tests with fixtures [2026-02-17 12:00:27] *(test_files_commands)*
- aggregate doxygen fields and extend find tests [2026-02-17 11:51:06] *(find_constructs)*
- enforce ordered Doxygen output and update tests/spec [2026-02-17 11:40:52] *(references)*
- validate doxygen fixture extraction [2026-02-17 11:25:26] *(source_analyzer)*
- expand parser test matrix and specs [2026-02-17 11:13:49] *(doxygen-parser)*
- enhance fixtures with comprehensive Doxygen documentation [2026-02-17 10:57:00] *(tests)*
  Updated test fixtures to meet DOX-008 and FND-014 requirements:
  Added inline Doxygen documentation to Python fixture (8 tags); Added file-level documentation to Go fixture; Updated test expectations for new comment element counts; All 1362 tests passing
  Implements requirements:
  DOX-008: Comprehensive Doxygen tags on fixture constructs; FND-014: Heterogeneous comment styles (inline, multi-line)
  Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
- add Doxygen parser module with integration into source analyzer and output commands [2026-02-17 10:36:12] *(core)*
- update source_analyzer output format to Markdown tables and fix tests [2026-02-17 09:43:41] *(core)*
- rename copy-guidelines to upgrade-guidelines [2026-02-16 16:27:24] *(cli)*
- restore copy-guidelines option and align tests [2026-02-16 16:21:41] *(cli)*
- support empty template source and remove defaults [2026-02-16 16:12:29] *(guidelines)*
- rename docs template and dynamic req docs copy [2026-02-16 15:59:47] *(cli)*
- enforce five extractions per tag [2026-02-16 14:04:02] *(test_find_constructs_comprehensive)*
- expand multi-language construct fixtures and coverage [2026-02-16 13:58:36] *(fixtures)*
- rename template paths to docs [2026-02-16 13:48:12] *(cli)*
- switch line prefixes to nn: across outputs [2026-02-16 13:41:08] *(compress)*
- invert line-number flag defaults [2026-02-16 13:35:55] *(cli)*
- add lines header and fenced compress output [2026-02-16 13:28:59] *(compress_files)*
- extract complete constructs without truncation [$DATE] *(find_constructs)*
  Updated --files-find and --find commands to extract COMPLETE constructs
  from source files instead of truncated snippets. Changes include:
  Requirements (docs/REQUIREMENTS.md):
  FND-005: Updated to specify reading complete construct from source file; FND-006: Updated to specify no truncation or snippet limitations; REQ-100: Updated to verify complete extraction in tests
  Source code (src/usereq/find_constructs.py):
  format_construct(): Added source_lines parameter to read complete code; find_constructs_in_files(): Reads complete source file and passes to formatter
  Tests (tests/):
  test_find_constructs.py: Updated to pass source_lines to format_construct; test_find_constructs_comprehensive.py: Added tests for complete extraction
  Documentation:
  docs/WORKFLOW.md: Updated format_construct description; docs/REFERENCES.md: Regenerated with updated signatures
  Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
- enforce --here config path precedence [2026-02-16 12:16:35] *(cli)*
- gate scan progress logs behind --verbose [2026-02-16 12:01:09] *(cli)*
- add dynamic TAG listing in help and error messages [2026-02-16 11:54:46] *(find_constructs)*
- add comprehensive unit tests for find_constructs covering all language-construct combinations [2026-02-16 11:47:21] *(tests)*
  Added tests/test_find_constructs_comprehensive.py with 54 tests validating construct extraction; Updated docs/REQUIREMENTS.md to version 0.67 with new requirement REQ-100; Updated docs/WORKFLOW.md with comprehensive test feature documentation; Updated docs/REFERENCES.md with regenerated source references
  Validates extraction of all construct types defined in FND-002 for all 20 supported languages
  using fixture files in tests/fixtures/. Tests verify correct identification and extraction of
  constructs matching tag filters and regex patterns across Python, C, C++, Rust, JavaScript,
  TypeScript, Java, Go, Ruby, PHP, Swift, Kotlin, Scala, Lua, Shell, Perl, Haskell, Zig, Elixir, C#.
- add --files-find and --find commands for construct extraction [2026-02-16 11:38:48] *(cli)*
  Add new find_constructs module for filtering source constructs by tag and regex pattern; Implement --files-find TAG PATTERN FILE... for standalone file lists; Implement --find TAG PATTERN for project source directories; Support 20 languages with comprehensive TAG mapping (CLASS, FUNCTION, STRUCT, etc.); Support --disable-line-numbers flag for both commands; Add test coverage with 12 unit tests; Update REQUIREMENTS.md v0.66 with FND-001..011, CMD-018..028; Update WORKFLOW.md with new command workflows and function call traces; Update REFERENCES.md with find_constructs module documentation
  Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
- add disable-line-numbers support for compression [2026-02-16 11:15:36] *(cli)*
- add parity analyzer tests and requirements update [2026-02-16 10:48:11] *(tests/source_analyzer)*
- prepend files structure in --references [2026-02-15 19:45:56] *(cli)*
- remove doc-comment reqs and normalize doxygen docs [2026-02-15 19:31:18] *(core)*
- regenerate references after doxygen updates [2026-02-15 19:20:19] *(references)*
- rename guidelines copy flags [2026-02-14 18:55:48] *(cli)*
- rename docs/tests dir flags and update specs/tests [2026-02-14 18:42:42] *(cli)*
- remove --req-dir and req token handling [2026-02-14 18:14:30] *(cli)*
- add codex skills generation [2026-02-13 16:06:16] *(cli)*
- format %%TEST_PATH%% with backticks [2026-02-08 11:43:18] *(cli)*
- enforce %%TEST_PATH%% trailing slash [2026-02-08 11:35:50] *(cli)*
- ignore dotfiles, update specs/tests [2026-02-08 10:34:42] *(cli)*
- update TECH_PATH replacement and specs/tests [2026-02-08 09:45:30] *(cli)*
- remove workflow flag logic and update specs/tests [2026-02-07 19:45:51] *(cli)*
- refactor deep parameter and function renaming [$(date +"%Y-%m-%d %H:%M:%S")] *(core)*
  Renamed CLI parameters: --doc to --req-dir, --dir to --tech-dir. Updated config.json fields from doc/dir to req-dir/tech-dir. Renamed functions: generate_doc_file_list to generate_req_file_list, generate_dir_list to generate_tech_file_list (now scans files instead of subdirectories, with fallback to directory name if empty). Updated all requirements, tests, and workflow documentation to reflect these changes. No backward compatibility implemented as per requirements.
  Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
- add recreate prompt and align configs/tests *(useReq)*
- record prompts in install summary table [2026-01-26 14:10:43] *(useReq)*
- Rename 'optimize' prompt to 'refactor' and update configurations and tests [2026-01-26 12:27:00] *(useReq)*
- print discovered REQ_DOC files and REQ_DIR folders after install; update REQ-078 and bump version to 0.43 [2026-01-25 20:43:09] *(useReq)*
- include installation modules table in final message; update requirements and tests [2026-01-25 19:36:10] *(useReq)*
- Make workflow prompt generation conditional on --enable-workflow; adjust recommendations and tests [2026-01-25 19:31:42] *(useReq)*
- add workflow prompt models to provider configs and update requirements [2026-01-25 19:04:06] *(useReq)*
- Add final installation success message in CLI and update requirements/tests [2026-01-25 17:36:52] *(useReq)*
- extract workflow strings to resources/common and load them from files [2026-01-25 11:32:01] *(useReq)*
- remove obsolete bootstrap test and update requirements revision [fb8f2113-4a6a-4f23-a0d0-0c5db444338b] *(useReq)*
- fix all prompts. *(core)*

### ✨  Refactor
- complete prompts refactory. *(core)*
- major changes on command line parameters. *(core)*

### 📚  Documentation
- review README.md. *(core)*
- Review README.md. *(core)*
- recreate SRS ID stability rules [2026-02-19 15:17:54] *(core)*
- recreate and renumber SRS [2026-02-19 14:36:33] *(requirements)*
- update README.md. *(core)*
- Update all documentation. *(core)*
- Update requirements. *(core)*
- update README.md. *(core)*
- add generated call-tree workflow [2026-02-15 19:07:20] *(workflow)*
- regenerate code references document [2026-02-15 18:58:58] *(references)*
- regenerate call-tree workflow specification [2026-02-15 18:56:13] *(workflow)*
- update WORKFLOW.md with detailed call tree [2026-02-09 10:18:10] *(core)*
- documented CLI execution workflow [2026-02-09 08:17:19] *(usereq/cli)*
- Update workflow analysis based on current source code [2026-02-08 19:00:42] *(docs)*
- recreate tested on requirements.md. *(core)*
- update docs with recreate. *(core)*
- update README.md. *(core)*
- update Mermaid flowchart. *(core)*
- add tech dir. *(core)*
- add WORKFLOW.md. *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update README.md *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update README.md. *(core)*
- update flowchart link. *(core)*
- update flowchart link. *(core)*
- update flowchart. *(core)*
- update flowchart. *(core)*
- update flowchart. *(core)*
- update flowchart. *(core)*
- update flowchart. *(core)*
- update README.md. *(core)*
- update Kiro CLI infos. *(core)*
- update README.md and TODO.md files. *(core)*
- Improve English in README.md and TODO.md
- update README.md file. *(core)*
- edit README.md *(core)*
- aggiornato TODO.md. *(core)*


# History

- \[0.1.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.1.0
- \[0.2.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.2.0
- \[0.3.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.3.0
- \[0.4.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.4.0
- \[0.5.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.5.0
- \[0.6.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.6.0
- \[0.7.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.7.0
- \[0.8.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.8.0
- \[0.9.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.9.0
- \[0.10.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.10.0
- \[0.11.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.11.0
- \[0.12.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.12.0
- \[0.13.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.13.0
- \[0.14.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.14.0
- \[0.15.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.15.0
- \[0.16.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.16.0
- \[0.17.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.17.0
- \[0.18.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.18.0
- \[0.19.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.19.0
- \[0.20.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.20.0
- \[0.21.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.21.0
- \[0.22.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.22.0
- \[0.23.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.23.0
- \[0.24.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.24.0
- \[0.25.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.25.0
- \[0.26.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.26.0
- \[0.27.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.27.0
- \[0.28.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.28.0
- \[0.29.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.29.0
- \[0.30.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.30.0
- \[0.31.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.31.0
- \[0.32.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.32.0
- \[0.33.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.33.0
- \[0.34.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.34.0
- \[0.35.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.35.0
- \[0.36.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.36.0
- \[0.37.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.37.0
- \[0.38.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.38.0
- \[0.39.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.39.0
- \[0.40.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.40.0
- \[0.41.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.41.0
- \[0.42.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.42.0
- \[0.43.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.43.0
- \[0.44.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.44.0
- \[0.45.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.45.0
- \[0.46.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.46.0
- \[0.47.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.47.0
- \[0.48.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.48.0
- \[0.49.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.49.0
- \[0.50.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.50.0
- \[0.51.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.51.0
- \[0.52.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.52.0
- \[0.53.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.53.0
- \[0.54.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.54.0
- \[0.55.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.55.0
- \[0.56.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.56.0
- \[0.58.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.58.0
- \[0.59.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.59.0
- \[0.60.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.60.0
- \[0.61.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.61.0
- \[0.62.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.62.0
- \[0.63.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.63.0
- \[0.64.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.64.0
- \[0.65.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.65.0
- \[0.66.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.66.0
- \[0.67.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.67.0
- \[0.68.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.68.0
- \[0.69.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.69.0
- \[0.70.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.70.0
- \[0.71.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.71.0
- \[0.72.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.72.0
- \[0.73.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.73.0
- \[0.74.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.74.0
- \[0.75.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.75.0
- \[0.76.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.76.0
- \[0.77.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.77.0
- \[0.78.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.78.0
- \[0.79.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.79.0
- \[0.80.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.80.0
- \[0.81.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.81.0
- \[0.82.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.82.0
- \[0.83.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.83.0
- \[0.84.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.84.0
- \[0.85.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.85.0
- \[0.86.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.86.0
- \[0.87.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.87.0
- \[0.88.0\]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.88.0

[0.1.0]: https://github.com/Ogekuri/CLI-useReq/releases/tag/v0.1.0
[0.2.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.1.0..v0.2.0
[0.3.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.2.0..v0.3.0
[0.4.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.3.0..v0.4.0
[0.5.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.4.0..v0.5.0
[0.6.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.5.0..v0.6.0
[0.7.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.6.0..v0.7.0
[0.8.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.7.0..v0.8.0
[0.9.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.8.0..v0.9.0
[0.10.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.9.0..v0.10.0
[0.11.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.10.0..v0.11.0
[0.12.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.11.0..v0.12.0
[0.13.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.12.0..v0.13.0
[0.14.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.13.0..v0.14.0
[0.15.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.14.0..v0.15.0
[0.16.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.15.0..v0.16.0
[0.17.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.16.0..v0.17.0
[0.18.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.17.0..v0.18.0
[0.19.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.18.0..v0.19.0
[0.20.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.19.0..v0.20.0
[0.21.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.20.0..v0.21.0
[0.22.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.21.0..v0.22.0
[0.23.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.22.0..v0.23.0
[0.24.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.23.0..v0.24.0
[0.25.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.24.0..v0.25.0
[0.26.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.25.0..v0.26.0
[0.27.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.26.0..v0.27.0
[0.28.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.27.0..v0.28.0
[0.29.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.28.0..v0.29.0
[0.30.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.29.0..v0.30.0
[0.31.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.30.0..v0.31.0
[0.32.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.31.0..v0.32.0
[0.33.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.32.0..v0.33.0
[0.34.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.33.0..v0.34.0
[0.35.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.34.0..v0.35.0
[0.36.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.35.0..v0.36.0
[0.37.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.36.0..v0.37.0
[0.38.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.37.0..v0.38.0
[0.39.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.38.0..v0.39.0
[0.40.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.39.0..v0.40.0
[0.41.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.40.0..v0.41.0
[0.42.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.41.0..v0.42.0
[0.43.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.42.0..v0.43.0
[0.44.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.43.0..v0.44.0
[0.45.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.44.0..v0.45.0
[0.46.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.45.0..v0.46.0
[0.47.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.46.0..v0.47.0
[0.48.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.47.0..v0.48.0
[0.49.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.48.0..v0.49.0
[0.50.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.49.0..v0.50.0
[0.51.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.50.0..v0.51.0
[0.52.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.51.0..v0.52.0
[0.53.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.52.0..v0.53.0
[0.54.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.53.0..v0.54.0
[0.55.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.54.0..v0.55.0
[0.56.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.55.0..v0.56.0
[0.58.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.56.0..v0.58.0
[0.59.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.58.0..v0.59.0
[0.60.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.59.0..v0.60.0
[0.61.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.60.0..v0.61.0
[0.62.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.61.0..v0.62.0
[0.63.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.62.0..v0.63.0
[0.64.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.63.0..v0.64.0
[0.65.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.64.0..v0.65.0
[0.66.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.65.0..v0.66.0
[0.67.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.66.0..v0.67.0
[0.68.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.67.0..v0.68.0
[0.69.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.68.0..v0.69.0
[0.70.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.69.0..v0.70.0
[0.71.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.70.0..v0.71.0
[0.72.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.71.0..v0.72.0
[0.73.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.72.0..v0.73.0
[0.74.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.73.0..v0.74.0
[0.75.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.74.0..v0.75.0
[0.76.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.75.0..v0.76.0
[0.77.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.76.0..v0.77.0
[0.78.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.77.0..v0.78.0
[0.79.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.78.0..v0.79.0
[0.80.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.79.0..v0.80.0
[0.81.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.80.0..v0.81.0
[0.82.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.81.0..v0.82.0
[0.83.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.82.0..v0.83.0
[0.84.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.83.0..v0.84.0
[0.85.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.84.0..v0.85.0
[0.86.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.85.0..v0.86.0
[0.87.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.86.0..v0.87.0
[0.88.0]: https://github.com/Ogekuri/CLI-useReq/compare/v0.87.0..v0.88.0
