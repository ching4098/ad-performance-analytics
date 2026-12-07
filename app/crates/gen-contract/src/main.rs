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

fn generate(schema_text: &str) -> Result<String, String> {
    let mut schema: Value = serde_json::from_str(schema_text).map_err(|e| e.to_string())?;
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
    rustfmt(&format!("{HEADER}{body}"))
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
