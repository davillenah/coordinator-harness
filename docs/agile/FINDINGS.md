# Findings

Technical discoveries. IDs are never reused.

## FND-001 GitHub repositories use the SHA-256 object format
Date 2026-12-07. The remotes created for these harnesses advertise `object-format=sha256`; a SHA-1 local repository is
refused (`the receiving end does not support this repository's hash algorithm`). Local repositories are created with
`git init --object-format=sha256`.

## FND-002 Windows junctions for shared hidden folders
Date 2026-12-07. `mklink /J` needs no administrator rights and its output is not UTF-8; `shared.py` decodes it with
replacement. A copy of a project made with `cp -r` duplicates the content instead of the link.

## FND-003 The coordinator catalog ignores `optional` and `may_omit` of a profile
Date 2026-12-08. `Harness.catalog()` reads only `outputs` of each profile as text. pv publishes `structure.posts`, `wind.zones` and four more names through `optional` (CHG-159, CHG-101) and `may_omit` (CHG-188) keys that the reader never sees: `ask` answers `unpublished` for `structure.posts` although pv publishes it when declared. Found reviewing ADR 0007 (text reading of profiles, I-08). Not corrected: it needs a decision on how the coordinator learns the names a harness can publish (ADR 0005 and 0007), not another text reader.
