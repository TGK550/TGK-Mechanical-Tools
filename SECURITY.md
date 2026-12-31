# Security policy

## Report a suspected vulnerability

Please keep vulnerability details out of public issues, pull requests and
sample files.

1. Open the repository's **Security** tab. If GitHub offers **Report a
   vulnerability**, use that private form.
2. If the option is unavailable, open a public issue titled **Request for a
   private security reporting channel**. Ask the maintainers to enable private
   reporting. Withhold technical details and attachments until a private
   channel is available.
3. In the private report, include the affected release, Blender version,
   platform, expected behavior and potential impact. Describe the smallest
   safe reproduction using synthetic data. Omit credentials, private file
   paths, personal data and proprietary scenes.

Please allow time for maintainers to reproduce the issue and coordinate a fix
before sharing technical details publicly.

## Scope and maintenance

Security review covers the extension, its report writers, example generators,
build scripts and published packages. Start with the latest stable release if
you can do so safely. Include older affected versions when known. Older
release branches have no guaranteed backports.

Examples of relevant concerns include unexpected network activity, file writes
outside a chosen destination, disclosure of unrelated scene data and active
content injected into exported reports. For ordinary calculation or interface
bugs, use the [contribution guide](CONTRIBUTING.md).

## Handling files

Compare the downloaded package's SHA-256 with the checksum for that release.
A match checks file integrity. Use a trusted release source and review scripts
before running them. Treat scene files and reports from unknown sources as
untrusted. Review exported object names, collections and frame data before
sharing a report.
