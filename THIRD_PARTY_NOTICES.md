# Third-party notices

## Bundled test assets

The repository includes axe-core under `tests/vendor/axe-core` for accessibility tests.
Its [license](tests/vendor/axe-core/LICENSE) and [third-party notices](tests/vendor/axe-core/LICENSE-3RD-PARTY.txt) remain included.
These assets are used by tests, not loaded into ordinary application pages.

## Downloaded dependencies

Setup downloads Python packages listed in `requirements-lock.txt`.
Their own licenses apply. The source preview does not redistribute their installed environments.

Setup also downloads PostgreSQL binaries from EnterpriseDB and pinned MiniLM assets from Hugging Face.
The downloaded distributions retain their own terms.
Model weights and PostgreSQL binaries are not included in this source repository or source ZIP.
The pinned model is [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2).
The model setup script records the revision and expected asset hashes.

## Design and documentation references

The visual direction was informed by [the supplied Binance design description](https://getdesign.md/binance/design-md).
FilingLens uses its own document/lens mark, system fonts and application styles.
No Binance logo or proprietary font package is included.

The public documentation structure was informed by the owner's
[Token Mods](https://github.com/jpet121/Codex-Token-Mods) and
[Codex Detox](https://github.com/jpet121/Codex-Detox) repositories.
They are publishing examples, not FilingLens runtime dependencies.

The writing review references [ASD-STE100](https://www.asd-ste100.org/).
The standard is not bundled. The local checklist does not certify compliance.

## Project license status

Original FilingLens software and project documentation use the [MIT license](LICENSE).
Authlib and joserfc use BSD terms, and itsdangerous uses BSD terms.
Installed package distributions retain their own license files.
The project license does not grant rights to third-party source content or replace dependency terms.
Historical input records and notices retain their documented authority.
