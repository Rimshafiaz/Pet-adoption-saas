import ts from "typescript";

export type SchemaObject = {
  $ref?: string;
  type?: string | string[];
  format?: string;
  enum?: unknown[];
  const?: unknown;
  anyOf?: SchemaObject[];
  oneOf?: SchemaObject[];
  allOf?: SchemaObject[];
  items?: SchemaObject;
  properties?: Record<string, SchemaObject>;
  required?: string[];
};

type MediaContent = Record<string, { schema?: SchemaObject }>;

type Operation = {
  requestBody?: { content?: MediaContent };
  responses?: Record<string, { content?: MediaContent }>;
};

export type OpenApiSpec = {
  paths: Record<string, Record<string, Operation>>;
  components: { schemas: Record<string, SchemaObject> };
};

export type Direction = "request" | "response" | "multipart";

export type Finding = { type: string; field?: string; problem: string };

export type ComparisonResult = {
  checked: string[];
  mismatches: Finding[];
  unsupported: Finding[];
  directions: Map<string, Set<Direction>>;
};

export type CompareOptions = {
  excluded: Record<string, string>;
};

const HTTP_METHODS = new Set(["get", "put", "post", "delete", "options", "head", "patch", "trace"]);

function refName(ref: string): string {
  return ref.slice(ref.lastIndexOf("/") + 1);
}

function collectRefs(schema: SchemaObject | undefined, into: Set<string>, spec: OpenApiSpec) {
  if (!schema) return;
  if (schema.$ref) {
    const name = refName(schema.$ref);
    if (into.has(name)) return;
    into.add(name);
    collectRefs(spec.components.schemas[name], into, spec);
    return;
  }
  for (const part of [...(schema.anyOf ?? []), ...(schema.oneOf ?? []), ...(schema.allOf ?? [])]) {
    collectRefs(part, into, spec);
  }
  collectRefs(schema.items, into, spec);
  for (const property of Object.values(schema.properties ?? {})) collectRefs(property, into, spec);
}

export function schemaDirections(spec: OpenApiSpec): Map<string, Set<Direction>> {
  const directions = new Map<string, Set<Direction>>();
  const mark = (schema: SchemaObject | undefined, direction: Direction) => {
    const names = new Set<string>();
    collectRefs(schema, names, spec);
    for (const name of names) {
      if (!directions.has(name)) directions.set(name, new Set());
      directions.get(name)!.add(direction);
    }
  };
  for (const item of Object.values(spec.paths)) {
    for (const [method, operation] of Object.entries(item)) {
      if (!HTTP_METHODS.has(method)) continue;
      for (const [mediaType, media] of Object.entries(operation.requestBody?.content ?? {})) {
        mark(media.schema, mediaType === "application/json" ? "request" : "multipart");
      }
      for (const [status, response] of Object.entries(operation.responses ?? {})) {
        if (!status.startsWith("2")) continue;
        for (const media of Object.values(response.content ?? {})) mark(media.schema, "response");
      }
    }
  }
  return directions;
}

type Shape = { atoms: string[]; unsupported?: string };

function sorted(atoms: Iterable<string>): string[] {
  return [...new Set(atoms)].sort();
}

function schemaShape(schema: SchemaObject, spec: OpenApiSpec): Shape {
  const atoms: string[] = [];
  let unsupported: string | undefined;
  const visit = (node: SchemaObject) => {
    if (node.$ref) {
      const name = refName(node.$ref);
      const target = spec.components.schemas[name];
      if (target?.enum) {
        visit(target);
      } else {
        atoms.push(`ref:${name}`);
      }
      return;
    }
    if (node.anyOf || node.oneOf) {
      for (const part of [...(node.anyOf ?? []), ...(node.oneOf ?? [])]) visit(part);
      return;
    }
    if (node.allOf) {
      unsupported = "allOf composition";
      return;
    }
    if (node.const !== undefined) {
      atoms.push(`lit:${JSON.stringify(node.const)}`);
      return;
    }
    if (node.enum) {
      for (const value of node.enum) atoms.push(`lit:${JSON.stringify(value)}`);
      return;
    }
    const types = Array.isArray(node.type) ? node.type : node.type ? [node.type] : [];
    if (types.length === 0) {
      unsupported = "schema without a type";
      return;
    }
    for (const type of types) {
      if (type === "string") atoms.push("string");
      else if (type === "integer" || type === "number") atoms.push("number");
      else if (type === "boolean") atoms.push("boolean");
      else if (type === "null") atoms.push("null");
      else if (type === "array") {
        const inner = node.items ? schemaShape(node.items, spec) : { atoms: [], unsupported: "array without items" };
        if (inner.unsupported) unsupported = inner.unsupported;
        atoms.push(`array<${inner.atoms.join("|")}>`);
      } else {
        unsupported = `inline ${type}`;
      }
    }
  };
  visit(schema);
  return { atoms: sorted(atoms), unsupported };
}

