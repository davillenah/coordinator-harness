# Findings

Technical discoveries. IDs are never reused.

## FND-001 GitHub repositories use the SHA-256 object format
Date 2026-12-07. The remotes created for these harnesses advertise `object-format=sha256`; a SHA-1 local repository is
refused (`the receiving end does not support this repository's hash algorithm`). Local repositories are created with
`git init --object-format=sha256`.

## FND-002 Windows junctions for shared hidden folders
Date 2026-12-07. `mklink /J` needs no administrator rights and its output is not UTF-8; `shared.py` decodes it with
replacement. A copy of a project made with `cp -r` duplicates the content instead of the link.
