//! LF-delimited framing for DORAN messages.
//!
//! A sender writes one JSON object per line, encoded in UTF-8 and followed by
//! a single LF byte. A receiver buffers bytes up to each LF and treats that
//! complete line as one message. Bytes after the last LF stay buffered for the
//! next read, including a partial UTF-8 character. Bytes left in the buffer
//! when the connection closes do not form a message.
//!
//! The decoder works on bytes only and does not touch I/O, so the same code can
//! sit behind a TCP socket, a serial port or a test harness.

/// The byte that ends every DORAN message on the wire.
pub const DELIMITER: u8 = b'\n';

/// Splits an incoming byte stream into complete message lines.
#[derive(Debug, Default)]
pub struct LineDecoder {
    pending: Vec<u8>,
}

impl LineDecoder {
    /// Creates an empty decoder.
    pub fn new() -> Self {
        Self::default()
    }

    /// Adds bytes read from the connection and returns every line they
    /// complete, in order, without the trailing LF.
    pub fn push(&mut self, bytes: &[u8]) -> Vec<Vec<u8>> {
        let mut lines = Vec::new();
        for &byte in bytes {
            if byte == DELIMITER {
                lines.push(std::mem::take(&mut self.pending));
            } else {
                self.pending.push(byte);
            }
        }
        lines
    }

    /// Returns the bytes received after the last LF. When the connection
    /// closes, these bytes are discarded rather than treated as a message.
    pub fn pending(&self) -> &[u8] {
        &self.pending
    }
}

/// Encodes one message for the wire: the serialized JSON object followed by LF.
///
/// `serde_json` escapes control characters inside strings, so the serialized
/// text never contains a raw LF.
pub fn encode(message: &serde_json::Value) -> Vec<u8> {
    let mut bytes = serde_json::to_vec(message).expect("a JSON value always serializes");
    bytes.push(DELIMITER);
    bytes
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn splits_two_messages_delivered_in_one_read() {
        let mut decoder = LineDecoder::new();
        let lines = decoder.push(b"{\"a\":1}\n{\"b\":2}\n");
        assert_eq!(lines, vec![b"{\"a\":1}".to_vec(), b"{\"b\":2}".to_vec()]);
        assert!(decoder.pending().is_empty());
    }

    #[test]
    fn keeps_a_partial_utf8_character_until_the_line_completes() {
        let text = "{\"text\":\"회의\"}\n".as_bytes();
        // Split inside the three-byte encoding of the first Korean character.
        let split = text.iter().position(|&b| b >= 0x80).unwrap() + 1;
        let mut decoder = LineDecoder::new();
        assert!(decoder.push(&text[..split]).is_empty());
        let lines = decoder.push(&text[split..]);
        assert_eq!(lines.len(), 1);
        assert_eq!(
            std::str::from_utf8(&lines[0]).unwrap(),
            "{\"text\":\"회의\"}"
        );
    }

    #[test]
    fn assembles_a_message_delivered_one_byte_at_a_time() {
        let mut decoder = LineDecoder::new();
        let mut lines = Vec::new();
        for byte in b"{\"type\":\"x\"}\n" {
            lines.extend(decoder.push(std::slice::from_ref(byte)));
        }
        assert_eq!(lines, vec![b"{\"type\":\"x\"}".to_vec()]);
    }

    #[test]
    fn leaves_bytes_without_a_final_lf_pending() {
        let mut decoder = LineDecoder::new();
        assert!(decoder.push(b"{\"type\":\"x\"}").is_empty());
        assert_eq!(decoder.pending(), b"{\"type\":\"x\"}");
    }

    #[test]
    fn encodes_a_newline_inside_a_string_as_an_escape() {
        let bytes = encode(&json!({"text": "line one\nline two"}));
        assert_eq!(bytes.iter().filter(|&&b| b == DELIMITER).count(), 1);
        assert_eq!(bytes.last(), Some(&DELIMITER));
    }
}
