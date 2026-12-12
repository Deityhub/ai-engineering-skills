# Skill versioning and releases

The repository currently has no published version tags or release history. This procedure applies to future releases; it does not create or imply any existing version.

## Version policy

Use semantic version tags in the form `vMAJOR.MINOR.PATCH`:

- **MAJOR** — incompatible changes to skill names, metadata, or established behavior.
- **MINOR** — backward-compatible skills, capabilities, references, or scripts.
- **PATCH** — backward-compatible fixes and documentation corrections.

Because skills are released from one repository, a tag identifies one consistent snapshot of the complete skill collection. Update `CHANGELOG.md` as changes land. Before a release, move the completed Unreleased notes under the new version and date, then start a fresh Unreleased section.

## Release procedure

1. Review the intended release changes and make sure the changelog reflects them.
2. Run the package validator, relevant evals, and other checks for the changed skills.
3. After the release commit has been reviewed and approved, create and publish an annotated tag:

   ```bash
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin vX.Y.Z
   ```

4. Confirm the tag points to the reviewed release commit. If a GitHub Release is desired, create it from that tag and include the corresponding changelog notes.

Do not reuse or move a published version tag. If a release must be corrected, publish the next appropriate patch version.

## Install a pinned version

The GitHub CLI pins an individual skill by appending `@<version>` to the skill argument. The version suffix belongs to the skill argument, not the repository name:

```bash
gh skill install Deityhub/ai-engineering-skills ai-engineering-company@vX.Y.Z --agent github-copilot --scope user
```

To install every discovered skill at the same tag, use `--all` with `--pin`:

```bash
gh skill install Deityhub/ai-engineering-skills --all --pin vX.Y.Z --agent github-copilot --scope user
```

Replace `vX.Y.Z` with a tag that actually exists in the repository. For example, `v1.2.3` is illustrative only; it is not a current or historical release.
