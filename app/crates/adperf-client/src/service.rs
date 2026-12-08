use std::io::ErrorKind;
use std::time::Duration;

use serde::{Deserialize, Serialize};

use crate::state::ServiceInfo;

pub const SUPPORTED_MAJOR: u32 = 1;
pub const PROBE_WAIT: Duration = Duration::from_secs(2);

#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct Reply {
    pub status: u16,
    pub body: serde_json::Value,
}

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum CallError {
    NotRunning,
    Unreachable { detail: String, refused: bool },
    Unreadable { detail: String },
}

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Hello {
    pub contract: String,
    pub engine: String,
    pub service_id: String,
}

#[derive(Deserialize)]
struct HelloEnvelope {
    data: Hello,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Probe {
    Up(Hello),
    Stale,
    Silent,
    Foreign,
}

fn agent(timeout: Duration) -> ureq::Agent {
    ureq::Agent::config_builder()
        .http_status_as_error(false)
        .proxy(None)
        .timeout_global(Some(timeout))
        .build()
        .into()
}

pub fn send(
    info: &ServiceInfo,
    target: &str,
    body: Option<&str>,
    timeout: Duration,
) -> Result<Reply, CallError> {
    let url = format!("http://127.0.0.1:{}{}", info.port, target);
    let authorization = format!("Bearer {}", info.token);
    let agent = agent(timeout);
    let sent = match body {
        None => agent
            .get(&url)
            .header("Authorization", authorization)
            .call(),
        Some(json) => agent
            .post(&url)
            .header("Authorization", authorization)
            .header("Content-Type", "application/json")
            .send(json),
    };
    let mut response = sent.map_err(|e| CallError::Unreachable {
        refused: matches!(&e, ureq::Error::Io(io) if io.kind() == ErrorKind::ConnectionRefused),
        detail: e.to_string(),
    })?;
    let status = response.status().as_u16();
    let text = response
        .body_mut()
        .read_to_string()
        .map_err(|e| CallError::Unreadable {
            detail: e.to_string(),
        })?;
    let body = if text.is_empty() {
        serde_json::Value::Null
    } else {
        serde_json::from_str(&text).map_err(|e| CallError::Unreadable {
            detail: e.to_string(),
        })?
    };
    Ok(Reply { status, body })
}

pub fn probe(info: &ServiceInfo, timeout: Duration) -> Probe {
    match send(info, "/hello", None, timeout) {
        Err(CallError::Unreachable { refused: true, .. }) => Probe::Stale,
        Err(CallError::Unreachable { .. }) => Probe::Silent,
        Err(_) => Probe::Foreign,
        Ok(reply) if reply.status != 200 => Probe::Foreign,
        Ok(reply) => match serde_json::from_value::<HelloEnvelope>(reply.body) {
            Ok(envelope) => Probe::Up(envelope.data),
            Err(_) => Probe::Foreign,
        },
    }
}

pub fn major(contract: &str) -> Option<u32> {
    contract.split('.').next()?.parse().ok()
}

#[cfg(any(test, feature = "testing"))]
pub mod fake {
    use std::io::{Read, Write};
    use std::net::TcpListener;
    use std::sync::atomic::{AtomicBool, Ordering};
    use std::sync::{Arc, Mutex};
    use std::thread;

    use super::*;

    pub struct FakeService {
        pub info: ServiceInfo,
        pub seen: Arc<Mutex<Vec<String>>>,
        stop: Arc<AtomicBool>,
    }

    pub fn hello_body(contract: &str, service_id: &str) -> String {
        format!(
            r#"{{"contract":"{contract}","command":"hello","as_of":"2026-01-09","data":{{"contract":"{contract}","engine":"9.9.9","service_id":"{service_id}"}}}}"#
        )
    }

