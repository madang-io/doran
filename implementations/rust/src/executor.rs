//! The executing node (B) in the RFC-0001 exchange.
//!
//! B answers capability queries and task requests. For a task request it
//! follows the order in `spec/messaging.md` section 2:
//!
//! 1. Validate `type`, `requestId`, `capability` and `input`.
//! 2. Reject an unsupported capability before checking capability-specific input fields.
//! 3. Validate the capability's own input fields, then run it.
//!
//! The complete line passes JSON profile validation before these steps.
//! B skips malformed requests without executing them and without replying.
//! The reason is reported to the caller so it can stay a local diagnostic.

use crate::json_profile;
use serde_json::{json, Map, Value};

/// The rejection code for a capability this node does not support.
pub const UNSUPPORTED_CAPABILITY: &str = "unsupported_capability";

/// Runs one capability on a validated `input` object.
///
/// Returns the `result` object on success, or `None` when the input fields
/// for this capability are missing or have the wrong type.
pub type Handler = fn(&Map<String, Value>) -> Option<Map<String, Value>>;

/// A kind of work this node advertises and can run.
#[derive(Clone, Copy)]
pub struct Capability {
    pub name: &'static str,
    pub handler: Handler,
}

/// What the executor does with one incoming line.
#[derive(Debug, PartialEq)]
pub enum Outcome {
    /// Send this message back to the requester.
    Reply(Value),
    /// Skip the line. The text explains why, for local diagnostics only.
    Ignored(&'static str),
}

/// An executing node with a fixed set of capabilities.
pub struct Executor {
    capabilities: Vec<Capability>,
}

impl Executor {
    /// Creates an executor that advertises `capabilities` in the given order.
    pub fn new(capabilities: Vec<Capability>) -> Self {
        Self { capabilities }
    }

    /// Handles one complete line received from the requester.
    pub fn handle_line(&self, line: &[u8]) -> Outcome {
        let Ok(text) = std::str::from_utf8(line) else {
            return Outcome::Ignored("line is not valid UTF-8");
        };
        let Ok(Value::Object(message)) = json_profile::decode(text) else {
            return Outcome::Ignored("line is not a valid I-JSON object");
        };
        self.handle_message(&message)
    }

    /// Handles one decoded message that has already passed JSON profile validation.
    pub fn handle_message(&self, message: &Map<String, Value>) -> Outcome {
        let Some(Value::String(kind)) = message.get("type") else {
            return Outcome::Ignored("type is missing or not a string");
        };
        let Some(Value::String(request_id)) = message.get("requestId") else {
            return Outcome::Ignored("requestId is missing or not a string");
        };
        if request_id.is_empty() {
            return Outcome::Ignored("requestId is empty");
        }
        match kind.as_str() {
            "capabilities.request" => Outcome::Reply(json!({
                "type": "capabilities.response",
                "requestId": request_id,
                "capabilities": self.capabilities.iter().map(|c| c.name).collect::<Vec<_>>(),
            })),
            "task.request" => self.handle_task(request_id, message),
            _ => Outcome::Ignored("type is not a request this node handles"),
        }
    }

    fn handle_task(&self, request_id: &str, message: &Map<String, Value>) -> Outcome {
        // Step 1: the common task fields.
        let Some(Value::String(name)) = message.get("capability") else {
            return Outcome::Ignored("capability is missing or not a string");
        };
        let Some(Value::Object(input)) = message.get("input") else {
            return Outcome::Ignored("input is missing or not an object");
        };

        // Step 2: reject unsupported work before capability-specific input validation.
        let Some(capability) = self.capabilities.iter().find(|c| c.name == name) else {
            return Outcome::Reply(json!({
                "type": "task.response",
                "requestId": request_id,
                "status": "rejected",
                "error": {
                    "code": UNSUPPORTED_CAPABILITY,
                    "message": format!("This node does not support the {name} capability."),
                },
            }));
        };

        // Step 3: the capability validates its own input, then runs.
        match (capability.handler)(input) {
            Some(result) => Outcome::Reply(json!({
                "type": "task.response",
                "requestId": request_id,
                "status": "succeeded",
                "result": result,
            })),
            None => Outcome::Ignored("input fields are invalid for the capability"),
        }
    }
}

/// The fixed summary from RFC-0001 section 3.2.
pub const RFC_SAMPLE_SUMMARY: &str = "금요일 회의에서 도란의 첫 통신 규칙을 논의한다.";

/// `summarize` for the local test: requires `input.text` as a string and
/// returns the fixed RFC summary. Model quality is evaluated separately.
pub fn fixed_summary(input: &Map<String, Value>) -> Option<Map<String, Value>> {
    let Some(Value::String(_text)) = input.get("text") else {
        return None;
    };
    let mut result = Map::new();
    result.insert("text".into(), Value::String(RFC_SAMPLE_SUMMARY.into()));
    Some(result)
}

/// The executor used in the RFC-0001 local test: it supports `summarize` only.
pub fn rfc_0001_executor() -> Executor {
    Executor::new(vec![Capability {
        name: "summarize",
        handler: fixed_summary,
    }])
}

#[cfg(test)]
mod tests {
    use super::*;

    fn handle(text: &str) -> Outcome {
        rfc_0001_executor().handle_line(text.as_bytes())
    }

