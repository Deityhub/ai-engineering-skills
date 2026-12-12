# Evidence Standards

Every finding must contain:

- File and line or a reproducible diff range.
- The exact command that found or disproved the concern.
- Exit code and concise observed output.
- Impact and a precise corrective action.

Any check that cannot be run is `unknown`, not pass or fail unless an observed failure proves otherwise.

Quotes and summaries are secondary evidence. Do not cite a tool as executed unless output was observed.
