# rename-dirs

**A cleaner Downloads folder, one batch at a time.**  
macOS · Linux · Python 3.9+ · [MIT](LICENSE)

![Review a batch, skip two files, try the confirmation controls and open keyboard help](docs/walkthrough.gif)

```sh
pipx install rename-dirs
```

```sh
rename-dirs review ~/Downloads
```

> The screens below show the GitHub build. For the new layout and **?** shortcuts, install with `pipx install git+https://github.com/rchtgpt/rename-dirs.git`.

## Choose what changes

| **a** Select all | **Space** Keep a name |
| --- | --- |
| ![All ten files selected](docs/selection.png) | ![Boarding Pass excluded](docs/skip.png) |
| **↑ ↓** Review the batch | **?** Keyboard shortcuts |
| ![Eight selected and two skipped](docs/batch.png) | ![Keyboard help](docs/keys.png) |

## Confirm once

| **Enter** Review · **Esc** Back | **→** then **Enter** Rename |
| --- | --- |
| ![Go Back selected by default](docs/back.png) | ![Confirm selected for eight files](docs/approve.png) |

All files start selected, including offscreen rows. Renaming can break links. No undo history.

## Pick a style

| `--style 7` · snake_case | `--style 2` · Title-Case |
| --- | --- |
| ![Underscore-separated names](docs/snake.png) | ![Capitalized hyphenated names](docs/title.png) |

<details>
<summary>Preview, reminders and exclusions</summary>

```sh
rename-dirs scan ~/Desktop
rename-dirs review ~/Downloads --style 7
rename-dirs review ~/Documents --plain
rename-dirs enable     # hourly reminders on macOS
rename-dirs disable    # before uninstalling
```

By default, review looks for documents and images unchanged for an hour. It skips common project folders, hidden folders, links and conflicting names. Add an empty `.rename-dirs-ignore` to exclude a folder. Reminders never rename files.

</details>

<details>
<summary>Homebrew and source installs</summary>

```sh
brew tap rchtgpt/rename-dirs https://github.com/rchtgpt/rename-dirs.git
brew install rchtgpt/rename-dirs/rename-dirs
```

```sh
python3 -m rename_dirs review ~/Downloads
```

</details>

[PyPI](https://pypi.org/project/rename-dirs/) · [Rachit Gupta](https://github.com/rchtgpt)
