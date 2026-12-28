# Azure Review Checklist Samples

In this repo you can find localized versions of checklists used to review different technologies in Azure.

If you notice any error or omission, please send a pull request **against the English version** of the checklist files, since the other localizations are automatically generated using [Azure Translator](https://azure.microsoft.com/services/cognitive-services/translator/)

## JSON schema validation

The pull request linter validates added or modified English (`*.en.json`) checklists against [checklist.schema.json](./checklist.schema.json). Changes to the schema trigger validation of all English checklists. Generated translations and the master/template files are excluded.

To validate committed branch changes locally from the repository root:

```sh
python3 -m pip install jsonschema==4.26.0
python3 scripts/validate_checklists.py --base main
```

Omit `--base main` to validate all English checklists, including any existing schema violations.
