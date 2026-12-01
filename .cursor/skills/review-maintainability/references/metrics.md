# Metrics and Static Analysis

If static-analysis results are available, treat them as diagnostic signals rather than
definitions of maintainability.

Examples include:

* cyclomatic complexity;
* cognitive complexity;
* duplication percentage;
* function or file size;
* dependency counts;
* dependency cycles;
* lint warnings;
* test coverage;
* dead-code analysis.

Investigate significant findings, but do not recommend changes solely to improve a metric.

A refactor that lowers a complexity score while making the system harder to understand is not an
improvement.

A clearer design with a higher metric score is not a regression.

Do not optimize implementation code for static-analysis thresholds unless repository policy
explicitly requires the threshold.
