#!/bin/bash
# -*- coding: utf-8 -*-
# VERSION: 0.77.0
# AUTHORS: Ogekuri
# @file test-install.sh
# @brief Rebuilds a disposable project-level installation with the repository
# smoke-test configuration.
# @details Resolves repository-relative paths, isolates HOME to a disposable
# directory for the global configuration file, removes previously generated
# project-level provider skills directories under `${FOLDER_PATH}`, recreates
# the required project directory scaffold, persists the project-relative
# docs/src/tests directories, and invokes `scripts/cli-usereq.sh` with the
# canonical installation argument set. The provider list includes Pi skills so
# `<prj-base>/.pi/skills` resources are exercised during smoke installation.
# @satisfies SRS-366, SRS-367

# @brief Stores a timestamp string for ad hoc diagnostics.
# @details Retained for compatibility with the existing script layout. No
# downstream consumer reads this variable.
now=$(date '+%Y-%m-%d_%H-%M-%S')

# @brief Stores the canonical absolute path to the current script file.
# @details Resolves symbolic links so downstream path derivation is stable
# across direct and symlinked invocation modes.
FULL_PATH=$(readlink -f "$0")

# @brief Stores the directory that contains the current script file.
# @details Derived from `FULL_PATH`; used to locate `cli-usereq.sh` without relying on
# the caller working directory.
SCRIPT_PATH=$(dirname "$FULL_PATH")

# @brief Stores the basename of the current script file.
# @details Retained for manual diagnostics and parity with the existing
# smoke-test script layout.
SCRIPT_NAME=$(basename "$FULL_PATH")

# @brief Stores the repository root directory inferred from the script
# location.
# @details Derived from the parent directory of `SCRIPT_PATH`; used as the
# default base for temporary installation targets.
BASE_DIR=$(dirname "$SCRIPT_PATH")

# --- Output tests (can be removed) ---
#echo "Full path:          $FULL_PATH"
#echo "Directory:          $SCRIPT_PATH"
#echo "Script name:        $SCRIPT_NAME"
#echo "Base Directory:     $BASE_DIR"

# @brief Stores the requested installation target path.
# @details Uses the first positional argument when it names an existing
# directory; otherwise the script falls back to a disposable target under
# `temp/test-install`.
FOLDER_PATH="${1:-}"
if ! [ -d "$FOLDER_PATH" ]; then
    # @brief Stores the fallback disposable installation target path.
    # @details Used by the clean-install path when the caller does not provide
    # an existing target directory.
    FOLDER_PATH="$BASE_DIR/temp/test-install"
    echo "Clean+Install on path: ${FOLDER_PATH}"
    rm -rf "${FOLDER_PATH}"
    mkdir -p "${FOLDER_PATH}"
else
    echo "Install on path: ${FOLDER_PATH}"
fi

# @brief Isolates HOME to a disposable directory for the smoke run.
# @details The global configuration file `~/.config/cli-usereq/config.json` is
# written under this HOME so the developer environment is never modified.
# @satisfies SRS-367
SMOKE_HOME="$BASE_DIR/temp/test-install-home"
export HOME="$SMOKE_HOME"

# @brief Declares generated project-level provider skills directories deleted before reinstall.
# @details Enumerates project-level provider skills roots under `${FOLDER_PATH}` that are
# removed before the smoke-test installation runs. The Pi skills root is included to keep
# repeated executions deterministic (SRS-367).
# @satisfies SRS-367
delete_project_dirs=(
    ".gemini/skills"
    ".claude/skills"
    ".codex/skills"
    ".github/skills"
    ".openclaw/skills"
    ".opencode/skills"
    ".pi/skills"
)

if [ ! -d "$FOLDER_PATH" ]; then
    echo "Path does not exist"
    exit 1
