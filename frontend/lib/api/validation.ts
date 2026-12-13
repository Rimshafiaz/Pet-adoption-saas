import { ApiError, type ValidationIssue } from "@/lib/api/request";

export type FormErrors = {
  fields: Record<string, string>;
  form: string[];
};

const VALUE_ERROR_PREFIX = /^Value error,\s*/;

function fieldKey(loc: ValidationIssue["loc"]): string {
  const path = loc[0] === "body" ? loc.slice(1) : loc;
  return path.map(String).join(".");
}

function friendlyMessage(issue: ValidationIssue): string {
  if (issue.type === "string_too_short" && /at least 1 character/.test(issue.msg)) {
    return "This field is required";
  }
  if (issue.type === "missing") return "This field is required";
  return issue.msg.replace(VALUE_ERROR_PREFIX, "");
}

export function emptyFormErrors(): FormErrors {
  return { fields: {}, form: [] };
}

export function hasFormErrors(errors: FormErrors): boolean {
  return errors.form.length > 0 || Object.keys(errors.fields).length > 0;
}

export function validationErrors(error: unknown): FormErrors | null {
  if (!(error instanceof ApiError) || error.status !== 422 || !Array.isArray(error.detail)) return null;
  const errors = emptyFormErrors();
  for (const issue of error.detail) {
    const key = fieldKey(issue.loc);
    const message = friendlyMessage(issue);
    if (key === "") {
      if (!errors.form.includes(message)) errors.form.push(message);
    } else if (!(key in errors.fields)) {
      errors.fields[key] = message;
    }
  }
  return errors;
}
