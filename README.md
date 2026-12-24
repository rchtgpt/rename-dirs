# rename-dirs

Preview cleaner filenames. Skip the ones you want to keep. Confirm once.

![Two files unchecked, ten renamed in a terminal review](docs/demo.gif)

*Demo from 3.1.1. The confirmation dialog is now centered.*

## Install

macOS or Linux · Python 3.9+ with curses

```sh
pipx install rename-dirs
```

<details>
<summary>Homebrew and source installs</summary>

Homebrew

```sh
brew tap rchtgpt/rename-dirs https://github.com/rchtgpt/rename-dirs.git
brew install rchtgpt/rename-dirs/rename-dirs
```

Latest code from GitHub

```sh
pipx install git+https://github.com/rchtgpt/rename-dirs.git
```

From a checkout without installing

```sh
python3 -m rename_dirs review ~/Downloads
```

</details>

## Review

```sh
rename-dirs review ~/Downloads
```

**↑ ↓** move · **Space** skip or restore · **a** select all · **n** clear

![Book List and Hackathon Demo skipped](docs/review.png)

**Enter** opens the confirmation dialog with **Go Back** selected.
Press **→** then **Enter** to confirm, or **Esc** to keep editing.

**Tab** switches buttons · **y** confirms immediately · **n** goes back · **q** quits

All rows start checked, including those offscreen. Renaming can break links. No undo log.

<details>
<summary>Examples and exclusions</summary>

```sh
rename-dirs scan ~/Desktop           # preview only
rename-dirs review ~/Downloads --style 7
rename-dirs review ~/Documents --plain
rename-dirs enable                  # hourly reminders on macOS
rename-dirs disable                 # before uninstalling
```

With no arguments, an interactive terminal opens your home folder for review.
Only eligible documents and images unchanged for an hour appear.
Hidden folders, common project folders, links and conflicting targets are skipped.
Use an empty `.rename-dirs-ignore` file to exclude a folder.
Reminders store hashes locally and never rename files.

</details>

[MIT](LICENSE) · [Rachit Gupta](https://github.com/rchtgpt)
