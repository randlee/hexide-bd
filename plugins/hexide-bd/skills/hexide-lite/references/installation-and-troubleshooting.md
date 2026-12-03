# Installation and troubleshooting

## Check First

`command -v bd git atm atm-bd`; run `bd version`, `git --version`, `atm --version`, `atm-bd --version`. Skip installation when found.

## Find Existing Install

Use the Step 1 fallback in `../SKILL.md`: `$HOME/.local/bin`, `$HOME/.cargo/bin`, `/opt/homebrew/bin`, `/usr/local/bin`. Use a found binary by absolute path or add its directory to PATH.

## Install

Use each project's platform instructions: [bd](https://github.com/gastownhall/beads), [atm](https://github.com/randlee/atm-core), [atm-bd](https://github.com/randlee/atm-bd). Install Git with the platform package manager (macOS: Xcode command-line tools/Homebrew; Linux: distro package; Windows: Git for Windows). Do not install another copy before checking existing locations.

## Minimum Version

`bd` >= 1.3.0. No minimum claimed for the others.

## PATH Troubleshooting

Claude Code may omit shell-init PATH entries. Export the discovered directory for the session; do not assume a missing PATH entry means the CLI is uninstalled.

## Validation

`bd version && git --version && atm --version && atm-bd --version`.

## Known Issues

A virtual environment or non-default shell may select another binary. Check the resolved path and version before retrying.
