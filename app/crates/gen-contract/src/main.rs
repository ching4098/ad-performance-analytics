use std::fs;
use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, ExitCode, Stdio};

use serde_json::Value;
use typify::{TypeSpace, TypeSpaceSettings};

const HEADER: &str = "#![allow(clippy::all, clippy::pedantic, unused_imports, dead_code)]\n\n";

fn tolerate_unknown_fields(node: &mut Value) {
    match node {
        Value::Object(map) => {
            if map.get("additionalProperties") == Some(&Value::Bool(false)) {
                map.remove("additionalProperties");
            }
            if let Some(variants) = map.remove("anyOf") {
                map.insert("oneOf".to_string(), variants);
            }
            if let Some(Value::Array(variants)) = map.get_mut("oneOf") {
                variants.sort_by_key(|variant| !names_a_finished_job(variant));
            }
            if let Some(Value::Object(properties)) = map.get_mut("properties") {
                properties.values_mut().for_each(drop_title);
            }
            if let Some(items) = map.get_mut("items") {
                drop_title(items);
            }
            map.values_mut().for_each(tolerate_unknown_fields);
        }
        Value::Array(items) => items.iter_mut().for_each(tolerate_unknown_fields),
        _ => {}
    }
}

fn names_a_finished_job(variant: &Value) -> bool {
    variant
        .get("$ref")
        .and_then(Value::as_str)
        .is_some_and(|target| target.contains("FinishedJob"))
}

fn drop_title(node: &mut Value) {
    if let Value::Object(map) = node
        && matches!(map.get("title"), Some(Value::String(_)))
    {
        map.remove("title");
    }
}