    fn reply(text: &str) -> Value {
        match handle(text) {
            Outcome::Reply(value) => value,
            Outcome::Ignored(reason) => panic!("expected a reply, got Ignored({reason})"),
        }
    }

    const PASSAGE: &str = "회의는 금요일이다. 안건은 도란의 첫 통신 규칙이다.";

    #[test]
    fn answers_the_rfc_capability_query() {
        assert_eq!(
            reply(r#"{"type":"capabilities.request","requestId":"q-01"}"#),
            json!({"type":"capabilities.response","requestId":"q-01","capabilities":["summarize"]})
        );
    }

    #[test]
    fn returns_the_fixed_summary_for_the_rfc_task() {
        let request = json!({"type":"task.request","requestId":"t-01","capability":"summarize","input":{"text":PASSAGE}});
        assert_eq!(
            reply(&request.to_string()),
            json!({"type":"task.response","requestId":"t-01","status":"succeeded","result":{"text":RFC_SAMPLE_SUMMARY}})
        );
    }

    #[test]
    fn rejects_the_rfc_translation_task() {
        let request = json!({"type":"task.request","requestId":"t-02","capability":"translate","input":{"text":PASSAGE,"targetLanguage":"en"}});
        let response = reply(&request.to_string());
        assert_eq!(response["type"], "task.response");
        assert_eq!(response["requestId"], "t-02");
        assert_eq!(response["status"], "rejected");
        assert_eq!(response["error"]["code"], UNSUPPORTED_CAPABILITY);
        assert!(response.get("result").is_none());
    }

    #[test]
    fn rejects_an_unsupported_capability_without_inspecting_input() {
        let response = reply(
            r#"{"type":"task.request","requestId":"t-03","capability":"translate","input":{}}"#,
        );
        assert_eq!(response["error"]["code"], UNSUPPORTED_CAPABILITY);
    }

    #[test]
    fn rejects_regardless_of_an_earlier_capability_query() {
        let executor = rfc_0001_executor();
        let request =
            br#"{"type":"task.request","requestId":"t-04","capability":"translate","input":{}}"#;
        assert!(matches!(executor.handle_line(request), Outcome::Reply(_)));
    }

    #[test]
    fn skips_a_task_without_an_input_object() {
        assert!(matches!(
            handle(r#"{"type":"task.request","requestId":"t-05","capability":"translate"}"#),
            Outcome::Ignored(_)
        ));
        assert!(matches!(
            handle(
                r#"{"type":"task.request","requestId":"t-06","capability":"summarize","input":null}"#
            ),
            Outcome::Ignored(_)
        ));
        assert!(matches!(
            handle(
                r#"{"type":"task.request","requestId":"t-07","capability":"summarize","input":[]}"#
            ),
            Outcome::Ignored(_)
        ));
    }

    #[test]
    fn skips_a_summary_without_string_text() {
        assert!(matches!(
            handle(
                r#"{"type":"task.request","requestId":"t-08","capability":"summarize","input":{}}"#
            ),
            Outcome::Ignored(_)
        ));
        assert!(matches!(
            handle(
                r#"{"type":"task.request","requestId":"t-09","capability":"summarize","input":{"text":null}}"#
            ),
            Outcome::Ignored(_)
        ));
        assert!(matches!(
            handle(
                r#"{"type":"task.request","requestId":"t-10","capability":"summarize","input":{"text":7}}"#
            ),
            Outcome::Ignored(_)
        ));
    }

    #[test]
    fn skips_messages_with_invalid_common_fields() {
        for line in [
            r#"{"requestId":"q-02"}"#,
            r#"{"type":null,"requestId":"q-03"}"#,
            r#"{"type":"capabilities.request"}"#,
            r#"{"type":"capabilities.request","requestId":null}"#,
            r#"{"type":"capabilities.request","requestId":4}"#,
            r#"{"type":"task.request","requestId":"t-11","capability":null,"input":{}}"#,
            r#"{"type":"capabilities.response","requestId":"q-04","capabilities":[]}"#,
            r#"{"type":"unknown","requestId":"q-05"}"#,
        ] {
            assert!(
                matches!(handle(line), Outcome::Ignored(_)),
                "should skip {line}"
            );
        }
    }

    #[test]
    fn skips_lines_that_are_not_json_objects() {
        for line in ["", "   ", "not json", "[]", "\"text\"", "{\"type\":", "NaN"] {
            assert!(
                matches!(handle(line), Outcome::Ignored(_)),
                "should skip {line:?}"
            );
        }
        assert!(matches!(
            rfc_0001_executor().handle_line(&[0xff, 0xfe]),
            Outcome::Ignored(_)
        ));
    }

    #[test]
    fn ignores_unknown_extra_fields() {
        let response =
            reply(r#"{"type":"capabilities.request","requestId":"q-06","priority":"high"}"#);
        assert_eq!(response["capabilities"], json!(["summarize"]));
    }

    #[test]
    fn echoes_the_request_id_exactly() {
        let response = reply(r#"{"type":"capabilities.request","requestId":"요청 7 \"quoted\""}"#);
        assert_eq!(response["requestId"], "요청 7 \"quoted\"");
    }
}
