# Local data export

This is the planned input for mining. **Mining is not implemented.**
The current `bench.py` simulator runs independently of exports.

Supply a local UTF-8 JSON file that follows the
[version 1 schema](source-export-v1.schema.json). Keep the file read-only during
analysis. You can assemble it manually or export it from a tool you already use.
The format is independent of the exporter and requires no service account or
access to a repository. The planned reader takes a file you select and reads
only the text embedded in it. Repository URLs are provenance labels. The reader
does not fetch URLs, evaluate templates, or resolve include paths on disk.

The [invented example](examples/source-export-v1.json) has a non-resolving
repository URL and a plain-text note. It contains no printer configuration.

## Fields

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1`. |
| `snapshots` | One or more snapshots supplied by the user. |
| `source_id` | Stable identifier you assign to a source repository. |
| `repository_url` | HTTPS repository URL for attribution, without credentials, query, or fragment. |
| `revision` | Full lowercase hexadecimal commit ID, 40 or 64 characters. |
| `files` | Files included in the snapshot. |
| `files[].path` | Relative POSIX path as it appears in the revision. It identifies the source file and does not open a local path. |
| `files[].license_spdx` | SPDX license identifier for the file, or `null` when unknown. |
| `files[].text` | UTF-8 text, using LF line breaks and preserving the source line order for citations. |

Use each `source_id` and `revision` pair once per export. Within a snapshot,
use each path once. File text should come from the stated revision. If you
redact content, keep the original line breaks so references still identify
the right lines.

Keep local exports outside the repository. Include material you have permission
to use for your analysis. Public access alone does not grant redistribution
rights. Keep required notices with the source and obtain permission before
redistributing text with an unknown license. Lab's MIT license covers Lab's
own materials. A source file's license comes from its rights holder.