else
    echo "Remove old project-level skills dirs under ${FOLDER_PATH} and disposable global config."
    for del in "${delete_project_dirs[@]}"; do
        if [ -d "${FOLDER_PATH}/${del}" ]; then
            rm -rf "${FOLDER_PATH}/${del}"
        fi
    done
    if [ -d "${HOME}/.config/cli-usereq" ]; then
        rm -rf "${HOME}/.config/cli-usereq"
    fi

    # make dirs
    mkdir -p "${FOLDER_PATH}/docs"
    mkdir -p "${FOLDER_PATH}/tests"
    mkdir -p "${FOLDER_PATH}/src"

    # @brief Prints the exact smoke-test directory configuration command line.
    # @details Persists the project-relative docs/src/tests directories in the
    # project-local `${FOLDER_PATH}/.usereq.config` file before installation.
    echo "${SCRIPT_PATH}/cli-usereq.sh" \
        --prj-base "${FOLDER_PATH}" set-docs-dir docs \
        set-src-dir src set-tests-dir tests

    # @brief Executes the smoke-test directory configuration command.
    # @details Writes the non-default docs-dir, src-dir, and tests-dir values to
    # the project-local `${FOLDER_PATH}/.usereq.config`.
    "${SCRIPT_PATH}/cli-usereq.sh" \
        --prj-base "${FOLDER_PATH}" set-docs-dir docs \
        set-src-dir src set-tests-dir tests

    # @brief Prints the exact smoke-test configuration command line.
    # @details Persists providers in the disposable HOME configuration file and
    # the static-check tools in the project-local `${FOLDER_PATH}/.usereq.config`;
    # no artifact is installed at this stage.
    echo "${SCRIPT_PATH}/cli-usereq.sh" \
        --prj-base "${FOLDER_PATH}" \
        --enable antigravity \
        --enable claude \
        --enable codex \
        --enable copilot \
        --enable openclaw \
        --enable opencode \
        --enable pi \
        --enable-static-check C=Command,cppcheck,--error-exitcode=1,\"--enable=warning,style,performance,portability\",--std=c11 \
        --enable-static-check C=Command,clang-format,--dry-run,--Werror \
        --enable-static-check C++=Command,cppcheck,--error-exitcode=1,\"--enable=warning,style,performance,portability\",--std=c++20 \
        --enable-static-check C++=Command,clang-format,--dry-run,--Werror \
        --enable-static-check Python=Command,pyright,--outputjson \
        --enable-static-check Python=Command,ruff,check

    # @brief Executes the smoke-test configuration command.
    # @details Writes the canonical provider configuration to the disposable
    # `~/.config/cli-usereq/config.json` and the static-check configuration to
    # `${FOLDER_PATH}/.usereq.config` without installing artifacts.
    "${SCRIPT_PATH}/cli-usereq.sh" \
        --prj-base "${FOLDER_PATH}" \
        --enable antigravity \
        --enable claude \
        --enable codex \
        --enable copilot \
        --enable openclaw \
        --enable opencode \
        --enable pi \
        --enable-static-check C=Command,cppcheck,--error-exitcode=1,\"--enable=warning,style,performance,portability\",--std=c11 \
        --enable-static-check C=Command,clang-format,--dry-run,--Werror \
        --enable-static-check C++=Command,cppcheck,--error-exitcode=1,\"--enable=warning,style,performance,portability\",--std=c++20 \
        --enable-static-check C++=Command,clang-format,--dry-run,--Werror \
        --enable-static-check Python=Command,pyright,--outputjson \
        --enable-static-check Python=Command,ruff,check

    # @brief Prints the exact smoke-test installation command line.
    # @details Mirrors the execution command for manual reproduction and keeps
    # the Pi provider visible in installation logs.
    echo "${SCRIPT_PATH}/cli-usereq.sh" install --prj-base "${FOLDER_PATH}"

    # @brief Executes the smoke-test installation command.
    # @details Installs the configured providers' skills, including Pi skills,
    # into project-level directories under `${FOLDER_PATH}`, from the persisted
    # configuration.
    "${SCRIPT_PATH}/cli-usereq.sh" install --prj-base "${FOLDER_PATH}"
fi
