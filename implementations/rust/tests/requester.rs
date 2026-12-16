//! Exercise the Rust requester with all three one-connection executors.

use std::io::{BufRead, BufReader};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

use serde_json::Value;

struct Executor(Child);

impl Drop for Executor {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

fn check(program: &str, args: &[&str]) {
    let mut executor = Executor(
        Command::new(program)
            .args(args)
            .current_dir(env!("CARGO_MANIFEST_DIR"))
            .stdout(Stdio::piped())
            .spawn()
            .expect("start executor"),
    );
    let mut port = String::new();
    BufReader::new(executor.0.stdout.take().unwrap())
        .read_line(&mut port)
        .unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_requester"))
        .args(["--port", port.trim()])
        .output()
        .expect("run requester");
    assert!(
        output.status.success(),
        "{program}: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let replies: Vec<Value> = String::from_utf8(output.stdout)
        .unwrap()
        .lines()
        .map(|line| serde_json::from_str(line).unwrap())
        .collect();
    assert_eq!(replies.len(), 3);
    assert_eq!(replies[0]["requestId"], "q-01");
    assert!(replies[0]["capabilities"].as_array().unwrap().iter().any(|v| v == "summarize"));
    assert_eq!(replies[1]["requestId"], "t-01");
    assert_eq!(replies[1]["status"], "succeeded");
    assert_eq!(replies[1]["result"]["text"], "금요일 회의에서 도란의 첫 통신 규칙을 논의한다.");
    assert_eq!(replies[2]["requestId"], "t-02");
    assert_eq!(replies[2]["status"], "rejected");
    assert_eq!(replies[2]["error"]["code"], "unsupported_capability");

    let deadline = Instant::now() + Duration::from_secs(5);
    loop {
        if let Some(status) = executor.0.try_wait().unwrap() {
            assert!(status.success());
            break;
        }
        assert!(Instant::now() < deadline, "executor did not exit");
        std::thread::sleep(Duration::from_millis(10));
    }
}

#[test]
fn rust_to_rust() {
    check(env!("CARGO_BIN_EXE_executor"), &[]);
}

#[test]
fn rust_to_python() {
    check("python3", &["-B", "../python/executor.py"]);
}

#[test]
fn rust_to_node() {
    check("node", &["../javascript/tcp-executor.js"]);
}
