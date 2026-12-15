//! Requesting node for the RFC-0001 exchange. One request is outstanding at a time.

use std::io::{self, Read, Write};

use serde_json::{json, Value};

use crate::framing::{encode, LineDecoder, DELIMITER};
use crate::json_profile;

const PASSAGE: &str = "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다.";

fn matches(request: &Value, reply: &Value) -> bool {
    if reply["requestId"] != request["requestId"] {
        return false;
    }
    if request["type"] == "capabilities.request" {
        return reply["type"] == "capabilities.response"
            && reply["capabilities"]
                .as_array()
                .is_some_and(|names| names.iter().all(Value::is_string));
    }
    if reply["type"] != "task.response" {
        return false;
    }
    match reply["status"].as_str() {
        Some("succeeded") => {
            reply.get("error").is_none()
                && reply["result"].is_object()
                && (request["capability"] != "summarize" || reply["result"]["text"].is_string())
        }
        Some("rejected") => {
            let error = &reply["error"];
            reply.get("result").is_none()
                && error["code"].is_string()
                && error.get("message").map_or(true, Value::is_string)
        }
        _ => false,
    }
}

struct Session<S> {
    stream: S,
    discard_tail: bool,
}

impl<S: Read + Write> Session<S> {
    fn new(stream: S) -> Self {
        Self {
            stream,
            discard_tail: false,
        }
    }

    fn exchange(&mut self, request: Value) -> io::Result<Value> {
        self.stream.write_all(&encode(&request))?;
        self.stream.flush()?;
        let mut decoder = LineDecoder::new();
        let mut buffer = [0; 4096];
        loop {
            let count = self.stream.read(&mut buffer)?;
            if count == 0 {
                return Err(io::Error::new(
                    io::ErrorKind::UnexpectedEof,
                    format!("Connection closed with request {} unresolved", request["requestId"]),
                ));
            }
            let mut bytes = &buffer[..count];
            if self.discard_tail {
                let Some(end) = bytes.iter().position(|&b| b == DELIMITER) else {
                    continue;
                };
                bytes = &bytes[end + 1..];
                self.discard_tail = false;
            }
            for line in decoder.push(bytes) {
                let Ok(text) = std::str::from_utf8(&line) else {
                    continue;
                };
                let Ok(reply) = json_profile::decode(text) else {
                    continue;
                };
                if matches(&request, &reply) {
                    // Drop other complete lines in this read. Even a partial
                    // line started here predates the next request (#41).
                    self.discard_tail = !decoder.pending().is_empty();
                    return Ok(reply);
                }
            }
        }
    }

    fn discover(&mut self) -> io::Result<Value> {
        let reply = self.exchange(json!({"type":"capabilities.request","requestId":"q-01"}))?;
        if !reply["capabilities"].as_array().unwrap().iter().any(|v| v == "summarize") {
            return Err(invalid("Peer did not advertise summarize"));
        }
        Ok(reply)
    }
}

fn invalid(reason: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, reason)
}

/// Use one connected stream and return the three validated RFC outcomes in order.
pub fn run(stream: impl Read + Write) -> io::Result<[Value; 3]> {
    let mut session = Session::new(stream);
    let capabilities = session.discover()?;
    let summary = session.exchange(json!({
        "type": "task.request", "requestId": "t-01",
        "capability": "summarize", "input": {"text": PASSAGE}
    }))?;
    if summary["status"] != "succeeded" {
        return Err(invalid("Summary rejected"));
    }
    let translation = session.exchange(json!({
        "type": "task.request", "requestId": "t-02",
        "capability": "translate", "input": {"text": PASSAGE, "targetLanguage": "en"}
    }))?;
    if translation["status"] != "rejected" || translation["error"]["code"] != "unsupported_capability" {
        return Err(invalid("Expected unsupported_capability for translation"));
    }
    Ok([capabilities, summary, translation])
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::VecDeque;

    #[derive(Default)]
    struct Script {
        reads: VecDeque<Vec<u8>>,
        sent: Vec<u8>,
    }

    impl Read for Script {
        fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
            let chunk = self.reads.pop_front().unwrap_or_default();
            buf[..chunk.len()].copy_from_slice(&chunk);
            Ok(chunk.len())
        }
    }

    impl Write for Script {
        fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
            self.sent.extend_from_slice(buf);
            Ok(buf.len())
        }

        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    #[test]
    fn shared_responses_one_byte_at_a_time() {
        let cases: Vec<Value> = serde_json::from_str(include_str!(
            "../../../tests/conformance/fixtures/requester-responses.json"
        )).unwrap();
        for case in cases {
            let name = &case["name"];
            let mut wire = String::new();
            for line in case["wire_replies"].as_array().unwrap() {
                wire.push_str(line.as_str().unwrap());
                wire.push('\n');
            }
            wire.push_str(case["partial_tail"].as_str().unwrap_or(""));
            let mut script = Script::default();
            script.reads.extend(wire.bytes().map(|b| vec![b]));
            let mut session = Session::new(script);
            let request = &case["request"];
            let discovery = request["type"] == "capabilities.request";
            let outcome = if discovery {
                session.discover()
            } else {
                session.exchange(request.clone())
            };
            assert_eq!(session.stream.sent, encode(request), "{name}");
            if case["expected"].is_null() {
                let error = outcome.unwrap_err();
                if discovery {
                    assert_eq!(error.to_string(), "Peer did not advertise summarize", "{name}");
                } else {
                    assert_eq!(error.kind(), io::ErrorKind::UnexpectedEof, "{name}");
                }
            } else {
                let reply = outcome.unwrap_or_else(|e| panic!("{name}: {e}"));
                assert_eq!(reply["requestId"], request["requestId"], "{name}");
                for (field, expected) in case["expected"].as_object().unwrap() {
                    assert_eq!(&reply[field], expected, "{name}");
                }
            }
        }
    }

    #[test]
    fn ignores_complete_and_partial_replies_read_before_the_request() {
        let mut script = Script::default();
        let mut first = encode(&json!({
            "type":"capabilities.response", "requestId":"q-01", "capabilities":["summarize"]
        }));
        let summary = |text: &str| encode(&json!({
            "type":"task.response","requestId":"t-01","status":"succeeded","result":{"text":text}
        }));
        first.extend(summary("early"));
        let partial = summary("also early");
        first.extend_from_slice(&partial[..8]);
        let mut last = partial[16..].to_vec();
        last.extend(summary("fresh"));
        script.reads.extend([first, partial[8..16].to_vec(), last]);
        script.reads.push_back(encode(&json!({
            "type":"task.response","requestId":"t-02","status":"rejected",
            "error":{"code":"unsupported_capability"}
        })));
        assert_eq!(run(script).unwrap()[1]["result"]["text"], "fresh");
    }
}
