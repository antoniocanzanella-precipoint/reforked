# Contributing

This guide applies to [this fork](https://github.com/antoniocanzanella-precipoint/reforked).
[Upstream Rebased](https://github.com/DetachHead/rebased) has its own contribution policy.

## AI contribution policy

This fork accepts code written by people and AI agents.
AI assistance and AI-generated code are welcome.

Contributors remain responsible for each submitted change:

- Review the complete diff.
- Run the affected tests and report the results.
- State when AI writes or changes code.
- Keep descriptions short and describe the behavior.
- Keep the existing credits, copyright notices, and license terms.
- Include related commits when an imported feature needs them.

## Submit a change

Report problems and propose features in [this fork's issue tracker](https://github.com/antoniocanzanella-precipoint/reforked/issues).
You can submit a pull request without an assigned issue.
Discuss large changes before implementation to confirm the scope.

1. Start a feature branch from this fork's `master`.
2. Use the `codex/` prefix for an agent branch.
3. Keep each feature in separate commits.
4. Follow the applicable `AGENTS.md` instructions.
5. Run the affected tests and review the diff.
6. Open a pull request against this fork's `master`.

Include a short description, the test results, and any known limitations.

## Getting the source code

Install [Git](https://git-scm.com/).
On Windows, configure Git before cloning:

```shell
git config --global core.longpaths true
git config --global core.autocrlf input
```

Clone this fork and register upstream Rebased:

```shell
git clone https://github.com/antoniocanzanella-precipoint/reforked.git
cd reforked
git remote add upstream https://github.com/DetachHead/rebased.git
git config remote.pushDefault origin
```

Use these remote names:

| Remote | Repository | Purpose |
| --- | --- | --- |
| `origin` | `antoniocanzanella-precipoint/reforked` | Develop and publish this fork. |
| `upstream` | `DetachHead/rebased` | Review and import upstream changes. |

The `master` branch contains this fork's development version.
The release tags identify the source used for published packages.

## Building Reforked

### Open the project in IntelliJ IDEA

1. Install IntelliJ IDEA 2026.1 or newer.
2. Enable the [Bazel plugin](https://plugins.jetbrains.com/plugin/22977-bazel).
3. Open the `.bazelproject` file at the repository root.
4. Enable any required plugins when IntelliJ IDEA requests them.

If you disable the Maven plugin, define the `MAVEN_REPOSITORY` path variable.
Set it to the `.m2/repository` directory in your user directory.

The build uses Bazel.
In IntelliJ IDEA, select **Build > Build Project**.
From the repository root, run:

```shell
./bazel-build-all-community.cmd
```

### Run the application

In IntelliJ IDEA, select the `Run //build:idea_community` configuration.
From the repository root, run:

```shell
./bazel.cmd run //build:idea_community
```

### Build installation packages

Build packages for the current operating system:

```shell
./installers.cmd -Dintellij.build.target.os=current
```

On PowerShell, use stop-parsing mode for JVM options:

```powershell
./installers.cmd --% -Dintellij.build.target.os=current
```

See [BuildOptions.kt](platform/build-scripts/src/org/jetbrains/intellij/build/BuildOptions.kt) for other build options.

## Running tests

Name the test module and the fully qualified test class.
Run the tests for each affected module.
For example, run a repository tab test:

```shell
./tests.cmd --module intellij.platform.vcs.log.impl.tests --test com.intellij.vcs.log.impl.RepositoryLogTabWorkspaceTest
```

See [the testing guide](.agents/skills/testing/SKILL.md) for patterns and debug options.
Changes to documentation alone do not require application tests.

### Check Markdown preview and PDF export

Close the development instance before you run Bazel again on Windows.
The running instance can lock files that Bazel must replace.

The export tests need the JCEF native files.
The build stores downloaded bundles under `build/download/`.
Use the bundle for your operating system and processor.
Select the directory that contains the native files and `jcef.version`.

Use Bazel for the Markdown tests.
In PowerShell, replace `C:/path/to/jcef` with the bundle directory.

```powershell
$options = @(
  '--test_arg=--jvm_flag=-Dintellij.test.standalone=true'
  '--test_arg=--jvm_flag=-Djava.awt.headless=false'
  '--test_arg=--jvm_flag=-Djcef.test.native.bundle.path=C:/path/to/jcef'
)
./bazel.cmd test //plugins/markdown/test:tests_test @options --test_filter=org.intellij.plugins.markdown.ui.preview.MarkdownPreviewLayoutSettingTest
./bazel.cmd test //plugins/markdown/test:tests_test @options --test_filter=com.intellij.markdown.jcef.fileActions.export.MarkdownExportReadinessTest
```

Use the desktop app for these manual checks:

- Edit the Markdown text. Confirm that the preview updates.
- Check a Mermaid flowchart and a sequence diagram.
- Switch between the editor, preview, and split views.
- Export from the preview. Check the PDF text, diagrams, table, and image.
- Use invalid Mermaid syntax. Confirm that export reports an error and creates no PDF.

### Check the release scripts

The release scripts have their own tests:

```shell
node --test .github/scripts/prepare-release.test.mjs .github/scripts/release-version.test.mjs
node --test .github/scripts/verify-bundled-plugins.test.mjs
python3 .github/scripts/verify-windows-shell.test.py
```

On Windows, run the Explorer integration checks in PowerShell.

```powershell
./native/WinExplorerCommand/package-policy.tests.ps1
```

## Publishing the project site

GitHub Pages publishes the static site from the `/docs` directory on `master`.
The site links to this fork's source, releases, and contribution guide.
Edit `docs/index.html` to change the page.
Keep its canonical URL and `docs/sitemap.xml` consistent with the public site URL.
Update the sitemap date when the page content changes.

The page permits indexing and includes its text in the HTML.
Google controls when the site appears in search results.

## Maintaining the branding

Use Reforked in visible names, package names, and public links.
The icon source is `docs/assets/reforked.svg`.
Keep the desktop icons and installer images consistent with that source.
The application keeps the upstream `Rebased` platform prefix and internal resource paths.
Keep these internal names consistent when you import upstream changes.

## Building a fork release

The `master` branch contains the repository tabs feature and the fork release workflow.
It can contain platform changes that upstream has not released.

1. Test and push the commits to this fork.
2. Open [the Reforked workflow](https://github.com/antoniocanzanella-precipoint/reforked/actions/workflows/IntelliJ_IDEA.yml).
3. Select **Run workflow** and choose the tested branch.
4. Enter a unique version, such as `1.3.1`.
5. Leave `unsigned_shell_test` off for a public release.
6. Wait for all builds to finish.
7. Open [Releases](https://github.com/antoniocanzanella-precipoint/reforked/releases).
8. Review the draft and its assets before you publish it.

The workflow uses the numeric part of the version for package builds.
For example, the tag `1.2.0-preview.1` produces the package version `1.2.0`.

The workflow checks 20 required assets before it creates a draft.
The assets include Windows installers and ZIP files, macOS disk images, Linux archives, AppImages, update files, and software bills of materials.
The check rejects missing files and empty files.
Before upload, the build compares each Windows, Linux, and macOS archive's plugin metadata with `.github/scripts/bundled-plugins.json`.
This check covers x86_64 and aarch64.
The check rejects missing plugins, extra plugins, and invalid plugin lists.
Update the inventory when you change the bundled plugin set.

The fork builds unsigned Windows installers.
The fork skips upstream signing and upstream package publication.
The workflow checks both Windows ZIP files for the unsigned Windows 11 menu package.
Public builds exclude this package and keep the standard **Open with** entries.
Use `unsigned_shell_test` only for testing and keep those releases in draft.
Fork releases start as draft prereleases.
Use the release page for prerelease downloads.
The app checks stable releases from this repository.
Use a numeric tag and clear the prerelease flag when you publish a stable release.

## Importing upstream changes

Keep this fork's published history.
Review upstream changes on a separate branch before integration.

```shell
git fetch --no-tags origin master
git fetch --no-tags upstream master
git switch -c codex/update-upstream origin/master
git log --oneline origin/master..upstream/master
git merge --no-commit --no-ff upstream/master
```

Inspect the merged changes before you commit them.
Keep the Reforked names, icons, contribution policy, download links, and release settings when you resolve conflicts.
Run the affected tests and review the diff.
Then commit the merge and open a pull request against this fork.

For selected fixes, use `git cherry-pick -x COMMIT` in place of the merge.
Replace `COMMIT` with the source commit.
The `-x` option records the source commit in the new commit message.

Upstream Rebased manages its own IntelliJ release bases.
Importing upstream `master` does not reproduce an upstream release.
Use the relevant upstream release branch or tag when you need that release base.

See [the upstream merge guide](https://github.com/DetachHead/rebased/blob/master/CONTRIBUTING.md#keeping-up-to-date-with-upstream) for IntelliJ release details and common build errors.

## Importing a feature from another repository

Keep each imported feature in a separate branch.
Replace the uppercase placeholders below with the source URL, branch, and commit.

```shell
git remote add feature-source SOURCE_REPOSITORY_URL
git fetch --no-tags feature-source SOURCE_BRANCH
git fetch --no-tags origin master
git switch -c codex/import-feature origin/master
git cherry-pick -x FEATURE_COMMIT
```

Register `feature-source` once for each source repository.
Use a different remote name for another source repository.
Import prerequisite commits first when a feature depends on them.

Resolve conflicts and run the affected tests.
Adapt the feature when the source uses a different platform version.
Review the imported license notices.
Include the source repository URL and commit references in the pull request.
