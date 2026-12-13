# Brand contributions

Use the approved masters and preserve proportions, repeated geometry, color palette and restrained depth. Propose a concrete placement or a verified export correction. Include intended dimensions and previews without private account information.

Commit approved changes with an explanation of the affected assets, run the content checks and update the inventory and changelog. Do not replace current masters with rejected concepts or unreviewed generated variants.

After an intentional, reviewed content change, run `python3 tools/checks.py --refresh-manifest`, inspect the changed file inventory and checksums, then run `python3 tools/checks.py` before committing. The manifest records content integrity; it is not a security audit or a signature.
