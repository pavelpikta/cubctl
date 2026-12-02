# Security policy

## Supported versions
Only the latest 2.x release receives fixes.

## Reporting a vulnerability
Please report privately via GitHub: **Security** tab → **Report a vulnerability** ([private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)). Do not open a public issue.

Include the version (`cubctl --version`), steps to reproduce and the impact. **Never include real tokens, device codes or the contents of `~/.cub/config.json`.**

## Scope
In scope: handling of tokens and the config file (permissions, leaks to logs/argv/errors), request construction, migration/backup files, the publish workflow.
Out of scope: vulnerabilities in the CUB service or API itself — report those to its operators.
