# Data provenance

The 12 runbooks in knowledge_base are original fictional demonstration procedures, not vendor documentation, employee records or measured results. No third-party ticket text is distributed here.

| Candidate | Schema and decision |
|---|---|
| [Tasksource IT support tickets](https://huggingface.co/datasets/tasksource/it-support-tickets) | 2,229 multilingual texts with seven manually assigned categories. Source: Leonardo Santiago Benitez Pereira, DOI 10.5281/zenodo.7648117, CC BY 4.0. Candidate for classification, not priority. Check repeated ticket templates across the original split before training. Preserve attribution and describe preprocessing. |
| [Synthetic IT support tickets](https://huggingface.co/datasets/ameau01/synthetic-it-support-tickets) | MIT-tagged, 745 structured records. Correspondence, diagnostics and resolution contain answer leakage and fictional identifiers; do not use them as intake features. Not real production outcomes. |
| [Mendeley Help Desk Tickets v3](https://data.mendeley.com/datasets/btm76zndnt/3) | Issues, change history, snapshots and a scored sample. Snapshots can repeat an incident. Redistribution terms not confirmed in this review; no files imported. |

Microsoft Learn, Ubuntu Help and Cisco Support content has not been copied. Verify terms per document before any future import.

## Sources used in the measured experiments

The Tasksource snapshot pinned by scripts/acquire_tickets.py was used for both classifiers. Training replaces email addresses, URLs and digits, normalizes case and removes punctuation; original train/test membership is retained except for excluded training overlaps. No raw ticket or trained model is redistributed here. The project license applies to original project materials, not to third-party data, model weights or libraries.

The [Ubuntu help index](https://help.ubuntu.com/) links its legal notices; [Microsoft Learn terms](https://learn.microsoft.com/en-us/legal/termsofuse) and [Cisco site terms](https://www.cisco.com/c/en/us/about/legal/terms-conditions.html) do not justify treating every linked asset as freely redistributable. The repository uses original fictional runbooks instead of importing these sites. No vendor article was used as labeled ground truth.