fn rustfmt(source: &str) -> Result<String, String> {
    let mut child = Command::new("rustfmt")
        .args(["--edition", "2024", "--emit", "stdout"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .map_err(|e| format!("cannot run rustfmt: {e}"))?;
    child
        .stdin
        .take()
        .ok_or("no stdin")?
        .write_all(source.as_bytes())
        .map_err(|e| e.to_string())?;
    let output = child.wait_with_output().map_err(|e| e.to_string())?;
    if !output.status.success() {
        return Err("rustfmt failed".to_string());
    }
    String::from_utf8(output.stdout).map_err(|e| e.to_string())
}

const LIMIT_KEYWORDS: [&str; 7] = [
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "maxBytes",
    "formatMinimum",
    "pattern",
];

fn screaming(name: &str) -> String {
    let mut out = String::new();
    for (i, c) in name.chars().enumerate() {
        if c.is_ascii_uppercase() && i > 0 {
            out.push('_');
        }
        out.push(c.to_ascii_uppercase());
    }
    out
}

fn constant(name: &str, keyword: &str, value: &Value) -> Result<String, String> {
    let ident = format!("{}_{}", screaming(name), screaming(keyword));
    match (keyword, value) {
        ("minLength" | "maxLength", Value::Number(n)) => n
            .as_u64()
            .map(|n| format!("pub const {ident}: usize = {n};")),
        ("minimum" | "maximum" | "maxBytes", Value::Number(n)) => {
            n.as_u64().map(|n| format!("pub const {ident}: u64 = {n};"))
        }
        ("formatMinimum" | "pattern", Value::String(text)) => {
            Some(format!("pub const {ident}: &str = {text:?};"))
        }
        _ => None,
    }
    .ok_or_else(|| format!("{name}.{keyword} is not a limit gen-contract can write: {value}"))
}

fn limits(schema: &Value) -> Result<String, String> {
    let defs = schema
        .get("$defs")
        .and_then(Value::as_object)
        .ok_or("the schema has no $defs")?;
    let mut lines = Vec::new();
    for (name, def) in defs {
        if def.get("properties").is_some() {
            continue;
        }
        for keyword in LIMIT_KEYWORDS {
            if let Some(value) = def.get(keyword) {
                lines.push(constant(name, keyword, value)?);
            }
        }
    }
    Ok(format!("pub mod limits {{\n{}\n}}\n", lines.join("\n")))
}

fn generate(schema_text: &str) -> Result<String, String> {
    let mut schema: Value = serde_json::from_str(schema_text).map_err(|e| e.to_string())?;
    let limits = limits(&schema)?;
    tolerate_unknown_fields(&mut schema);
    let root: schemars::schema::RootSchema =
        serde_json::from_value(schema).map_err(|e| e.to_string())?;
    let mut space = TypeSpace::new(&TypeSpaceSettings::default());
    space.add_root_schema(root).map_err(|e| e.to_string())?;
    let stream = space.to_stream().map_err(|e| e.to_string())?;
    let file: syn::File = syn::parse2(stream).map_err(|e| e.to_string())?;
    let body: String = prettyplease::unparse(&file)
        .lines()
        .filter(|line| {
            let line = line.trim_start();
            !line.starts_with("///") && !line.starts_with("//!")
        })
        .map(|line| {
            format!(
                "{line}
"
            )
        })
        .collect();
    rustfmt(&format!("{HEADER}{body}\n{limits}"))
}

fn main() -> ExitCode {
    let manifest = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    let schema_path = manifest.join("../../../docs/contract/v1.schema.json");
    let out_path = manifest.join("../adperf-client/src/contract.rs");
    let check = std::env::args().any(|arg| arg == "--check");
    let schema_text = match fs::read_to_string(&schema_path) {
        Ok(text) => text,
        Err(e) => {
            eprintln!("cannot read {}: {e}", schema_path.display());
            return ExitCode::FAILURE;
        }
    };
    let text = match generate(&schema_text) {
        Ok(text) => text,
        Err(e) => {
            eprintln!("cannot generate contract types: {e}");
            return ExitCode::FAILURE;
        }
    };
    if check {
        let current = fs::read_to_string(&out_path).unwrap_or_default();
        if current.lines().eq(text.lines()) {
            println!("app/crates/adperf-client/src/contract.rs is current");
            return ExitCode::SUCCESS;
        }
        eprintln!(
            "app/crates/adperf-client/src/contract.rs is stale. Run: cargo run -p gen-contract"
        );
        return ExitCode::FAILURE;
    }
    if let Err(e) = fs::write(&out_path, text) {
        eprintln!("cannot write {}: {e}", out_path.display());
        return ExitCode::FAILURE;
    }
    println!("wrote {}", out_path.display());
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::collections::BTreeSet;

    fn resolve<'a>(root: &'a Value, node: &'a Value) -> &'a Value {
        match node
            .get("$ref")
            .and_then(Value::as_str)
            .and_then(|target| target.strip_prefix("#/"))
        {
            Some(path) => resolve(root, path.split('/').fold(root, |at, key| &at[key])),
            None => node,
        }
    }

    fn signature(root: &Value, node: &Value) -> Option<BTreeSet<String>> {
        let node = resolve(root, node);
        let properties = node.get("properties")?.as_object()?;
        let mut found = BTreeSet::new();
        for key in node
            .get("required")?
            .as_array()?
            .iter()
            .filter_map(Value::as_str)
        {
            let property = resolve(root, properties.get(key)?);
            if let Some(constant) = property.get("const") {
                found.insert(format!("{key}={constant}"));
            } else if key == "data" {
                found.extend(
                    signature(root, property)?
                        .into_iter()
                        .map(|inner| format!("data.{inner}")),
                );
            } else {
                found.insert(key.to_string());
            }
        }
        Some(found)
    }

    fn shadowed(root: &Value, variants: &[Value]) -> Vec<(usize, usize)> {
        let signatures: Option<Vec<_>> = variants.iter().map(|v| signature(root, v)).collect();
        let Some(signatures) = signatures else {
            return Vec::new();
        };
        let mut found = Vec::new();
        for later in 1..signatures.len() {
            for earlier in 0..later {
                if signatures[earlier].is_subset(&signatures[later]) {
                    found.push((earlier, later));
                }
            }
        }
        found
    }

    fn unions<'a>(node: &'a Value, found: &mut Vec<&'a Vec<Value>>) {
        match node {
            Value::Object(map) => {
                if let Some(Value::Array(variants)) = map.get("oneOf") {
                    found.push(variants);
                }
                map.values().for_each(|inner| unions(inner, found));
            }
            Value::Array(items) => items.iter().for_each(|inner| unions(inner, found)),
            _ => {}
        }
    }

    #[test]
    fn no_union_variant_has_required_fields_an_earlier_variant_already_matches() {
        let text = fs::read_to_string(
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../../docs/contract/v1.schema.json"),
        )
        .expect("schema");
        let mut schema: Value = serde_json::from_str(&text).expect("json");
        tolerate_unknown_fields(&mut schema);
        let mut found = Vec::new();
        unions(&schema, &mut found);
        assert!(found.len() > 5, "found only {} unions", found.len());
        for variants in found {
            let hidden = shadowed(&schema, variants);
            assert!(
                hidden.is_empty(),
                "an untagged read would pick an earlier variant for a later one: {:?}",
                hidden
                    .iter()
                    .map(|(earlier, later)| (&variants[*earlier], &variants[*later]))
                    .collect::<Vec<_>>()
            );
        }
    }

    #[test]
    fn a_later_variant_holding_every_field_of_an_earlier_one_is_caught() {
        let root = json!({
            "$defs": {
                "Plain": {"properties": {"id": {}}, "required": ["id"]},
                "Finished": {"properties": {"id": {}, "result": {}}, "required": ["id", "result"]}
            }
        });
        let plain = json!({"$ref": "#/$defs/Plain"});
        let finished = json!({"$ref": "#/$defs/Finished"});
        assert_eq!(
            shadowed(&root, &[plain.clone(), finished.clone()]),
            vec![(0, 1)]
        );
        assert!(shadowed(&root, &[finished, plain]).is_empty());
    }

    #[test]
    fn a_constant_tells_two_variants_with_the_same_field_names_apart() {
        let root = json!({
            "$defs": {
                "A": {"properties": {"state": {"const": "a"}}, "required": ["state"]},
                "B": {"properties": {"state": {"const": "b"}}, "required": ["state"]}
            }
        });
        let both = [json!({"$ref": "#/$defs/A"}), json!({"$ref": "#/$defs/B"})];
        assert!(shadowed(&root, &both).is_empty());
    }
}
