# Lessons Learned

Append-only log for real and reproducible failures in this repository. Use current code, tests, `docs/README.md`, and `docs/baseline.md` for ordinary work. Search this file only when debugging a repeated symptom or environment-specific issue.

Never include secrets, credentials, private task inputs, or full private paths.

## Entry Format

```text
## [YYYY-MM-DD] Short topic

Tried: what was attempted
Observed: how the failure appeared
Cause: confirmed cause, or "unconfirmed"
Lesson: what to do next time
Related: files, commands, or documentation
```

---

## [2026-07-16] Windows bash alias did not perform syntax validation

Tried: Ran `bash -n` through the Windows system `bash.exe` alias.

Observed: The command printed a WSL installation message instead of parsing the script, but returned a successful exit code.

Cause: The resolved executable was the Windows WSL launcher, and no Linux distribution was installed.

Lesson: On this workstation, use the Git for Windows Bash executable for shell syntax checks and verify that the parser produced no launcher message.

Related: `infra/deploy.sh`, `core/logbook/cron_wrapper.sh`, `docs/baseline.md`
