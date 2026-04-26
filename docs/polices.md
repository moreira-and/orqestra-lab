# GUARDRAIL USAGE POLICY

## Objective

Establish mandatory governance for the use of **guardrails defined in `docs/rules/` during generation workflows and tasks**.

This policy ensures that rule enforcement is **systematic, consistent, and structurally integrated** into all generation pipelines.

Guardrails must be applied through **explicit rule loading**, not by developer assumption or convention.

---

# Scope

This policy applies to:

- Workflow definitions
- Task definitions
- Prompt pipelines
- LLM generation flows
- Automation scripts
- Any orchestration layer responsible for generating, transforming, or processing artifacts

Examples include:

- SQL processing pipelines
- Code generation pipelines
- Schema generation pipelines
- Prompt orchestration chains
- LLM-based automation tasks

---

# Guardrail Rule Source

All guardrails must be defined in the official repository directory:

```

docs/rules/

````

Each rule file defines the **constraints, validations, or restrictions required for a specific activity context**.

Only rule files located in this directory are considered **official and valid**.

---

# Guarded Context Principle

Activities executed in workflows or tasks may belong to a **guarded context**.

A guarded context represents an activity category that requires mandatory rule enforcement.

Examples of guarded contexts include:

- SQL query processing
- code generation
- command execution
- schema generation
- external system interaction

Each guarded context may have one or more rule files associated with it.

---

# Mandatory Context Verification

Every workflow or task must determine whether the executed activity belongs to a guarded context.

If a guarded context applies, the workflow or task **must explicitly load and enforce the corresponding rule file(s)**.

Guardrails must never be assumed to be optional.

---

# Mandatory Rule Enforcement

When a guarded context is detected:

- the corresponding rule file from `docs/rules/` must be loaded
- rule enforcement must occur **before generation or transformation**
- rule enforcement must occur **after generation or transformation**
- execution must terminate immediately if a rule violation is detected

Rule enforcement must be implemented **structurally within the workflow or task definition**.

---

# Rule Loading Requirement

Workflows and tasks must reference guardrail rule files explicitly.

Example structure:

```yaml
stages:

  - name: validate_input
    prompt: ../docs/rules/<rule_file>.md

  - name: generation_or_transformation

  - name: validate_output
    prompt: ../docs/rules/<rule_file>.md
````

Rule paths must reference the official repository location.

---

# Prohibited Practices

The following practices are not permitted:

## Omitted Guardrails

Processing activities that belong to a guarded context without loading the corresponding rule file.

## Implicit Guardrail Assumptions

Assuming guardrails are unnecessary because the workflow appears safe.

## Partial Validation

Executing guardrails only before or only after generation.

## Non-official Rule Files

Using rule definitions located outside `docs/rules/`.

## Ignoring Rule Violations

Continuing execution after a rule violation has been detected.

---

# Compliance Requirements

A workflow or task is compliant only if the following conditions are satisfied:

| Requirement                            | Status   |
| -------------------------------------- | -------- |
| Guarded context applicability verified | Required |
| Official rule file loaded              | Required |
| Validation before generation           | Required |
| Validation after generation            | Required |
| Execution aborts on violation          | Required |

All requirements must be satisfied.

---

# Enforcement

If a workflow or task processes an activity that belongs to a guarded context and the required guardrail rule is not enforced, the workflow must be considered:

* **invalid**
* **unsafe**
* **non-compliant**

Execution must be rejected.

---

# Code Review Requirements

During review of workflows or tasks, reviewers must verify:

1. Whether the activity belongs to a guarded context.
2. Whether the corresponding rule file from `docs/rules/` is explicitly loaded.
3. Whether validation occurs before and after generation or transformation.
4. Whether rule violations stop execution.

---

# Policy Violation

A workflow or task violates this policy if:

* guarded context applicability is not verified
* a guarded context is detected but rule files are not loaded
* validation occurs only once
* rule violations do not stop execution
* unofficial rule files are used

Non-compliant workflows must not be executed or deployed.

---

# Summary

All generation workflows must respect the following invariant:

```
activity
  ↓
guarded context verification
  ↓
load rule(s) from docs/rules/
  ↓
pre-validation
  ↓
generation or transformation
  ↓
post-validation
  ↓
downstream processing
```

Guardrail enforcement is mandatory whenever a guarded context applies.

```
