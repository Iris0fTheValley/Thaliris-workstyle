# Set up a private profile

Start from one recent task. Ask what the user wanted, what kept going wrong and when their preferred shortcut should be skipped. Propose one narrow preference and let the user review it. Extract the useful rule without copying conversations or local secrets.

The default location is `~/.config/thaliris-workstyle/profile.json` in the current user's home directory. Keep it outside repositories. Use a trusted editor or the optional profile.html from the release.

From the installed skill directory, create an empty profile only when requested:

```sh
python -I scripts/workstyle.py init
```

For example, a user who needs a responsive laptop could start with this JSON:

```json
{
  "preferences": {
    "compute": "Use the spare workstation for long batches if the inputs are allowed there. Keep small checks local."
  },
  "tools": [
    {"name": "Render queue", "topics": ["compute"], "use": "Independent frames after checking renderer versions"}
  ]
}
```

Run `python -I scripts/workstyle.py check`, then try `show compute` and `show research`. The latter should reveal nothing about the workstation. Add your own topics if they are useful. Optional tool examples are plain text.

Do not include tokens, customer names, private endpoints or permission grants. Selected text can enter a model's context. When sharing the skill, distribute only its public files. To undo a change, restore the prior profile or remove only the entries you added.
