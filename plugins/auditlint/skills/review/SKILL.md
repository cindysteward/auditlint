---
name: review
description: Reviews a comparison, code and prose together, for confound leakage, statistical test selection, multiple-comparison correction, fit/eval leakage, and claims that outrun the design. Dispatches a code-analysis subagent and a prose-analysis subagent in parallel and merges their findings. Applies to clinical trials, product experiments, model comparisons, and demographic comparisons.
---

Target: the file, directory, or content given with this command.

1. Separate analysis code from written analysis if the target is a directory.
2. Dispatch design-scanner on the code and prose-checker on the text via the Task tool, in parallel where both are present.
3. Merge the returned findings. Where a code finding and a prose finding describe the same comparison, combine them into one entry, and raise the combined severity to BLOCKING if either sub-review reached BLOCKING.
4. Present the merged findings ordered by severity, each with location, a short quotation of the claim or code line, the statistical basis, the recommended correction, and any recomputed numbers.
5. Close with a count by severity. State plainly if a BLOCKING finding remains rather than summarising around it.