function typeShape(type: ts.Type, checker: ts.TypeChecker): Shape {
  const atoms: string[] = [];
  let unsupported: string | undefined;
  let sawTrue = false;
  let sawFalse = false;
  const members = type.isUnion() ? type.types : [type];
  for (const member of members) {
    const flags = member.flags;
    if (flags & ts.TypeFlags.Null) atoms.push("null");
    else if (flags & ts.TypeFlags.Undefined) atoms.push("undefined");
    else if (flags & ts.TypeFlags.StringLiteral) atoms.push(`lit:${JSON.stringify((member as ts.StringLiteralType).value)}`);
    else if (flags & ts.TypeFlags.NumberLiteral) atoms.push(`lit:${JSON.stringify((member as ts.NumberLiteralType).value)}`);
    else if (flags & ts.TypeFlags.BooleanLiteral) {
      if (checker.typeToString(member) === "true") sawTrue = true;
      else sawFalse = true;
    } else if (flags & ts.TypeFlags.String) atoms.push("string");
    else if (flags & ts.TypeFlags.Number) atoms.push("number");
    else if (flags & ts.TypeFlags.Boolean) atoms.push("boolean");
    else if (checker.isArrayType(member)) {
      const [element] = checker.getTypeArguments(member as ts.TypeReference);
      const inner = typeShape(element, checker);
      if (inner.unsupported) unsupported = inner.unsupported;
      atoms.push(`array<${inner.atoms.join("|")}>`);
    } else if (flags & (ts.TypeFlags.Object | ts.TypeFlags.Intersection)) {
      const name = member.aliasSymbol?.name;
      if (name) atoms.push(`ref:${name}`);
      else unsupported = `anonymous object type ${checker.typeToString(member)}`;
    } else {
      unsupported = `type ${checker.typeToString(member)}`;
    }
  }
  if (sawTrue && sawFalse) atoms.push("boolean");
  else if (sawTrue) atoms.push("lit:true");
  else if (sawFalse) atoms.push("lit:false");
  return { atoms: sorted(atoms), unsupported };
}

function exportedTypes(program: ts.Program, entry: string): Map<string, ts.Type> {
  const checker = program.getTypeChecker();
  const source = program.getSourceFile(entry);
  if (!source) throw new Error(`Entry file not found: ${entry}`);
  const moduleSymbol = checker.getSymbolAtLocation(source);
  if (!moduleSymbol) throw new Error(`Entry file has no exports: ${entry}`);
  const result = new Map<string, ts.Type>();
  for (const exported of checker.getExportsOfModule(moduleSymbol)) {
    const symbol = exported.flags & ts.SymbolFlags.Alias ? checker.getAliasedSymbol(exported) : exported;
    if (!(symbol.flags & ts.SymbolFlags.TypeAlias)) continue;
    result.set(exported.name, checker.getDeclaredTypeOfSymbol(symbol));
  }
  return result;
}

