//! Decode a JSON value without silently collapsing duplicate member names.

use serde_core::de::{self, MapAccess, SeqAccess, Visitor};
use serde_core::{Deserialize, Deserializer};
use serde_json::{map::Entry, Map, Number, Value};
use std::fmt;

pub(crate) fn decode(text: &str) -> serde_json::Result<Value> {
    serde_json::from_str::<Checked>(text).map(|checked| checked.0)
}

fn legal_text(text: &str) -> bool {
    text.chars().all(|c| {
        let point = c as u32;
        !(0xFDD0..=0xFDEF).contains(&point) && (point & 0xFFFF) < 0xFFFE
    })
}

struct Checked(Value);

impl<'de> Deserialize<'de> for Checked {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        deserializer.deserialize_any(ProfileVisitor).map(Checked)
    }
}

struct ProfileVisitor;

impl<'de> Visitor<'de> for ProfileVisitor {
    type Value = Value;

    fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("an I-JSON value")
    }

    fn visit_unit<E: de::Error>(self) -> Result<Value, E> {
        Ok(Value::Null)
    }

    fn visit_bool<E: de::Error>(self, value: bool) -> Result<Value, E> {
        Ok(Value::Bool(value))
    }

    fn visit_i64<E: de::Error>(self, value: i64) -> Result<Value, E> {
        Ok(Value::from(value))
    }

    fn visit_u64<E: de::Error>(self, value: u64) -> Result<Value, E> {
        Ok(Value::from(value))
    }

    fn visit_f64<E: de::Error>(self, value: f64) -> Result<Value, E> {
        Number::from_f64(value)
            .map(Value::Number)
            .ok_or_else(|| E::custom("number exceeds finite binary64 range"))
    }

    fn visit_str<E: de::Error>(self, value: &str) -> Result<Value, E> {
        if !legal_text(value) {
            return Err(E::custom("invalid I-JSON code point"));
        }
        Ok(Value::String(value.to_owned()))
    }

    fn visit_seq<A: SeqAccess<'de>>(self, mut seq: A) -> Result<Value, A::Error> {
        let mut values = Vec::new();
        while let Some(Checked(v)) = seq.next_element()? {
            values.push(v);
        }
        Ok(Value::Array(values))
    }

    fn visit_map<A: MapAccess<'de>>(self, mut entries: A) -> Result<Value, A::Error> {
        // Use a map with an entry API to detect duplicates before replacing any value.
        let mut values = Map::new();
        while let Some(key) = entries.next_key::<String>()? {
            if !legal_text(&key) {
                return Err(de::Error::custom("invalid I-JSON member name"));
            }
            match values.entry(key) {
                Entry::Occupied(_) => {
                    return Err(de::Error::custom("duplicate JSON member name"));
                }
                Entry::Vacant(entry) => {
                    entry.insert(entries.next_value::<Checked>()?.0);
                }
            }
        }
        Ok(Value::Object(values))
    }
}
