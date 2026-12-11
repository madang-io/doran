//! End-to-end checks for the Rust executor over loopback TCP.
//!
//! `python_requester_reaches_all_three_outcomes` is the RFC-0001 section 6
//! interoperability run: DORAN's Python requester talks to this independently
//! written executor and must demonstrate all three outcomes.

use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::time::Duration;

use serde_json::Value;

/// Starts the executor binary and returns it with the port it printed.
fn start_executor() -> (Child, u16) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_executor"))
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("executor starts");
    let mut line = String::new();
    BufReader::new(child.stdout.as_mut().unwrap())
        .read_line(&mut line)
        .expect("executor prints its port");
    let port = line.trim().parse().expect("port is a number");
    (child, port)
}

fn repository_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

#[test]
fn python_requester_reaches_all_three_outcomes() {
    let (mut executor, port) = start_executor();
    let output = Command::new("python3")
        .arg("implementations/python/requester.py")
        .args(["--port", &port.to_string()])
        .env("PYTHONIOENCODING", "utf-8")
        .current_dir(repository_root())
        .output()
        .expect("python3 runs the DORAN requester");
    executor
        .wait()
        .expect("executor exits after the requester closes");

    assert!(
        output.status.success(),
        "requester failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let replies: Vec<Value> = String::from_utf8(output.stdout)
        .unwrap()
        .lines()
        .map(|line| serde_json::from_str(line).expect("requester prints JSON"))
        .collect();
    assert_eq!(replies.len(), 3);

    // q-01: summarize is advertised.
    assert_eq!(replies[0]["type"], "capabilities.response");
    assert_eq!(replies[0]["requestId"], "q-01");
    assert!(replies[0]["capabilities"]
        .as_array()
        .unwrap()
        .contains(&"summarize".into()));

    // t-01: the summary succeeds and carries text.
    assert_eq!(replies[1]["requestId"], "t-01");
    assert_eq!(replies[1]["status"], "succeeded");
    assert!(replies[1]["result"]["text"].is_string());

    // t-02: translation is rejected as unsupported.
    assert_eq!(replies[2]["requestId"], "t-02");
    assert_eq!(replies[2]["status"], "rejected");
    assert_eq!(replies[2]["error"]["code"], "unsupported_capability");
}

#[test]
fn answers_split_and_coalesced_lines_and_skips_malformed_ones() {
    let (mut executor, port) = start_executor();
    let mut stream = TcpStream::connect(("127.0.0.1", port)).unwrap();
    stream
        .set_read_timeout(Some(Duration::from_secs(5)))
        .unwrap();

    // A malformed line, then two valid requests in one write, the second split
    // inside a Korean character across two writes.
    let summary = r#"{"type":"task.request","requestId":"t-01","capability":"summarize","input":{"text":"회의"}}"#;
    let summary = summary.as_bytes();
    // One byte into the three-byte UTF-8 encoding of the first Korean character.
    let split = summary.iter().position(|&b| b >= 0x80).unwrap() + 1;
    let mut first =
        b"not json\n{\"type\":\"capabilities.request\",\"requestId\":\"q-01\"}\n".to_vec();
    first.extend_from_slice(&summary[..split]);
    stream.write_all(&first).unwrap();
    stream.flush().unwrap();
    std::thread::sleep(Duration::from_millis(50));
    let mut second = summary[split..].to_vec();
    second.push(b'\n');
    stream.write_all(&second).unwrap();
    // Bytes without a final LF do not form a message.
    stream
        .write_all(br#"{"type":"capabilities.request","requestId":"q-02"}"#)
        .unwrap();
    stream.shutdown(std::net::Shutdown::Write).unwrap();

    let mut received = String::new();
    stream.read_to_string(&mut received).unwrap();
    executor.wait().unwrap();

    let ids: Vec<String> = received
        .lines()
        .map(|line| {
            serde_json::from_str::<Value>(line).unwrap()["requestId"]
                .as_str()
                .unwrap()
                .to_owned()
        })
        .collect();
    assert_eq!(ids, ["q-01", "t-01"]);
}
