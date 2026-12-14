# Contributing

Use a focused branch and preserve existing trading behavior through regression backend.tests.
Run checks from README before submitting changes. Keep one frontend and one public API.
Strategies never execute orders. Introduce broker dependencies only inside integrations,
and keep native MT5 imports within the terminal gateway package.

New handwritten source has a 150-line preference and 200-line hard limit. Do not hide
complexity through compressed statements or undocumented exemptions. See QUALITY.md for
verified notebook exports and the exact scope of automated checks.

Add tests before changing financial decisions, command processing, authentication,
configuration precedence, or execution recovery. Unit tests inject brokers; they do not
connect to a terminal. Never run manual diagnostic scripts as a substitute for backend.tests.

Use stable strategy IDs, versioned defaults, schema validation, and changelogs. Keep
historical performance labels explicit. Do not add hardcoded profit recommendations.