export function compareTypes(
  program: ts.Program,
  entry: string,
  spec: OpenApiSpec,
  options: CompareOptions,
): ComparisonResult {
  const checker = program.getTypeChecker();
  const schemas = spec.components.schemas;
  const directions = schemaDirections(spec);
  const types = exportedTypes(program, entry);
  const mismatches: Finding[] = [];
  const unsupported: Finding[] = [];
  const checked: string[] = [];

  for (const name of Object.keys(schemas).sort()) {
    if (name in options.excluded) continue;
    if (!types.has(name)) mismatches.push({ type: name, problem: "no exported frontend type for this schema" });
  }
  for (const name of Object.keys(options.excluded)) {
    if (!(name in schemas)) mismatches.push({ type: name, problem: "excluded schema no longer exists" });
    if (types.has(name)) mismatches.push({ type: name, problem: "excluded schema also has a frontend type" });
  }

  for (const [name, type] of [...types].sort(([a], [b]) => a.localeCompare(b))) {
    const schema = schemas[name];
    if (!schema) {
      mismatches.push({ type: name, problem: "exported frontend type has no schema" });
      continue;
    }
    if (name in options.excluded) continue;
    checked.push(name);
    const used = directions.get(name) ?? new Set<Direction>();

    if (schema.enum) {
      const expected = schemaShape(schema, spec).atoms.join("|");
      const actual = typeShape(type, checker);
      if (actual.unsupported) unsupported.push({ type: name, problem: actual.unsupported });
      if (actual.atoms.join("|") !== expected) {
        mismatches.push({ type: name, problem: `enum values ${actual.atoms.join("|")} != ${expected}` });
      }
      continue;
    }

    if (!schema.properties) {
      unsupported.push({ type: name, problem: "schema is neither an enum nor an object" });
      continue;
    }
    if (used.size === 0) {
      mismatches.push({ type: name, problem: "schema is not used by any operation" });
      continue;
    }
    if (used.has("request") && used.has("response")) {
      unsupported.push({ type: name, problem: "schema is used as both request and response" });
    }
    const isRequest = used.has("request");
    const required = new Set(schema.required ?? []);
    const properties = new Map(checker.getPropertiesOfType(type).map((property) => [property.name, property]));

    for (const field of Object.keys(schema.properties)) {
      if (!properties.has(field)) mismatches.push({ type: name, field, problem: "missing in frontend type" });
    }
    for (const field of properties.keys()) {
      if (!(field in schema.properties)) mismatches.push({ type: name, field, problem: "not in the API schema" });
    }

    for (const [field, fieldSchema] of Object.entries(schema.properties)) {
      const property = properties.get(field);
      if (!property) continue;
      const optional = (property.flags & ts.SymbolFlags.Optional) !== 0;
      if (isRequest && optional === required.has(field)) {
        mismatches.push({
          type: name,
          field,
          problem: required.has(field) ? "required by the API but optional in the frontend" : "optional in the API but required in the frontend",
        });
      }
      if (!isRequest && optional) {
        mismatches.push({ type: name, field, problem: "response fields are always present and must not be optional" });
      }
      const actual = typeShape(checker.getTypeOfSymbol(property), checker);
      const filtered = optional ? actual.atoms.filter((atom) => atom !== "undefined") : actual.atoms;
      const expected = schemaShape(fieldSchema, spec);
      if (expected.unsupported) unsupported.push({ type: name, field, problem: `API: ${expected.unsupported}` });
      if (actual.unsupported) unsupported.push({ type: name, field, problem: `frontend: ${actual.unsupported}` });
      if (filtered.join("|") !== expected.atoms.join("|")) {
        mismatches.push({ type: name, field, problem: `type ${filtered.join("|")} != ${expected.atoms.join("|")}` });
      }
    }
  }

  return { checked, mismatches, unsupported, directions };
}

export const COMPILER_OPTIONS: ts.CompilerOptions = {
  strict: true,
  noEmit: true,
  skipLibCheck: true,
  target: ts.ScriptTarget.ES2022,
  module: ts.ModuleKind.ESNext,
  moduleResolution: ts.ModuleResolutionKind.Bundler,
};

export function programFromFiles(files: Record<string, string>): ts.Program {
  const host = ts.createCompilerHost(COMPILER_OPTIONS);
  const original = { getSourceFile: host.getSourceFile, fileExists: host.fileExists, readFile: host.readFile };
  host.fileExists = (fileName) => fileName in files || original.fileExists(fileName);
  host.readFile = (fileName) => files[fileName] ?? original.readFile(fileName);
  host.getSourceFile = (fileName, languageVersion, onError, shouldCreate) =>
    fileName in files
      ? ts.createSourceFile(fileName, files[fileName], languageVersion, true)
      : original.getSourceFile(fileName, languageVersion, onError, shouldCreate);
  return ts.createProgram(Object.keys(files), COMPILER_OPTIONS, host);
}