    impl FakeService {
        pub fn start(contract: &str) -> FakeService {
            let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
            let port = listener.local_addr().expect("addr").port();
            let token = "t0ken".to_string();
            let seen = Arc::new(Mutex::new(Vec::new()));
            let stop = Arc::new(AtomicBool::new(false));
            let (seen_in, stop_in, token_in) = (seen.clone(), stop.clone(), token.clone());
            let contract_in = contract.to_string();
            thread::spawn(move || {
                for stream in listener.incoming() {
                    if stop_in.load(Ordering::SeqCst) {
                        break;
                    }
                    let Ok(mut stream) = stream else { continue };
                    let mut raw = [0u8; 4096];
                    let mut n = stream.read(&mut raw).unwrap_or(0);
                    loop {
                        let seen = String::from_utf8_lossy(&raw[..n]).to_lowercase();
                        let Some((head, body)) = seen.split_once("\r\n\r\n") else {
                            break;
                        };
                        let wanted = head
                            .lines()
                            .find_map(|l| l.strip_prefix("content-length: "))
                            .and_then(|v| v.trim().parse::<usize>().ok())
                            .unwrap_or(0);
                        if body.len() >= wanted || n == raw.len() {
                            break;
                        }
                        let more = stream.read(&mut raw[n..]).unwrap_or(0);
                        if more == 0 {
                            break;
                        }
                        n += more;
                    }
                    let request = String::from_utf8_lossy(&raw[..n]).to_string();
                    let line = request.lines().next().unwrap_or("").to_string();
                    seen_in.lock().expect("lock").push(request.clone());
                    let authorised = request.contains(&format!("Bearer {token_in}"))
                        && request.contains(&format!("127.0.0.1:{port}"));
                    let (status, body) = if !authorised {
                        ("401 Unauthorized", String::new())
                    } else if line.starts_with("GET /hello") {
                        ("200 OK", hello_body(&contract_in, "svc-1"))
                    } else if line.starts_with("POST /decision") {
                        ("200 OK", r#"{"data":{"verdict":"approved"}}"#.to_string())
                    } else if line.starts_with("GET /home") {
                        ("200 OK", r#"{"data":{"campaigns":[]}}"#.to_string())
                    } else {
                        ("404 Not Found", "{}".to_string())
                    };
                    let reply = format!(
                        "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                        body.len()
                    );
                    let _ = stream.write_all(reply.as_bytes());
                }
            });
            FakeService {
                info: ServiceInfo {
                    pid: std::process::id(),
                    port,
                    token,
                    service_id: "svc-1".into(),
                    engine: "9.9.9".into(),
                    contract: contract.into(),
                },
                seen,
                stop,
            }
        }

        pub fn json(&self) -> String {
            format!(
                r#"{{"pid":{},"port":{},"token":"{}","service_id":"svc-1","engine":"9.9.9","contract":"{}"}}"#,
                self.info.pid, self.info.port, self.info.token, self.info.contract
            )
        }
    }

    impl Drop for FakeService {
        fn drop(&mut self) {
            self.stop.store(true, Ordering::SeqCst);
            let _ = std::net::TcpStream::connect(("127.0.0.1", self.info.port));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::fake::FakeService;
    use super::*;

    const WAIT: Duration = Duration::from_secs(5);

    #[test]
    fn probe_sees_a_live_service_and_sends_host_and_bearer() {
        let service = FakeService::start("1.7.0");
        match probe(&service.info, WAIT) {
            Probe::Up(hello) => {
                assert_eq!(hello.contract, "1.7.0");
                assert_eq!(hello.service_id, "svc-1");
            }
            other => panic!("{other:?}"),
        }
        let request = service.seen.lock().expect("lock")[0].clone();
        assert!(
            request.contains(&format!("host: 127.0.0.1:{}", service.info.port))
                || request.contains(&format!("Host: 127.0.0.1:{}", service.info.port))
        );
        assert!(request.contains("Bearer t0ken") || request.contains("bearer t0ken"));
    }

    #[test]
    fn a_wrong_token_is_foreign_not_up() {
        let service = FakeService::start("1.7.0");
        let mut info = service.info.clone();
        info.token = "other".into();
        assert_eq!(probe(&info, WAIT), Probe::Foreign);
    }

    #[test]
    fn a_closed_port_is_stale() {
        let port = {
            let listener = std::net::TcpListener::bind("127.0.0.1:0").expect("bind");
            listener.local_addr().expect("addr").port()
        };
        let info = ServiceInfo {
            pid: 1,
            port,
            token: "x".into(),
            service_id: "x".into(),
            engine: "x".into(),
            contract: "1.0.0".into(),
        };
        assert_eq!(probe(&info, WAIT), Probe::Stale);
    }

    #[test]
    fn a_listener_that_never_answers_is_silent_not_stale() {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").expect("bind");
        let info = ServiceInfo {
            pid: std::process::id(),
            port: listener.local_addr().expect("addr").port(),
            token: "x".into(),
            service_id: "x".into(),
            engine: "x".into(),
            contract: "1.0.0".into(),
        };
        assert_eq!(probe(&info, Duration::from_millis(300)), Probe::Silent);
    }

    #[test]
    fn the_verdicts_and_wait_match_the_shared_probe_contract() {
        let shared: serde_json::Value =
            serde_json::from_str(include_str!("../../../../docs/contract/service-probe.json"))
                .expect("json");
        let mut names: Vec<&str> = shared["verdicts"]
            .as_object()
            .expect("verdicts")
            .keys()
            .map(String::as_str)
            .collect();
        names.sort_unstable();
        let mut ours = vec!["up", "stale", "foreign", "silent"];
        ours.sort_unstable();
        assert_eq!(names, ours);
        assert_eq!(
            shared["probe_wait_secs"].as_u64(),
            Some(PROBE_WAIT.as_secs())
        );
    }

    #[test]
    fn send_without_a_body_returns_the_status_and_parsed_body() {
        let service = FakeService::start("1.7.0");
        let reply = send(&service.info, "/home?limit=5", None, WAIT).expect("replies");
        assert_eq!(reply.status, 200);
        assert_eq!(reply.body["data"]["campaigns"], serde_json::json!([]));
        let denied = {
            let mut info = service.info.clone();
            info.token = "bad".into();
            send(&info, "/home", None, WAIT).expect("replies")
        };
        assert_eq!(denied.status, 401);
        assert_eq!(denied.body, serde_json::Value::Null);
    }

    #[test]
    fn send_posts_a_json_body_with_the_bearer() {
        let service = FakeService::start("1.7.0");
        let reply = send(
            &service.info,
            "/decision",
            Some(r#"{"id":"r-1","verdict":"approved"}"#),
            WAIT,
        )
        .expect("replies");
        assert_eq!(reply.status, 200);
        assert_eq!(reply.body["data"]["verdict"], "approved");
        let request = service.seen.lock().expect("lock")[0].to_lowercase();
        assert!(request.starts_with("post /decision"));
        assert!(request.contains("content-type: application/json"));
        assert!(request.contains("bearer t0ken"));
        assert!(request.contains(r#"{"id":"r-1","verdict":"approved"}"#));
    }

    #[test]
    fn major_reads_the_first_number() {
        assert_eq!(major("1.7.0"), Some(1));
        assert_eq!(major("12.0.0"), Some(12));
        assert_eq!(major("x"), None);
    }
}
