use std::collections::BTreeMap;
use std::fs;
use std::path::{Component, Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use serde::{Deserialize, Serialize};
use sha1::{Digest, Sha1};

use crate::contract::limits;

pub const EXPORT_EXTENSION: &str = "csv";
pub const SIZE_LIMIT: u64 = limits::LOCAL_FILE_MAX_BYTES;
pub const HANDLE_LIMIT: usize = 8;
pub const PREVIEW_TARGET: &str = "/uploads/preview";
pub const COMMIT_TARGET: &str = "/uploads/commit";
pub const NAME_LIMIT: usize = limits::DIMENSION_NAME_MAX_LENGTH;
pub const HEADER_LIMIT: usize = limits::DIMENSION_HEADER_MAX_LENGTH;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Rejection {
    Missing,
    NotAFile,
    Symlink,
    ParentSegment,
    WrongExtension,
    TooLarge,
    Unreadable,
    Several,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ExportFile {
    path: PathBuf,
    name: String,
}

pub fn validate(path: &Path) -> Result<ExportFile, Rejection> {
    if path.components().any(|part| part == Component::ParentDir) {
        return Err(Rejection::ParentSegment);
    }
    let meta = fs::symlink_metadata(path).map_err(|e| match e.kind() {
        std::io::ErrorKind::NotFound => Rejection::Missing,
        _ => Rejection::Unreadable,
    })?;
    if meta.file_type().is_symlink() {
        return Err(Rejection::Symlink);
    }
    if !meta.is_file() {
        return Err(Rejection::NotAFile);
    }
    let allowed = path
        .extension()
        .and_then(|e| e.to_str())
        .is_some_and(|e| e.eq_ignore_ascii_case(EXPORT_EXTENSION));
    if !allowed {
        return Err(Rejection::WrongExtension);
    }
    if meta.len() > SIZE_LIMIT {
        return Err(Rejection::TooLarge);
    }
    let canonical = fs::canonicalize(path).map_err(|_| Rejection::Unreadable)?;
    let name = canonical
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or(Rejection::Unreadable)?
        .to_string();
    canonical.to_str().ok_or(Rejection::Unreadable)?;
    Ok(ExportFile {
        path: canonical,
        name,
    })
}

#[derive(Clone, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(try_from = "String")]
pub struct HandleId(String);

impl TryFrom<String> for HandleId {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if text.len() == 16 && text.bytes().all(|b| b.is_ascii_hexdigit()) {
            Ok(HandleId(text))
        } else {
            Err(format!("{text:?} is not an upload handle"))
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize, PartialOrd, Ord)]
#[serde(try_from = "String")]
pub struct DimensionName(String);

impl TryFrom<String> for DimensionName {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        let allowed = |c: char| c.is_ascii_alphanumeric() || c == '_';
        if !text.is_empty() && text.len() <= NAME_LIMIT && text.chars().all(allowed) {
            Ok(DimensionName(text))
        } else {
            Err(format!(
                "{text:?} is not a breakdown name (1 to {NAME_LIMIT} letters, digits or underscores)"
            ))
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Header(String);

impl TryFrom<String> for Header {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if text.trim().is_empty() || text.chars().count() > HEADER_LIMIT {
            Err(format!("a column header is 1 to {HEADER_LIMIT} characters"))
        } else if text.chars().any(char::is_control) {
            Err("a column header cannot hold control characters".into())
        } else {
            Ok(Header(text))
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize, Default)]
#[serde(rename_all = "snake_case")]
pub enum UploadPlatform {
    #[default]
    Auto,
    GoogleAds,
    Meta,
    Tiktok,
    Amazon,
    Generic,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
pub struct Generation(u64);

#[cfg(kani)]
impl Generation {
    pub fn proving(number: u64) -> Generation {
        Generation(number)
    }
}

#[cfg(kani)]
impl HandleId {
    pub fn proving(tag: &str) -> HandleId {
        HandleId(tag.to_owned())
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PreviewRequest {
    pub body: String,
    pub generation: Generation,
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Default)]
#[serde(transparent)]
pub struct Overrides(BTreeMap<DimensionName, Header>);

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Chosen {
    pub handle: HandleId,
    pub name: String,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Dropped {
    Chosen(Chosen),
    Rejected { reason: Rejection },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum HandleError {
    UnknownHandle,
    NotPreviewed,
}

struct Entry {
    id: HandleId,
    file: ExportFile,
    previewed: Option<String>,
    generation: Generation,
}

#[derive(Default)]
pub struct Uploads {
    issued: u64,
    entries: Vec<Entry>,
}

impl Entry {
    fn reissue(&mut self) -> Generation {
        self.previewed = None;
        self.generation = Generation(self.generation.0 + 1);
        self.generation
    }

    fn accept(&mut self, generation: Generation, upload_id: String) {
        if self.generation == generation {
            self.previewed = Some(upload_id);
        }
    }
}

impl Uploads {
    pub fn hold(&mut self, file: ExportFile) -> Chosen {
        self.issued += 1;
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |d| d.as_nanos());
        let digest = Sha1::digest(format!("{}:{nanos}:{}", self.issued, file.path.display()));
        let id = HandleId(digest.iter().take(8).map(|b| format!("{b:02x}")).collect());
        if self.entries.len() == HANDLE_LIMIT {
            self.entries.remove(0);
        }
        let name = file.name.clone();
        self.entries.push(Entry {
            id: id.clone(),
            file,
            previewed: None,
            generation: Generation::default(),
        });
        Chosen { handle: id, name }
    }

    fn entry(&mut self, id: &HandleId) -> Result<&mut Entry, HandleError> {
        self.entries
            .iter_mut()
            .find(|e| &e.id == id)
            .ok_or(HandleError::UnknownHandle)
    }

    pub fn preview_body(
        &mut self,
        id: &HandleId,
        overrides: &Overrides,
        platform: UploadPlatform,
    ) -> Result<PreviewRequest, HandleError> {
        let entry = self.entry(id)?;
        let generation = entry.reissue();
        let path = entry.file.path.to_str().ok_or(HandleError::UnknownHandle)?;
        let body = serde_json::json!({
            "path": path,
            "platform": platform,
            "dimensions": overrides.0.iter().map(|(k, v)| (k.0.clone(), v.0.clone())).collect::<BTreeMap<_, _>>(),
        })
        .to_string();
        Ok(PreviewRequest { body, generation })
    }

    pub fn previewed(&mut self, id: &HandleId, generation: Generation, upload_id: String) {
        if let Ok(entry) = self.entry(id) {
            entry.accept(generation, upload_id);
        }
    }

    pub fn commit_body(&mut self, id: &HandleId) -> Result<String, HandleError> {
        let entry = self.entry(id)?;
        let upload_id = entry.previewed.as_ref().ok_or(HandleError::NotPreviewed)?;
        Ok(serde_json::json!({ "upload_id": upload_id }).to_string())
    }

    pub fn release(&mut self, id: &HandleId) {
        self.entries.retain(|e| &e.id != id);
    }
}

#[cfg(kani)]
mod proofs;

pub fn upload_id_of(body: &serde_json::Value) -> Option<String> {
    body.get("data")?
        .get("upload_id")?
        .as_str()
        .map(String::from)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    impl Uploads {
        fn held(&self) -> usize {
            self.entries.len()
        }
    }

    fn export(dir: &Path, name: &str, bytes: &[u8]) -> PathBuf {
        let path = dir.join(name);
        fs::write(&path, bytes).expect("write");
        path
    }

    fn held(uploads: &mut Uploads, dir: &Path) -> Chosen {
        let path = export(dir, "meta.csv", b"Day,Spend\n2026-03-01,1\n");
        uploads.hold(validate(&path).expect("valid"))
    }

    #[test]
    fn a_csv_file_is_accepted_with_its_canonical_path() {
        let dir = tempfile::tempdir().expect("dir");
        let path = export(dir.path(), "Meta.CSV", b"a,b\n");
        let file = validate(&path).expect("valid");
        assert_eq!(file.name, "Meta.CSV");
        assert_eq!(file.path, fs::canonicalize(&path).expect("canonical"));
    }

    #[test]
    fn a_missing_file_is_refused() {
        let dir = tempfile::tempdir().expect("dir");
        assert_eq!(
            validate(&dir.path().join("none.csv")),
            Err(Rejection::Missing)
        );
    }

    #[test]
    fn a_directory_is_refused_even_when_named_like_a_csv() {
        let dir = tempfile::tempdir().expect("dir");
        let folder = dir.path().join("exports.csv");
        fs::create_dir(&folder).expect("mkdir");
        assert_eq!(validate(&folder), Err(Rejection::NotAFile));
        assert_eq!(validate(dir.path()), Err(Rejection::NotAFile));
    }

    #[test]
    fn only_a_csv_extension_is_accepted() {
        let dir = tempfile::tempdir().expect("dir");
        for name in ["a.xlsx", "a.csv.txt", "a", "a.exe", ".csv"] {
            let path = export(dir.path(), name, b"x");
            assert_eq!(validate(&path), Err(Rejection::WrongExtension), "{name}");
        }
    }

    #[test]
    fn a_file_over_the_cap_is_refused_and_one_at_the_cap_is_not() {
        let dir = tempfile::tempdir().expect("dir");
        let at = dir.path().join("at.csv");
        fs::File::create(&at)
            .and_then(|f| f.set_len(SIZE_LIMIT))
            .expect("sparse file");
        assert!(validate(&at).is_ok());
        let over = dir.path().join("over.csv");
        fs::File::create(&over)
            .and_then(|f| f.set_len(SIZE_LIMIT + 1))
            .expect("sparse file");
        assert_eq!(validate(&over), Err(Rejection::TooLarge));
    }

    #[test]
    fn a_path_with_a_parent_segment_is_refused_before_it_is_read() {
        let dir = tempfile::tempdir().expect("dir");
        fs::create_dir(dir.path().join("sub")).expect("mkdir");
        export(dir.path(), "a.csv", b"x");
        let sneaky = dir.path().join("sub").join("..").join("a.csv");
        assert_eq!(validate(&sneaky), Err(Rejection::ParentSegment));
        assert_eq!(
            validate(Path::new("../../../etc/passwd")),
            Err(Rejection::ParentSegment)
        );
    }

    #[cfg(unix)]
    fn link(target: &Path, at: &Path) -> bool {
        std::os::unix::fs::symlink(target, at).is_ok()
    }

    #[cfg(windows)]
    fn link(target: &Path, at: &Path) -> bool {
        std::os::windows::fs::symlink_file(target, at).is_ok()
    }

    #[test]
    fn a_symlink_to_a_csv_is_refused() {
        let dir = tempfile::tempdir().expect("dir");
        let real = export(dir.path(), "real.csv", b"x");
        let alias = dir.path().join("alias.csv");
        if !link(&real, &alias) {
            eprintln!("symlinks are not permitted here, test skipped");
            return;
        }
        assert_eq!(validate(&alias), Err(Rejection::Symlink));
    }

    #[test]
    fn handles_are_unique_and_shaped_like_ids() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let a = held(&mut uploads, dir.path());
        let b = held(&mut uploads, dir.path());
        assert_ne!(a.handle, b.handle);
        assert!(HandleId::try_from(a.handle.0.clone()).is_ok());
        for bad in [
            "",
            "abc",
            "../etc/passwd",
            "zzzzzzzzzzzzzzzz",
            "0123456789abcdef0",
        ] {
            assert!(HandleId::try_from(bad.to_string()).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn a_handle_the_shell_never_issued_names_nothing() {
        let mut uploads = Uploads::default();
        let stranger = HandleId("0123456789abcdef".into());
        assert_eq!(
            uploads.preview_body(&stranger, &Overrides::default(), UploadPlatform::Auto),
            Err(HandleError::UnknownHandle)
        );
        assert_eq!(
            uploads.commit_body(&stranger),
            Err(HandleError::UnknownHandle)
        );
    }

    #[test]
    fn the_preview_body_carries_the_held_path_and_only_typed_overrides() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        let overrides: Overrides =
            serde_json::from_value(json!({"audience": "Audience"})).expect("overrides");
        let body: serde_json::Value = serde_json::from_str(
            &uploads
                .preview_body(&chosen.handle, &overrides, UploadPlatform::Auto)
                .expect("request")
                .body,
        )
        .expect("json");
        assert_eq!(body["platform"], "auto");
        assert_eq!(body["dimensions"], json!({"audience": "Audience"}));
        let sent = Path::new(body["path"].as_str().expect("path"));
        assert_eq!(
            sent,
            fs::canonicalize(dir.path().join("meta.csv")).expect("canonical")
        );
        assert_eq!(body.as_object().expect("object").len(), 3);
    }

    #[test]
    fn overrides_refuse_odd_names_and_headers() {
        for bad in [
            json!({"": "A"}),
            json!({"a b": "A"}),
            json!({"a/b": "A"}),
            json!({"a": ""}),
            json!({"a": "x\ny"}),
        ] {
            assert!(
                serde_json::from_value::<Overrides>(bad.clone()).is_err(),
                "{bad}"
            );
        }
        assert!(
            serde_json::from_value::<Overrides>(json!({"x_audience": "Audience (all)"})).is_ok()
        );
    }

    #[test]
    fn commit_needs_a_preview_and_sends_the_service_s_own_upload_id() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        assert_eq!(
            uploads.commit_body(&chosen.handle),
            Err(HandleError::NotPreviewed)
        );
        let reply = json!({"data": {"upload_id": "u-123"}});
        let generation = uploads
            .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Auto)
            .expect("request")
            .generation;
        uploads.previewed(
            &chosen.handle,
            generation,
            upload_id_of(&reply).expect("id"),
        );
        let body: serde_json::Value =
            serde_json::from_str(&uploads.commit_body(&chosen.handle).expect("body"))
                .expect("json");
        assert_eq!(body, json!({"upload_id": "u-123"}));
    }

    #[test]
    fn a_new_preview_clears_the_old_upload_id_until_the_service_answers() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        let first = uploads
            .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Auto)
            .expect("request");
        uploads.previewed(&chosen.handle, first.generation, "u-1".into());
        uploads
            .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Auto)
            .expect("request");
        assert_eq!(
            uploads.commit_body(&chosen.handle),
            Err(HandleError::NotPreviewed)
        );
    }

    #[test]
    fn a_late_reply_to_an_older_preview_cannot_replace_the_newer_upload_id() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        let older = uploads
            .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Meta)
            .expect("older");
        let newer = uploads
            .preview_body(
                &chosen.handle,
                &Overrides::default(),
                UploadPlatform::Generic,
            )
            .expect("newer");
        uploads.previewed(&chosen.handle, newer.generation, "u-new".into());
        uploads.previewed(&chosen.handle, older.generation, "u-old".into());
        let body: serde_json::Value =
            serde_json::from_str(&uploads.commit_body(&chosen.handle).expect("body"))
                .expect("json");
        assert_eq!(body, json!({"upload_id": "u-new"}));
    }

    #[test]
    fn a_reply_that_lands_while_a_newer_preview_is_pending_is_dropped() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        let older = uploads
            .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Meta)
            .expect("older");
        uploads
            .preview_body(
                &chosen.handle,
                &Overrides::default(),
                UploadPlatform::Generic,
            )
            .expect("newer");
        uploads.previewed(&chosen.handle, older.generation, "u-old".into());
        assert_eq!(
            uploads.commit_body(&chosen.handle),
            Err(HandleError::NotPreviewed)
        );
    }

    #[test]
    fn the_platform_is_sent_as_its_service_key() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        for (platform, key) in [
            (UploadPlatform::GoogleAds, "google_ads"),
            (UploadPlatform::Tiktok, "tiktok"),
        ] {
            let sent = uploads
                .preview_body(&chosen.handle, &Overrides::default(), platform)
                .expect("request");
            let body: serde_json::Value = serde_json::from_str(&sent.body).expect("json");
            assert_eq!(body["platform"], key);
        }
        assert!(serde_json::from_value::<UploadPlatform>(json!("myspace")).is_err());
    }

    #[test]
    fn a_released_handle_is_gone() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let chosen = held(&mut uploads, dir.path());
        uploads.release(&chosen.handle);
        assert_eq!(uploads.held(), 0);
        assert_eq!(
            uploads.commit_body(&chosen.handle),
            Err(HandleError::UnknownHandle)
        );
        uploads.release(&chosen.handle);
    }

    #[test]
    fn only_the_newest_handles_are_kept() {
        let dir = tempfile::tempdir().expect("dir");
        let mut uploads = Uploads::default();
        let first = held(&mut uploads, dir.path());
        for _ in 0..HANDLE_LIMIT {
            held(&mut uploads, dir.path());
        }
        assert_eq!(uploads.held(), HANDLE_LIMIT);
        assert_eq!(
            uploads.commit_body(&first.handle),
            Err(HandleError::UnknownHandle)
        );
    }

    #[test]
    fn a_dropped_file_is_reported_as_a_handle_or_a_reason() {
        let chosen = Dropped::Chosen(Chosen {
            handle: HandleId("0123456789abcdef".into()),
            name: "a.csv".into(),
        });
        assert_eq!(
            serde_json::to_value(chosen).expect("json"),
            json!({"kind": "chosen", "handle": "0123456789abcdef", "name": "a.csv"})
        );
        assert_eq!(
            serde_json::to_value(Dropped::Rejected {
                reason: Rejection::WrongExtension
            })
            .expect("json"),
            json!({"kind": "rejected", "reason": "wrong_extension"})
        );
    }
}
